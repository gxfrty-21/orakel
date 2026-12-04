"""Confidence-Routing ohne Sprachmodell (Spezifikation §8, FR-9, FR-11).

Die Entscheidungs-Engine ist die einzige Stelle, die Routen vergibt, und eine
reine Funktion: gleiche Merkmale und Regeln ergeben immer dieselbe Route.

Je Fall vier Teilwerte in [0, 1] (Relevanz, Belegtheit, Mehrdeutigkeit,
Freigabeverdacht), daraus::

    roh = w_r*relevanz + w_g*belegtheit - w_m*mehrdeutigkeit - w_f*freigabeverdacht
    p   = kalibrierung(roh)        # monoton; ohne Messung nur auf [0, 1] begrenzt

Abweichung von der Spezifikation: Es gibt **keine Route ``claude``**. Der
Crawler ruft kein Sprachmodell auf; was nicht sicher entscheidbar ist, geht als
offene Freigabe an einen Menschen (``human``) und bleibt ``pending``.

- ``daten_uebernehmen`` (je Seite): Freigabeverdacht ≥ ``freigabe_ab`` →
  ``human``; ``p ≥ schwelle_deterministisch`` → übernehmen; ``p <
  schwelle_verwerfen`` → verwerfen; dazwischen → ``human``.
- ``link_folgen`` (je neuem Ziel): Freigabeverdacht ≥ ``freigabe_ab`` →
  ``human`` (das Ziel wird erst nach einem Ja eingereiht); ``p <
  schwelle_verwerfen`` → nicht folgen; sonst folgen mit Priorität ``p``. Ein
  mittleres Band an Menschen gibt es für Links nicht: Welche Links tatsächlich
  geholt werden, entscheidet das Seitenbudget nach Priorität, nicht ein Mensch
  je Link.
"""
from __future__ import annotations

import hashlib
import json
import math
import re
from dataclasses import asdict, dataclass, field
from typing import Any

DETERMINISTISCH = "deterministic"
MENSCH = "human"

LINK_FOLGEN = "link_folgen"
DATEN_UEBERNEHMEN = "daten_uebernehmen"

FOLGEN = "folgen"
NICHT_FOLGEN = "nicht_folgen"
UEBERNEHMEN = "uebernehmen"
VERWERFEN = "verwerfen"
OFFEN = "offen"

# Muster für Freigabeverdacht in URL oder Ankertext; offengelegt, nicht gelernt.
# Bewusst eng gefasst, damit Fachbegriffe wie «Girokonto» oder «Handelsregister»
# nicht als Verdacht gelten; ein Treffer heisst nur «Mensch entscheidet».
VERDACHTSMUSTER = re.compile(
    r"anmelden|abmelden|login|log-in|logout|signin|sign-in|signup|sign-up|benutzerkonto"
    r"|passwort|password|kennwort|warenkorb|checkout|bezahlen|payment|löschen|loeschen"
    r"|delete|abonnieren|subscribe|action=(?:edit|delete|submit)")
GENERISCHE_ANKER = frozenset({
    "hier", "mehr", "weiter", "link", "klick", "klicken", "details", "lesen",
    "here", "more", "click", "read", "next", "zurück", "back",
})
STANDARD_STICHWORTE = 0.5  # Relevanzanteil, wenn kein Laufziel (Stichworte) gesetzt ist


def _begrenzt(wert: float) -> float:
    return min(1.0, max(0.0, wert))


