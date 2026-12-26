"""Rein lesender Stufe-2-Trockenlauf für OF-1/OF-2.

Der Trockenlauf prüft vor einer allfälligen Stufe-2-Holdout-Öffnung:

* die Entwicklungsgewinner aus dem gebundenen Entwicklungsbericht
  (``paper-testplan-of-entwicklung-walk-forward.v1``),
* je Gewinner die Registerzeile in ``experimente`` samt Parameter,
  Parameter-Hash, Paper-Schlüssel, Zeitrahmen H1, Gates-Hash und
  ``holdout_budget = 1``,
* das Holdout-Protokoll: keine offenen OF-Öffnungen, Budget 1 je Kandidat,
* die Bindung an das versiegelte A-Fenster-Manifest
  (``paper-testplan-a-fenster.v1``) samt Fenstergrenzen, Universum,
  Kanonik-Hash und den gebundenen Datei-Hashes je Gewinner.

Er öffnet kein Holdout, liest keine Kerzen, ruft ``pruefe_holdout`` nicht auf
und schreibt weder Datei noch Datenbank. Die Datenbank wird ausschliesslich
mit SQLite ``mode=ro`` gelesen. Ausgegeben wird ein Plan mit der erwarteten
Kandidatenliste (je Entwicklungsgewinner genau eine Holdout-Öffnung im
gebundenen A-Fenster).
"""

from __future__ import annotations

import hashlib
import json
import sqlite3
from collections.abc import Mapping
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .experimente import gates_hash, paper_schluessel
from .of_berichte import (
    A_FENSTER_BIS_UTC,
    A_FENSTER_MANIFEST_SHA,
    A_FENSTER_VON_UTC,
    ENTWICKLUNG_BIS_EXKLUSIV_UTC,
    ENTWICKLUNGSBERICHT_SHA,
    ERWARTETE_ENTWICKLUNGSGEWINNER,
    ERWARTETE_GEWINNER_JE_FAMILIE,
    FAMILIEN,
    MINDEST_A_FENSTER_KERZEN,
    MINDEST_O_POST_ENTWICKLUNG,
    OFBerichtFehler,
    STRATEGIEN_JE_FAMILIE,
    entwicklungsgewinner,
    ganzzahl,
    lade_json_mit_sha,
    text,
    wahrheitswert,
)

SCHEMA = "paper-testplan-of-stufe2-trockenlauf.v1"
SCHEMA_A_FENSTER = "paper-testplan-a-fenster.v1"
HOLDOUT_BUDGET = 1
ERWARTETE_OEFFNUNGEN = 1

Stufe2TrockenlaufFehler = OFBerichtFehler


def _objekt(wert: Any, feld: str) -> Mapping[str, Any]:
    if not isinstance(wert, Mapping):
        raise Stufe2TrockenlaufFehler(f"{feld} fehlt oder ist kein Objekt")
    return wert


def _sha256_wert(wert: Any, feld: str) -> str:
    if not isinstance(wert, str) or not wert.strip():
        raise Stufe2TrockenlaufFehler(f"{feld} fehlt oder ist kein Text")
    wert = wert.strip().lower()
    if len(wert) != 64 or any(z not in "0123456789abcdef" for z in wert):
        raise Stufe2TrockenlaufFehler(f"{feld} muss ein SHA-256-Hexwert sein")
    return wert


def _erwarte_flag(
    objekt: Mapping[str, Any], schluessel: str, feld: str, soll: bool,
) -> None:
    if schluessel not in objekt:
        raise Stufe2TrockenlaufFehler(f"{feld}.{schluessel} fehlt")
    ist = objekt.get(schluessel)
    if not isinstance(ist, bool) or ist is not soll:
        raise Stufe2TrockenlaufFehler(
            f"{feld}.{schluessel} muss {str(soll).lower()} sein"
        )


def _erwarte_text(
    objekt: Mapping[str, Any], schluessel: str, feld: str, soll: str,
) -> None:
    ist = text(objekt.get(schluessel), f"{feld}.{schluessel}")
    if ist != soll:
        raise Stufe2TrockenlaufFehler(
            f"{feld}.{schluessel} ist {ist!r} statt {soll!r}"
        )


def _stand(wert: str | None) -> str:
    if wert is None:
        return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    return text(wert, "stand")


def _pruefe_a_fenster_manifest(
    manifest: Any,
    manifest_sha: str,
    *,
    erwartete_sha256: str,
) -> dict[str, Any]:
    """Prüft das A-Fenster-Manifest rein aus JSON-Metadaten, ohne Kerzen."""
    if not isinstance(manifest, Mapping):
        raise Stufe2TrockenlaufFehler("A-Fenster-Manifest muss ein Objekt sein")
    if manifest.get("schema") != SCHEMA_A_FENSTER:
        raise Stufe2TrockenlaufFehler(
            f"A-Fenster-Manifest hat nicht das Schema {SCHEMA_A_FENSTER}"
        )
    erwartet_wert = _sha256_wert(
        erwartete_sha256, "erwartete A-Fenster-Manifest-SHA-256"
    )
    if manifest_sha != erwartet_wert:
        raise Stufe2TrockenlaufFehler(
            "A-Fenster-Manifest hat nicht die gebundene SHA-256 "
            f"({manifest_sha} statt {erwartet_wert})"
        )

    fenster = _objekt(manifest.get("fenster"), "A-Fenster-Manifest.fenster")
    _erwarte_text(
        fenster, "entwicklung_bis_utc_exklusiv",
        "A-Fenster-Manifest.fenster", ENTWICKLUNG_BIS_EXKLUSIV_UTC,
    )
    _erwarte_text(
        fenster, "a_fenster_von_utc",
        "A-Fenster-Manifest.fenster", A_FENSTER_VON_UTC,
    )
    _erwarte_text(
        fenster, "a_fenster_bis_utc",
        "A-Fenster-Manifest.fenster", A_FENSTER_BIS_UTC,
    )
    _erwarte_flag(
        fenster, "versiegelt", "A-Fenster-Manifest.fenster", True,
    )
    _erwarte_flag(
        fenster, "holdout_geoeffnet", "A-Fenster-Manifest.fenster", False,
    )
    _erwarte_flag(
        fenster, "seite_b_geoeffnet", "A-Fenster-Manifest.fenster", False,
    )
    _erwarte_flag(
        fenster, "holdout_kerzen_gelesen", "A-Fenster-Manifest.fenster", False,
    )

    summen = _objekt(manifest.get("summen"), "A-Fenster-Manifest.summen")
    _erwarte_flag(
        summen, "holdout_geoeffnet", "A-Fenster-Manifest.summen", False,
    )
    _erwarte_flag(
        summen, "seite_b_geoeffnet", "A-Fenster-Manifest.summen", False,
    )
    _erwarte_flag(
        summen, "holdout_kerzen_gelesen", "A-Fenster-Manifest.summen", False,
    )
    summen_felder = (
        "zeilen", "dev_n", "o_pre", "o_post", "n",
        "o_post_entwicklung", "o_post_im_a_fenster", "a_fenster",
    )
    summen_soll = {
        feld: ganzzahl(
            summen.get(feld), f"A-Fenster-Manifest.summen.{feld}",
        )
        for feld in summen_felder
    }
    dateien = manifest.get("dateien")
    if not isinstance(dateien, list) or not dateien:
        raise Stufe2TrockenlaufFehler(
            "A-Fenster-Manifest enthält keine Liste dateien"
        )
    anzahl_dateien = ganzzahl(
        summen.get("dateien"), "A-Fenster-Manifest.summen.dateien",
    )
    if anzahl_dateien != len(dateien):
        raise Stufe2TrockenlaufFehler(
            "A-Fenster-Manifest.summen.dateien passt nicht zur Liste dateien"
        )

    dateien_map: dict[str, dict[str, Any]] = {}
    berechnet = {feld: 0 for feld in summen_felder}
    for index, roh in enumerate(dateien):
        feld = f"A-Fenster-Manifest.dateien[{index}]"
        if not isinstance(roh, Mapping):
            raise Stufe2TrockenlaufFehler(f"{feld} muss ein Objekt sein")
        symbol = text(roh.get("symbol"), f"{feld}.symbol").upper()
        if symbol in dateien_map:
            raise Stufe2TrockenlaufFehler(
                f"A-Fenster-Manifest: Symbol doppelt: {symbol}"
            )
        eintrag: dict[str, Any] = {
            "symbol": symbol,
            "datei": text(roh.get("datei"), f"{feld}.datei"),
            "ziel_sha256": _sha256_wert(
                roh.get("ziel_sha256"), f"{feld}.ziel_sha256",
            ),
            "nicht_ts_sha256": _sha256_wert(
                roh.get("nicht_ts_sha256"), f"{feld}.nicht_ts_sha256",
            ),
            "qualitaet_ok": wahrheitswert(
                roh.get("qualitaet_ok"), f"{feld}.qualitaet_ok",
            ),
        }
        stoer = roh.get("qualitaet_stoerwarnungen")
        if not isinstance(stoer, list) or any(not isinstance(s, str) for s in stoer):
            raise Stufe2TrockenlaufFehler(
                f"{feld}.qualitaet_stoerwarnungen muss eine Textliste sein"
            )
        eintrag["qualitaet_stoerwarnungen"] = list(stoer)
        for name in summen_felder:
            eintrag[name] = ganzzahl(roh.get(name), f"{feld}.{name}")
            berechnet[name] += eintrag[name]
        if eintrag["zeilen"] - eintrag["dev_n"] != eintrag["a_fenster"]:
            raise Stufe2TrockenlaufFehler(
                "A-Fenster-Manifest: zeilen - dev_n passt nicht zu "
                f"a_fenster ({symbol})"
            )
        if eintrag["dev_n"] - eintrag["o_pre"] != eintrag["o_post_entwicklung"]:
            raise Stufe2TrockenlaufFehler(
                "A-Fenster-Manifest: dev_n - o_pre passt nicht zu "
                f"o_post_entwicklung ({symbol})"
            )
        if (
            eintrag["o_post_im_a_fenster"] + eintrag["n"]
            != eintrag["a_fenster"]
        ):
            raise Stufe2TrockenlaufFehler(
                "A-Fenster-Manifest: o_post_im_a_fenster + n passt nicht zu "
                f"a_fenster ({symbol})"
            )
        dateien_map[symbol] = eintrag

    for name, soll in summen_soll.items():
        if berechnet[name] != soll:
            raise Stufe2TrockenlaufFehler(
                f"A-Fenster-Manifest.summen.{name} passt nicht zur Summe "
                f"der Dateien ({soll} statt {berechnet[name]})"
            )

    universum = _objekt(
        manifest.get("of_universum"), "A-Fenster-Manifest.of_universum",
    )
    roh_symbole = universum.get("symbole_sortiert")
    if not isinstance(roh_symbole, list) or not roh_symbole:
        raise Stufe2TrockenlaufFehler(
            "A-Fenster-Manifest.of_universum.symbole_sortiert fehlt oder ist leer"
        )
    symbole = [
        text(s, f"A-Fenster-Manifest.of_universum.symbole_sortiert[{index}]").upper()
        for index, s in enumerate(roh_symbole)
    ]
    if len(set(symbole)) != len(symbole):
        raise Stufe2TrockenlaufFehler(
            "A-Fenster-Manifest.of_universum.symbole_sortiert enthält doppelte Symbole"
        )
    if symbole != sorted(symbole):
        raise Stufe2TrockenlaufFehler(
            "A-Fenster-Manifest.of_universum.symbole_sortiert ist nicht sortiert"
        )
    anzahl_universum = ganzzahl(
        universum.get("symbole_anzahl"),
        "A-Fenster-Manifest.of_universum.symbole_anzahl",
        minimum=1,
    )
    if anzahl_universum != len(symbole):
        raise Stufe2TrockenlaufFehler(
            "A-Fenster-Manifest.of_universum.symbole_anzahl passt nicht "
            "zur Symbolliste"
        )
    kanonik = _sha256_wert(
        universum.get("symbole_kanonik_sha256"),
        "A-Fenster-Manifest.of_universum.symbole_kanonik_sha256",
    )
    berechnete_kanonik = hashlib.sha256(
        json.dumps(
            symbole, ensure_ascii=False, separators=(",", ":"),
        ).encode("utf-8")
    ).hexdigest()
    if berechnete_kanonik != kanonik:
        raise Stufe2TrockenlaufFehler(
            "A-Fenster-Manifest: Kanonik-Hash der Symbolliste passt nicht"
        )

    universum_dateien: dict[str, dict[str, Any]] = {}
    for symbol in symbole:
        eintrag = dateien_map.get(symbol)
        if eintrag is None:
            raise Stufe2TrockenlaufFehler(
                f"A-Fenster-Manifest: Universum-Symbol fehlt in dateien: {symbol}"
            )
        if eintrag["qualitaet_ok"] is not True or eintrag["qualitaet_stoerwarnungen"]:
            raise Stufe2TrockenlaufFehler(
                f"A-Fenster-Manifest: Symbol {symbol} hat Qualitaetswarnungen"
            )
        if eintrag["o_post_entwicklung"] < MINDEST_O_POST_ENTWICKLUNG:
            raise Stufe2TrockenlaufFehler(
                f"A-Fenster-Manifest: Symbol {symbol} hat "
                f"{eintrag['o_post_entwicklung']} O-post-Entwicklungszeilen "
                f"(weniger als {MINDEST_O_POST_ENTWICKLUNG})"
            )
        if eintrag["a_fenster"] < MINDEST_A_FENSTER_KERZEN:
            raise Stufe2TrockenlaufFehler(
                f"A-Fenster-Manifest: Symbol {symbol} hat "
                f"{eintrag['a_fenster']} A-Fenster-Zeilen "
                f"(weniger als {MINDEST_A_FENSTER_KERZEN})"
            )
        universum_dateien[symbol] = eintrag

    return {
        "manifest_sha256": manifest_sha,
        "erwartete_sha256": erwartet_wert,
        "fenster": {
            "entwicklung_bis_utc_exklusiv": ENTWICKLUNG_BIS_EXKLUSIV_UTC,
            "a_fenster_von_utc": A_FENSTER_VON_UTC,
            "a_fenster_bis_utc": A_FENSTER_BIS_UTC,
            "versiegelt": True,
            "holdout_geoeffnet": False,
            "seite_b_geoeffnet": False,
            "holdout_kerzen_gelesen": False,
        },
        "summen": summen_soll,
        "universum_symbole": set(symbole),
        "universum_anzahl": len(symbole),
        "kanonik_sha256": kanonik,
        "dateien": universum_dateien,
        "summen_a_fenster_universum": sum(
            eintrag["a_fenster"] for eintrag in universum_dateien.values()
        ),
        "summen_o_post_entwicklung_universum": sum(
            eintrag["o_post_entwicklung"]
            for eintrag in universum_dateien.values()
        ),
    }