@dataclass(frozen=True, slots=True)
class Regeln:
    """Gewichte, Schwellen und Laufziel; jede Änderung ergibt eine neue ``regel_version``."""

    stichworte: tuple[str, ...] = ()
    gewicht_relevanz: float = 0.7
    gewicht_belegtheit: float = 0.3
    gewicht_mehrdeutigkeit: float = 0.3
    gewicht_freigabe: float = 0.5
    schwelle_deterministisch: float = 0.95
    schwelle_verwerfen: float = 0.3
    freigabe_ab: float = 0.6
    # Stützpunkte (roh, p) einer gemessenen Kalibrierung; leer = nicht kalibriert.
    kalibrierung: tuple[tuple[float, float], ...] = field(default=())

    @property
    def regel_version(self) -> str:
        daten = json.dumps(asdict(self), sort_keys=True, ensure_ascii=False)
        return hashlib.sha256(daten.encode("utf-8")).hexdigest()[:12]

    @property
    def kalibriert(self) -> bool:
        return bool(self.kalibrierung)

    def kalibrieren(self, roh: float) -> float:
        """Monotone Abbildung ``roh`` → ``p``; stückweise linear zwischen Stützpunkten."""
        if not self.kalibrierung:
            return _begrenzt(roh)
        punkte = self.kalibrierung
        if roh <= punkte[0][0]:
            return punkte[0][1]
        for (x0, y0), (x1, y1) in zip(punkte, punkte[1:]):
            if roh <= x1:
                return y0 + (y1 - y0) * (roh - x0) / (x1 - x0)
        return punkte[-1][1]


def regeln_pruefen(r: Regeln) -> Regeln:
    for name in ("gewicht_relevanz", "gewicht_belegtheit", "gewicht_mehrdeutigkeit",
                 "gewicht_freigabe"):
        wert = getattr(r, name)
        if not math.isfinite(wert) or wert < 0:
            raise ValueError(f"config.toml: [crawler.routing] {name} muss >= 0 sein")
    for name in ("schwelle_deterministisch", "schwelle_verwerfen", "freigabe_ab"):
        wert = getattr(r, name)
        if not math.isfinite(wert) or not 0 <= wert <= 1:
            raise ValueError(f"config.toml: [crawler.routing] {name} muss zwischen 0 und 1 liegen")
    if r.schwelle_verwerfen >= r.schwelle_deterministisch:
        raise ValueError("config.toml: [crawler.routing] schwelle_verwerfen muss kleiner als "
                         "schwelle_deterministisch sein")
    punkte = r.kalibrierung
    if punkte:
        if len(punkte) < 2:
            raise ValueError("config.toml: [crawler.routing] kalibrierung braucht >= 2 Punkte")
        for (x0, y0), (x1, y1) in zip(punkte, punkte[1:]):
            if not x0 < x1 or y1 < y0:
                raise ValueError("config.toml: [crawler.routing] kalibrierung muss streng "
                                 "steigende roh-Werte und monotone p-Werte haben")
        if not all(0 <= y <= 1 for _x, y in punkte):
            raise ValueError("config.toml: [crawler.routing] kalibrierung: p muss in [0, 1] liegen")
    if any(not s.strip() for s in r.stichworte):
        raise ValueError("config.toml: [crawler.routing] stichworte darf keine leeren Texte enthalten")
    return r


def regeln_aus_dict(werte: dict[str, Any] | None) -> Regeln:
    werte = dict(werte or {})
    unbekannt = set(werte) - set(Regeln.__dataclass_fields__)
    if unbekannt:
        raise ValueError(f"config.toml: [crawler.routing] unbekannte Felder: {sorted(unbekannt)}")
    felder: dict[str, Any] = {}
    for name, wert in werte.items():
        if name == "stichworte":
            if not isinstance(wert, (list, tuple)) or not all(isinstance(s, str) for s in wert):
                raise ValueError("config.toml: [crawler.routing] stichworte muss eine Textliste sein")
            felder[name] = tuple(s.strip() for s in wert)
        elif name == "kalibrierung":
            try:
                felder[name] = tuple((float(x), float(y)) for x, y in wert)
            except (TypeError, ValueError):
                raise ValueError("config.toml: [crawler.routing] kalibrierung muss eine Liste "
                                 "von [roh, p]-Paaren sein") from None
        else:
            if isinstance(wert, bool) or not isinstance(wert, (int, float)):
                raise ValueError(f"config.toml: [crawler.routing] {name} muss eine Zahl sein")
            felder[name] = float(wert)
    return regeln_pruefen(Regeln(**felder))


# ---------- Entscheidung ----------
PFLICHTFELDER = ("gegenstand", "bezug", "merkmale", "teilwerte", "rohwert", "konfidenz",
                 "schwelle", "route", "ergebnis", "begruendung", "regel_version")


@dataclass(frozen=True, slots=True)
class Entscheidung:
    gegenstand: str
    bezug: str
    merkmale: dict[str, Any]
    teilwerte: dict[str, float]
    rohwert: float
    konfidenz: float
    schwelle: float
    route: str
    ergebnis: str
    begruendung: str
    regel_version: str

    def pruefen(self) -> Entscheidung:
        """Protokollpflicht: Fehlt ein Feld, ist die Entscheidung ungültig."""
        for name in PFLICHTFELDER:
            wert = getattr(self, name)
            if wert is None or wert == "" or wert == {}:
                raise ValueError(f"Entscheidung ohne Pflichtfeld {name!r}")
        if set(self.teilwerte) != {"relevanz", "belegtheit", "mehrdeutigkeit",
                                   "freigabeverdacht"}:
            raise ValueError("Entscheidung ohne alle vier Teilwerte")
        if self.route not in (DETERMINISTISCH, MENSCH):
            raise ValueError(f"Unbekannte Route {self.route!r}")
        if (self.route == MENSCH) != (self.ergebnis == OFFEN):
            raise ValueError("Nur die Route human lässt das Ergebnis offen")
        return self


def _treffer(text: str, stichworte: tuple[str, ...]) -> list[str]:
    klein = text.lower()
    return sorted({s for s in stichworte if s.lower() in klein})


def _verdacht(*texte: str) -> list[str]:
    return sorted({m.group(0) for t in texte for m in VERDACHTSMUSTER.finditer(t.lower())})


def _entscheiden(gegenstand: str, bezug: str, merkmale: dict[str, Any],
                 teilwerte: dict[str, float], regeln: Regeln) -> Entscheidung:
    roh = (regeln.gewicht_relevanz * teilwerte["relevanz"]
           + regeln.gewicht_belegtheit * teilwerte["belegtheit"]
           - regeln.gewicht_mehrdeutigkeit * teilwerte["mehrdeutigkeit"]
           - regeln.gewicht_freigabe * teilwerte["freigabeverdacht"])
    roh = round(roh, 6)
    p = round(regeln.kalibrieren(roh), 6)
    werte = ", ".join(f"{k} {v:.2f}" for k, v in teilwerte.items())
    if teilwerte["freigabeverdacht"] >= regeln.freigabe_ab:
        route, ergebnis, schwelle = MENSCH, OFFEN, regeln.freigabe_ab
        grund = (f"Freigabeverdacht {teilwerte['freigabeverdacht']:.2f} >= "
                 f"{regeln.freigabe_ab:.2f} ({', '.join(merkmale.get('verdacht', []))})")
    elif gegenstand == LINK_FOLGEN:
        schwelle = regeln.schwelle_verwerfen
        route = DETERMINISTISCH
        if p < schwelle:
            ergebnis, grund = NICHT_FOLGEN, f"p {p:.3f} < {schwelle:.2f}"
        else:
            ergebnis, grund = FOLGEN, f"p {p:.3f} >= {schwelle:.2f}, Priorität {p:.3f}"
    elif p >= regeln.schwelle_deterministisch:
        route, ergebnis, schwelle = DETERMINISTISCH, UEBERNEHMEN, regeln.schwelle_deterministisch
        grund = f"p {p:.3f} >= {schwelle:.2f}"
    elif p < regeln.schwelle_verwerfen:
        route, ergebnis, schwelle = DETERMINISTISCH, VERWERFEN, regeln.schwelle_verwerfen
        grund = f"p {p:.3f} < {schwelle:.2f}"
    else:
        route, ergebnis, schwelle = MENSCH, OFFEN, regeln.schwelle_deterministisch
        grund = (f"unsicher: {regeln.schwelle_verwerfen:.2f} <= p {p:.3f} < "
                 f"{regeln.schwelle_deterministisch:.2f}")
    return Entscheidung(gegenstand, bezug, merkmale, teilwerte, roh, p, schwelle, route,
                        ergebnis, f"{grund}; {werte}", regeln.regel_version).pruefen()