def _pruefe_entwicklungsbericht(
    entwicklung: Any,
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    if not isinstance(entwicklung, Mapping):
        raise Stufe2TrockenlaufFehler("Entwicklungsbericht muss ein Objekt sein")
    gewinner = entwicklungsgewinner(entwicklung)
    if not gewinner:
        raise Stufe2TrockenlaufFehler(
            "Entwicklungsbericht enthält keine Entwicklungsgewinner"
        )

    paper = _objekt(entwicklung.get("paper"), "Entwicklungsbericht.paper")
    _erwarte_flag(
        paper, "holdout_geoeffnet", "Entwicklungsbericht.paper", False,
    )
    _erwarte_flag(
        paper, "kein_pruefe_holdout", "Entwicklungsbericht.paper", True,
    )
    _erwarte_flag(
        paper, "order_freigabe", "Entwicklungsbericht.paper", False,
    )
    _erwarte_flag(
        paper, "seite_b_geoeffnet", "Entwicklungsbericht.paper", False,
    )

    fenster = _objekt(
        entwicklung.get("fenster"), "Entwicklungsbericht.fenster",
    )
    a_fenster = _objekt(
        fenster.get("a_fenster"),
        "Entwicklungsbericht.fenster.a_fenster",
    )
    _erwarte_text(
        a_fenster, "status",
        "Entwicklungsbericht.fenster.a_fenster",
        "versiegelt_nicht_beruehrt",
    )
    if ganzzahl(
        a_fenster.get("zeilen_geparst"),
        "Entwicklungsbericht.fenster.a_fenster.zeilen_geparst",
    ) != 0:
        raise Stufe2TrockenlaufFehler(
            "Entwicklungsbericht.fenster.a_fenster.zeilen_geparst muss 0 sein"
        )
    for flag in ("geoeffnet", "holdout_preise_an_richter", "ausgewertet"):
        _erwarte_flag(
            a_fenster, flag,
            "Entwicklungsbericht.fenster.a_fenster", False,
        )
    o_pre = _objekt(
        fenster.get("o_pre"), "Entwicklungsbericht.fenster.o_pre",
    )
    _erwarte_flag(
        o_pre, "geparst", "Entwicklungsbericht.fenster.o_pre", False,
    )

    holdout = _objekt(
        entwicklung.get("holdout"), "Entwicklungsbericht.holdout",
    )
    for flag in (
        "holdout_geoeffnet", "holdout_preise_an_richter",
        "seite_b_geoeffnet",
    ):
        _erwarte_flag(
            holdout, flag, "Entwicklungsbericht.holdout", False,
        )
    if ganzzahl(
        holdout.get("holdout_kerzen_geparst"),
        "Entwicklungsbericht.holdout.holdout_kerzen_geparst",
    ) != 0:
        raise Stufe2TrockenlaufFehler(
            "Entwicklungsbericht.holdout.holdout_kerzen_geparst muss 0 sein"
        )
    _erwarte_text(
        holdout, "entwicklung_bis_exklusiv_utc",
        "Entwicklungsbericht.holdout", ENTWICKLUNG_BIS_EXKLUSIV_UTC,
    )
    _erwarte_text(
        holdout, "holdout_beginn_utc",
        "Entwicklungsbericht.holdout", A_FENSTER_VON_UTC,
    )

    bindung = _objekt(
        entwicklung.get("bindung"), "Entwicklungsbericht.bindung",
    )
    a_bindung = _objekt(
        bindung.get("a_fenster_manifest"),
        "Entwicklungsbericht.bindung.a_fenster_manifest",
    )
    manifest_gebunden = _sha256_wert(
        a_bindung.get("sha256"),
        "Entwicklungsbericht.bindung.a_fenster_manifest.sha256",
    )
    universum_bindung = _objekt(
        bindung.get("universum"),
        "Entwicklungsbericht.bindung.universum",
    )
    universum_anzahl = ganzzahl(
        universum_bindung.get("symbole_anzahl"),
        "Entwicklungsbericht.bindung.universum.symbole_anzahl",
        minimum=1,
    )
    universum_kanonik = _sha256_wert(
        universum_bindung.get("kanonik_sha256"),
        "Entwicklungsbericht.bindung.universum.kanonik_sha256",
    )

    registrierung = _objekt(
        entwicklung.get("registrierung"),
        "Entwicklungsbericht.registrierung",
    )
    gates_hash_bericht = _sha256_wert(
        registrierung.get("gates_hash"),
        "Entwicklungsbericht.registrierung.gates_hash",
    )
    registrierung_kandidaten = ganzzahl(
        registrierung.get("kandidaten"),
        "Entwicklungsbericht.registrierung.kandidaten",
        minimum=1,
    )
    for feld, soll in (
        ("holdout_oeffnungen", 0),
        ("holdout_zugriffe_db", 0),
        ("holdout_budget_je_kandidat", HOLDOUT_BUDGET),
    ):
        if feld in registrierung:
            if ganzzahl(
                registrierung.get(feld),
                f"Entwicklungsbericht.registrierung.{feld}",
            ) != soll:
                raise Stufe2TrockenlaufFehler(
                    f"Entwicklungsbericht.registrierung.{feld} muss {soll} sein"
                )

    zusammenfassung = entwicklung.get("zusammenfassung")
    if zusammenfassung is not None:
        zusammenfassung = _objekt(
            zusammenfassung, "Entwicklungsbericht.zusammenfassung",
        )
        for flag in (
            "holdout_geoeffnet", "a_fenster_beruehrt",
            "pruefe_holdout_aufgerufen", "order",
        ):
            if flag in zusammenfassung:
                _erwarte_flag(
                    zusammenfassung, flag,
                    "Entwicklungsbericht.zusammenfassung", False,
                )
        if "holdout_kerzen_geparst" in zusammenfassung:
            if ganzzahl(
                zusammenfassung.get("holdout_kerzen_geparst"),
                "Entwicklungsbericht.zusammenfassung.holdout_kerzen_geparst",
            ) != 0:
                raise Stufe2TrockenlaufFehler(
                    "Entwicklungsbericht.zusammenfassung.holdout_kerzen_geparst "
                    "muss 0 sein"
                )
        if "wfo_bestanden" in zusammenfassung:
            if ganzzahl(
                zusammenfassung.get("wfo_bestanden"),
                "Entwicklungsbericht.zusammenfassung.wfo_bestanden",
            ) != len(gewinner):
                raise Stufe2TrockenlaufFehler(
                    "Entwicklungsbericht.zusammenfassung.wfo_bestanden passt "
                    "nicht zu den Entwicklungsgewinnern"
                )
        if "bestandene_kandidaten" in zusammenfassung:
            liste = zusammenfassung.get("bestandene_kandidaten")
            if not isinstance(liste, list):
                raise Stufe2TrockenlaufFehler(
                    "Entwicklungsbericht.zusammenfassung.bestandene_kandidaten "
                    "muss eine Liste sein"
                )
            schluessel: list[tuple[Any, ...]] = []
            for index, eintrag in enumerate(liste):
                if not isinstance(eintrag, Mapping):
                    raise Stufe2TrockenlaufFehler(
                        "Entwicklungsbericht.zusammenfassung."
                        f"bestandene_kandidaten[{index}] muss ein Objekt sein"
                    )
                schluessel.append((
                    text(
                        eintrag.get("symbol"),
                        "bestandene_kandidaten.symbol",
                    ).upper(),
                    text(
                        eintrag.get("strategie"),
                        "bestandene_kandidaten.strategie",
                    ),
                    ganzzahl(
                        eintrag.get("registrierung_id"),
                        "bestandene_kandidaten.registrierung_id",
                        minimum=1,
                    ),
                    text(
                        eintrag.get("variante"),
                        "bestandene_kandidaten.variante",
                    ),
                ))
            erwartet = [
                (
                    g["symbol"], g["strategie"],
                    g["registrierung_id"], g["variante"],
                )
                for g in gewinner
            ]
            if sorted(schluessel) != sorted(erwartet):
                raise Stufe2TrockenlaufFehler(
                    "Entwicklungsbericht.zusammenfassung.bestandene_kandidaten "
                    "passt nicht zu den Entwicklungsgewinnern"
                )

    bindung_daten = bindung.get("daten")
    dev_zeilen = None
    if isinstance(bindung_daten, Mapping) and "dev_zeilen_geparst" in bindung_daten:
        dev_zeilen = ganzzahl(
            bindung_daten.get("dev_zeilen_geparst"),
            "Entwicklungsbericht.bindung.daten.dev_zeilen_geparst",
        )
    a_manifest_zeilen = None
    if "zeilen_laut_manifest" in a_fenster:
        a_manifest_zeilen = ganzzahl(
            a_fenster.get("zeilen_laut_manifest"),
            "Entwicklungsbericht.fenster.a_fenster.zeilen_laut_manifest",
        )
    a_universum_zeilen = None
    if "zeilen_laut_manifest_der_559" in a_fenster:
        a_universum_zeilen = ganzzahl(
            a_fenster.get("zeilen_laut_manifest_der_559"),
            "Entwicklungsbericht.fenster.a_fenster."
            "zeilen_laut_manifest_der_559",
        )

    info = {
        "manifest_sha256": manifest_gebunden,
        "universum_anzahl": universum_anzahl,
        "universum_kanonik": universum_kanonik,
        "gates_hash": gates_hash_bericht,
        "registrierung_kandidaten": registrierung_kandidaten,
        "dev_zeilen": dev_zeilen,
        "a_manifest_zeilen": a_manifest_zeilen,
        "a_universum_zeilen": a_universum_zeilen,
    }
    return gewinner, info


def _pruefe_bindungen(
    dev_info: Mapping[str, Any], manifest_info: Mapping[str, Any],
) -> None:
    if dev_info["manifest_sha256"] != manifest_info["manifest_sha256"]:
        raise Stufe2TrockenlaufFehler(
            "Entwicklungsbericht.bindung.a_fenster_manifest.sha256 passt "
            "nicht zum A-Fenster-Manifest"
        )
    if dev_info["universum_anzahl"] != manifest_info["universum_anzahl"]:
        raise Stufe2TrockenlaufFehler(
            "Entwicklungsbericht.bindung.universum.symbole_anzahl passt "
            "nicht zum A-Fenster-Manifest"
        )
    if dev_info["universum_kanonik"] != manifest_info["kanonik_sha256"]:
        raise Stufe2TrockenlaufFehler(
            "Entwicklungsbericht.bindung.universum.kanonik_sha256 passt "
            "nicht zum A-Fenster-Manifest"
        )
    if (
        dev_info["a_manifest_zeilen"] is not None
        and dev_info["a_manifest_zeilen"] != manifest_info["summen"]["a_fenster"]
    ):
        raise Stufe2TrockenlaufFehler(
            "Entwicklungsbericht.fenster.a_fenster.zeilen_laut_manifest passt "
            "nicht zum A-Fenster-Manifest"
        )
    if (
        dev_info["a_universum_zeilen"] is not None
        and dev_info["a_universum_zeilen"]
        != manifest_info["summen_a_fenster_universum"]
    ):
        raise Stufe2TrockenlaufFehler(
            "Entwicklungsbericht.fenster.a_fenster."
            "zeilen_laut_manifest_der_559 passt nicht zum A-Fenster-Manifest"
        )
    if (
        dev_info["dev_zeilen"] is not None
        and dev_info["dev_zeilen"]
        != manifest_info["summen_o_post_entwicklung_universum"]
    ):
        raise Stufe2TrockenlaufFehler(
            "Entwicklungsbericht.bindung.daten.dev_zeilen_geparst passt "
            "nicht zum A-Fenster-Manifest"
        )


def _lese_register(db_pfad: Path) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Liest experimente und holdout_zugriffe ausschliesslich mit mode=ro."""
    if not db_pfad.is_file():
        raise Stufe2TrockenlaufFehler(f"Datenbank nicht gefunden: {db_pfad}")
    uri = f"{db_pfad.resolve().as_uri()}?mode=ro"
    try:
        verbindung = sqlite3.connect(uri, uri=True, timeout=15)
    except sqlite3.Error as fehler:
        raise Stufe2TrockenlaufFehler(
            f"Datenbank nicht lesbar (mode=ro): {db_pfad}: {fehler}"
        ) from fehler
    try:
        verbindung.row_factory = sqlite3.Row
        try:
            tabellen = {
                str(zeile[0]) for zeile in verbindung.execute(
                    "SELECT name FROM sqlite_master WHERE type='table'"
                )
            }
            for tabelle in ("experimente", "holdout_zugriffe"):
                if tabelle not in tabellen:
                    raise Stufe2TrockenlaufFehler(
                        f"Datenbank hat keine Tabelle {tabelle}"
                    )
            experimente = [
                dict(zeile)
                for zeile in verbindung.execute(
                    "SELECT * FROM experimente ORDER BY id"
                )
            ]
            zugriffe = [
                dict(zeile)
                for zeile in verbindung.execute(
                    "SELECT symbol, strategie, parameter_hash "
                    "FROM holdout_zugriffe"
                )
            ]
        except sqlite3.Error as fehler:
            raise Stufe2TrockenlaufFehler(
                f"Datenbank nicht lesbar: {db_pfad}: {fehler}"
            ) from fehler
    finally:
        verbindung.close()
    return experimente, zugriffe


def _pruefe_registrierungen(
    gewinner: list[dict[str, Any]],
    experimente: list[dict[str, Any]],
    zugriffe: list[dict[str, Any]],
    *,
    gates_hash_bericht: str,
    gates_hash_erwartet: str | None,
    registrierung_kandidaten: int,
) -> dict[str, Any]:
    of_strategien = set(STRATEGIEN_JE_FAMILIE.values())
    erwartet_gates = None
    if gates_hash_erwartet is not None:
        erwartet_gates = _sha256_wert(
            gates_hash_erwartet, "erwartete Gates-SHA-256",
        )

    register: dict[tuple[str, str, str], dict[str, Any]] = {}
    for index, roh in enumerate(experimente):
        strategie = str(roh.get("strategie") or "").strip()
        if strategie not in of_strategien:
            continue
        symbol = str(roh.get("symbol") or "").strip().upper()
        ph = str(roh.get("parameter_hash") or "").strip()
        if not symbol or not ph:
            raise Stufe2TrockenlaufFehler(
                f"OF-Registerzeile[{index}] ist unvollständig"
            )
        schluessel = (symbol, strategie, ph)
        if schluessel in register:
            raise Stufe2TrockenlaufFehler(
                f"OF-Registerzeile doppelt: {symbol} {strategie} {ph}"
            )
        register[schluessel] = roh

    of_oeffnungen: list[tuple[str, str, str]] = []
    for roh in zugriffe:
        strategie = str(roh.get("strategie") or "").strip()
        if strategie not in of_strategien:
            continue
        symbol = str(roh.get("symbol") or "").strip().upper()
        ph = str(roh.get("parameter_hash") or "").strip()
        of_oeffnungen.append((symbol, strategie, ph))
    if of_oeffnungen:
        raise Stufe2TrockenlaufFehler(
            "Holdout-Protokoll enthält bereits "
            f"{len(of_oeffnungen)} OF-Öffnungen; Stufe-2-Trockenlauf "
            "verweigert (Budget 1, kein Holdout öffnen)"
        )

    for schluessel, zeile in register.items():
        symbol = schluessel[0]
        if text(
            zeile.get("zeitrahmen"), f"Registrierung {symbol}.zeitrahmen",
        ).upper() != "H1":
            raise Stufe2TrockenlaufFehler(
                f"zeitrahmen der Registerzeile ist nicht H1: "
                f"{symbol} {schluessel[1]}"
            )
        budget = ganzzahl(
            zeile.get("holdout_budget"),
            f"Registrierung {symbol}.holdout_budget",
        )
        if budget != HOLDOUT_BUDGET:
            raise Stufe2TrockenlaufFehler(
                f"holdout_budget der Registerzeile ist nicht {HOLDOUT_BUDGET}: "
                f"{symbol} {schluessel[1]} ({budget})"
            )
        try:
            gates_obj = json.loads(
                text(zeile.get("gates"), f"Registrierung {symbol}.gates")
            )
        except ValueError as fehler:
            raise Stufe2TrockenlaufFehler(
                f"Registrierung {symbol}: gates ist kein gültiges JSON"
            ) from fehler
        if not isinstance(gates_obj, Mapping):
            raise Stufe2TrockenlaufFehler(
                f"Registrierung {symbol}: gates muss ein Objekt sein"
            )
        zeile_gates_hash = _sha256_wert(
            zeile.get("gates_hash"), f"Registrierung {symbol}.gates_hash",
        )
        if gates_hash(gates_obj) != zeile_gates_hash:
            raise Stufe2TrockenlaufFehler(
                "gates_hash passt nicht zu gates: "
                f"{symbol} {schluessel[1]}"
            )
        if zeile_gates_hash != gates_hash_bericht:
            raise Stufe2TrockenlaufFehler(
                "gates_hash der Registerzeile passt nicht zum "
                f"Entwicklungsbericht: {symbol} {schluessel[1]}"
            )
        if erwartet_gates is not None and zeile_gates_hash != erwartet_gates:
            raise Stufe2TrockenlaufFehler(
                "Registrierungs-Gates weichen von der aktuellen "
                f"Konfiguration ab: {symbol} {schluessel[1]}"
            )

    je_familie: dict[str, int] = {familie: 0 for familie in FAMILIEN}
    for g in gewinner:
        symbol = g["symbol"]
        strategie = g["strategie"]
        schluessel = (symbol, strategie, g["parameter_hash"])
        zeile = register.get(schluessel)
        if zeile is None:
            raise Stufe2TrockenlaufFehler(
                "Registrierung fehlt für Entwicklungsgewinner: "
                f"{symbol} {strategie} {g['parameter_hash']}"
            )
        zeile_id = ganzzahl(
            zeile.get("id"), f"Registrierung {symbol}.id", minimum=1,
        )
        if zeile_id != g["registrierung_id"]:
            raise Stufe2TrockenlaufFehler(
                f"registrierung_id passt nicht zum Entwicklungsgewinner: "
                f"{symbol} {g['variante']} ({zeile_id} statt "
                f"{g['registrierung_id']})"
            )
        try:
            parameter_db = json.loads(
                text(
                    zeile.get("parameter"),
                    f"Registrierung {symbol}.parameter",
                )
            )
        except ValueError as fehler:
            raise Stufe2TrockenlaufFehler(
                f"Registrierung {symbol} {strategie}: parameter ist kein "
                "gültiges JSON"
            ) from fehler
        if not isinstance(parameter_db, Mapping):
            raise Stufe2TrockenlaufFehler(
                f"Registrierung {symbol}: parameter muss ein Objekt sein"
            )
        if dict(parameter_db) != g["finaler_parameter"] or dict(parameter_db) != g["parameter"]:
            raise Stufe2TrockenlaufFehler(
                "Registerparameter passt nicht zum Entwicklungsgewinner: "
                f"{symbol} {g['variante']}"
            )
        erwarteter_schluessel = paper_schluessel(
            strategie, dict(parameter_db),
        )
        if text(
            zeile.get("paper_schluessel"),
            f"Registrierung {symbol}.paper_schluessel",
        ) != erwarteter_schluessel:
            raise Stufe2TrockenlaufFehler(
                "paper_schluessel der Registerzeile passt nicht: "
                f"{symbol} {g['variante']}"
            )
        je_familie[g["familie"]] += 1

    if len(register) != registrierung_kandidaten:
        raise Stufe2TrockenlaufFehler(
            "OF-Registrierungen unvollständig: "
            f"{len(register)} statt {registrierung_kandidaten}"
        )

    return {
        "geprueft": len(gewinner),
        "ok": len(gewinner),
        "gesamt_geprueft": len(register),
        "gesamt_ok": len(register),
        "je_familie": je_familie,
        "zeitrahmen": "H1",
        "gates_hash": gates_hash_bericht,
        "gates_unveraendert": (
            True if erwartet_gates is not None else None
        ),
        "gegen_aktuelle_config": erwartet_gates is not None,
    }


def trockenlauf(
    entwicklung_pfad: str | Path,
    *,
    manifest_pfad: str | Path,
    db_pfad: str | Path,
    erwartete_entwicklung_sha256: str = ENTWICKLUNGSBERICHT_SHA,
    erwartete_manifest_sha256: str = A_FENSTER_MANIFEST_SHA,
    erwartete_gewinner: int = ERWARTETE_ENTWICKLUNGSGEWINNER,
    erwartete_gewinner_je_familie: Mapping[str, int] = (
        ERWARTETE_GEWINNER_JE_FAMILIE
    ),
    gates_hash_erwartet: str | None = None,
    stand: str | None = None,
) -> dict[str, Any]:
    """Prüft Stufe 2 rein lesend und liefert den Plan mit Kandidatenliste.

    Es wird kein Holdout geöffnet, keine Kerze gelesen und weder Datei noch
    Datenbank geschrieben. Die Datenbank wird nur mit SQLite ``mode=ro``
    gelesen. Jede Abweichung bei Gewinnern, Registrierungen, Budget oder
    A-Fenster-Bindung führt zu ``Stufe2TrockenlaufFehler``.
    """
    erwartet_dev_sha = _sha256_wert(
        erwartete_entwicklung_sha256,
        "erwartete Entwicklungsbericht-SHA-256",
    )
    entwicklung, entwicklung_sha = lade_json_mit_sha(
        entwicklung_pfad, "Entwicklungsbericht",
    )
    if entwicklung_sha != erwartet_dev_sha:
        raise Stufe2TrockenlaufFehler(
            "Entwicklungsbericht hat nicht die gebundene SHA-256 "
            f"({entwicklung_sha} statt {erwartet_dev_sha})"
        )
    manifest, manifest_sha = lade_json_mit_sha(
        manifest_pfad, "A-Fenster-Manifest",
    )
    manifest_info = _pruefe_a_fenster_manifest(
        manifest, manifest_sha,
        erwartete_sha256=erwartete_manifest_sha256,
    )
    gewinner, dev_info = _pruefe_entwicklungsbericht(entwicklung)
    erwartete_anzahl = ganzzahl(
        erwartete_gewinner, "erwartete Gewinnerzahl",
    )
    if len(gewinner) != erwartete_anzahl:
        raise Stufe2TrockenlaufFehler(
            f"Entwicklungsbericht enthält {len(gewinner)} "
            f"Entwicklungsgewinner statt {erwartete_anzahl}"
        )
    if not isinstance(erwartete_gewinner_je_familie, Mapping):
        raise Stufe2TrockenlaufFehler(
            "erwartete Gewinnerverteilung muss ein Objekt sein"
        )
    if set(erwartete_gewinner_je_familie) != set(FAMILIEN):
        raise Stufe2TrockenlaufFehler(
            "erwartete Gewinnerverteilung muss OF-1 und OF-2 nennen"
        )
    erwartete_verteilung = {
        familie: ganzzahl(
            erwartete_gewinner_je_familie.get(familie),
            f"erwartete Gewinner {familie}",
        )
        for familie in FAMILIEN
    }
    if sum(erwartete_verteilung.values()) != erwartete_anzahl:
        raise Stufe2TrockenlaufFehler(
            "erwartete Gewinnerverteilung passt nicht zur erwarteten "
            "Gewinnerzahl"
        )
    ist_verteilung = {
        familie: sum(1 for g in gewinner if g["familie"] == familie)
        for familie in FAMILIEN
    }
    if ist_verteilung != erwartete_verteilung:
        raise Stufe2TrockenlaufFehler(
            "Entwicklungsgewinner je Familie weichen ab: "
            f"{ist_verteilung} statt {erwartete_verteilung}"
        )
    _pruefe_bindungen(dev_info, manifest_info)

    for g in gewinner:
        if g["symbol"] not in manifest_info["universum_symbole"]:
            raise Stufe2TrockenlaufFehler(
                "Entwicklungsgewinner ist nicht im A-Fenster-Universum: "
                f"{g['symbol']} {g['variante']}"
            )

    experimente, zugriffe = _lese_register(Path(db_pfad))
    registrierung_info = _pruefe_registrierungen(
        gewinner, experimente, zugriffe,
        gates_hash_bericht=dev_info["gates_hash"],
        gates_hash_erwartet=gates_hash_erwartet,
        registrierung_kandidaten=dev_info["registrierung_kandidaten"],
    )

    kandidaten: list[dict[str, Any]] = []
    for g in sorted(
        gewinner,
        key=lambda e: (
            e["symbol"], e["familie"], e["variante"],
            e["strategie"], e["parameter_hash"],
        ),
    ):
        datei = manifest_info["dateien"][g["symbol"]]
        kandidaten.append({
            "symbol": g["symbol"],
            "familie": g["familie"],
            "strategie": g["strategie"],
            "variante": g["variante"],
            "parameter": dict(g["finaler_parameter"]),
            "parameter_hash": g["parameter_hash"],
            "paper_schluessel": paper_schluessel(
                g["strategie"], dict(g["finaler_parameter"]),
            ),
            "registrierung_id": g["registrierung_id"],
            "holdout_budget": HOLDOUT_BUDGET,
            "holdout_oeffnungen": 0,
            "erwartete_oeffnungen": ERWARTETE_OEFFNUNGEN,
            "rest_budget": HOLDOUT_BUDGET - 0,
            "a_fenster_von_utc": A_FENSTER_VON_UTC,
            "a_fenster_bis_utc": A_FENSTER_BIS_UTC,
            "a_fenster_datei": datei["datei"],
            "a_fenster_zeilen": datei["a_fenster"],
            "a_fenster_ziel_sha256": datei["ziel_sha256"],
            "a_fenster_nicht_ts_sha256": datei["nicht_ts_sha256"],
        })

    je_familie: dict[str, dict[str, int]] = {}
    je_variante: dict[str, int] = {}
    for familie in FAMILIEN:
        eigene = [k for k in kandidaten if k["familie"] == familie]
        je_familie[familie] = {
            "entwicklungsgewinner": len(eigene),
            "registrierungen_ok": sum(
                1 for k in eigene if k["registrierung_id"] >= 1
            ),
            "budget_summe": sum(k["holdout_budget"] for k in eigene),
            "erwartete_oeffnungen": sum(
                k["erwartete_oeffnungen"] for k in eigene
            ),
            "a_fenster_zeilen": sum(k["a_fenster_zeilen"] for k in eigene),
        }
    for k in kandidaten:
        je_variante[k["variante"]] = je_variante.get(k["variante"], 0) + 1

    zusammenfassung = {
        "entwicklungsgewinner": len(kandidaten),
        "registrierungen_ok": registrierung_info["ok"],
        "budget_je_kandidat": HOLDOUT_BUDGET,
        "budget_summe": sum(k["holdout_budget"] for k in kandidaten),
        "holdout_oeffnungen": sum(k["holdout_oeffnungen"] for k in kandidaten),
        "erwartete_oeffnungen": sum(
            k["erwartete_oeffnungen"] for k in kandidaten
        ),
        "a_fenster_gebunden": True,
        "holdout_geoeffnet": False,
        "datenbank_geaendert": False,
        "je_familie": je_familie,
    }
    pruefungen = {
        "entwicklungsgewinner": {
            "geprueft": len(gewinner),
            "ok": len(gewinner),
            "erwartet": erwartete_anzahl,
            "erwartet_je_familie": erwartete_verteilung,
            "je_familie": {
                familie: je_familie[familie]["entwicklungsgewinner"]
                for familie in FAMILIEN
            },
            "je_variante": je_variante,
        },
        "registrierungen": registrierung_info,
        "budget": {
            "geprueft": len(kandidaten),
            "budget_je_kandidat": HOLDOUT_BUDGET,
            "budget_summe": sum(k["holdout_budget"] for k in kandidaten),
            "holdout_oeffnungen": 0,
            "of_holdout_oeffnungen_in_db": 0,
            "rest_budget": sum(k["rest_budget"] for k in kandidaten),
            "genau_eine_erwartet": True,
        },
        "a_fenster": {
            "gebunden": True,
            "schema": SCHEMA_A_FENSTER,
            "manifest_sha256": manifest_info["manifest_sha256"],
            "manifest_sha256_erwartet": manifest_info["erwartete_sha256"],
            **manifest_info["fenster"],
            "universum_symbole": manifest_info["universum_anzahl"],
            "universum_kanonik_sha256": manifest_info["kanonik_sha256"],
            "gewinner_im_universum": len(kandidaten),
            "gewinner_mit_a_fenster": len(kandidaten),
            "gewinner_a_fenster_zeilen": sum(
                k["a_fenster_zeilen"] for k in kandidaten
            ),
            "manifest_a_fenster_zeilen": manifest_info["summen"]["a_fenster"],
        },
    }
    return {
        "schema": SCHEMA,
        "stand": _stand(stand),
        "status": "stufe2_trockenlauf_bereit",
        "read_only": True,
        "holdout_geoeffnet": False,
        "holdout_kerzen_geparst": 0,
        "pruefe_holdout_aufgerufen": False,
        "datenbank_geaendert": False,
        "datenbank_modus": "ro",
        "paper": {
            "paper_only": True,
            "order_freigabe": False,
            "keine_order": True,
            "kein_broker": True,
            "kein_pruefe_holdout": True,
        },
        "bindung": {
            "entwicklung": {
                "pfad": str(Path(entwicklung_pfad)),
                "sha256": entwicklung_sha,
            },
            "a_fenster_manifest": {
                "pfad": str(Path(manifest_pfad)),
                "sha256": manifest_info["manifest_sha256"],
                "erwartet_sha256": manifest_info["erwartete_sha256"],
            },
            "universum": {
                "symbole_anzahl": manifest_info["universum_anzahl"],
                "kanonik_sha256": manifest_info["kanonik_sha256"],
            },
            "datenbank": {
                "pfad": str(Path(db_pfad)),
                "modus": "ro",
            },
        },
        "pruefungen": pruefungen,
        "plan": {
            "gegenstand": "Stufe 2 Holdout OF-1/OF-2",
            "regel": (
                "Je Entwicklungsgewinner genau eine Holdout-Oeffnung im "
                "gebundenen A-Fenster; Protokollzeile vor der Rechnung "
                "(fail-closed); Budget 1; kein Nachruecken; kein Zweitbester; "
                "zusaetzlich Gebuehrenbedingung 2x/4x/8x."
            ),
            "genau_eine_oeffnung_je_kandidat": True,
            "holdout_budget_je_kandidat": HOLDOUT_BUDGET,
            "kandidaten": len(kandidaten),
            "erwartete_oeffnungen": len(kandidaten),
            "holdout_geoeffnet": False,
            "keine_db_aenderung": True,
            "keine_kerzen_gelesen": True,
        },
        "zusammenfassung": zusammenfassung,
        "kandidaten": kandidaten,
    }