def link_folgen(bezug: str, *, ankertext: str, art: str, im_rahmen: bool, tiefe_ziel: int,
                max_tiefe: int, regeln: Regeln) -> Entscheidung:
    """Soll das Ziel eines Verweises eingereiht werden, und mit welcher Priorität?"""
    treffer = _treffer(f"{ankertext} {bezug}", regeln.stichworte)
    verdacht = _verdacht(bezug, ankertext)
    anker = ankertext.strip().lower()
    merkmale: dict[str, Any] = {
        "art": art, "im_rahmen": im_rahmen, "tiefe_ziel": tiefe_ziel, "max_tiefe": max_tiefe,
        "ankertext_laenge": len(ankertext.strip()), "stichworte": treffer, "verdacht": verdacht,
        "ankertext_generisch": anker in GENERISCHE_ANKER,
    }
    anteil = min(1.0, len(treffer)) if regeln.stichworte else STANDARD_STICHWORTE
    relevanz = (0.6 * anteil + 0.25 * (1 - tiefe_ziel / (max_tiefe + 1))
                + 0.15 * (art == "zitat"))
    belegtheit = 1.0 if art == "zitat" else (0.2 if im_rahmen else 0.7)
    if not anker:
        mehrdeutigkeit = 0.7
    elif anker in GENERISCHE_ANKER or len(anker) < 3:
        mehrdeutigkeit = 0.5
    else:
        mehrdeutigkeit = 0.1
    teilwerte = {"relevanz": round(_begrenzt(relevanz), 6), "belegtheit": belegtheit,
                 "mehrdeutigkeit": mehrdeutigkeit, "freigabeverdacht": 0.8 if verdacht else 0.0}
    return _entscheiden(LINK_FOLGEN, bezug, merkmale, teilwerte, regeln)


def daten_uebernehmen(bezug: str, *, titel: str, haupttext: str, sprache: str | None,
                      zitate: int, belege: int, regeln: Regeln) -> Entscheidung:
    """Soll der Inhalt einer Seite an die Abteilungen gehen?"""
    titel_treffer = _treffer(titel, regeln.stichworte)
    text_treffer = _treffer(haupttext, regeln.stichworte)
    verdacht = _verdacht(bezug, titel)
    merkmale: dict[str, Any] = {
        "zeichenzahl": len(haupttext), "sprache": sprache, "zitate": zitate, "belege": belege,
        "stichworte_titel": titel_treffer, "stichworte_text": text_treffer, "verdacht": verdacht,
    }
    if regeln.stichworte:
        relevanz = 0.5 * min(1.0, len(titel_treffer)) + 0.5 * min(1.0, len(text_treffer) / 3)
    else:
        relevanz = STANDARD_STICHWORTE
    belegtheit = 0.5 * min(1.0, len(haupttext) / 2000) + 0.5 * min(1.0, (zitate + belege) / 5)
    mehrdeutigkeit = max(0.5 if sprache is None else 0.1, 0.5 if len(haupttext) < 300 else 0.1)
    teilwerte = {"relevanz": round(_begrenzt(relevanz), 6),
                 "belegtheit": round(_begrenzt(belegtheit), 6),
                 "mehrdeutigkeit": mehrdeutigkeit, "freigabeverdacht": 0.8 if verdacht else 0.0}
    return _entscheiden(DATEN_UEBERNEHMEN, bezug, merkmale, teilwerte, regeln)
