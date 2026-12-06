"""Spider Intelligence — das Informationsnetzwerk.

Regeln, an die sich dieser Code hält:
- Nur frei zugängliche Quellen (RSS).
- robots.txt wird vor jedem Abruf geprüft.
- Ein Abruf pro Host höchstens alle `min_abstand_sekunden`.
- Grössenlimit pro Antwort, harter Timeout.
- Dubletten werden über URL und Titel-Hash erkannt.
- Jede Erkenntnis behält ihre Quelle.

Ohne Netzwerkzugang bricht nichts: Der Lauf meldet die Fehler und macht weiter.
"""

from __future__ import annotations

import hashlib
import html as html_mod
import json
import os
import re
import time
import urllib.error
import urllib.request
import xml.etree.ElementTree as ET
from collections.abc import Iterable, Mapping
from dataclasses import dataclass, field
from typing import Any, Callable
from urllib.parse import urlparse
from urllib.robotparser import RobotFileParser

from . import latenz
from .crawler.einstellungen import KONTAKT_VARIABLE
from .kern.db import Facts, jetzt
from .knowledge import Vault

MAX_BYTES = 2_000_000

# Domains mit hoher Quellenqualität (Notenbanken, Statistik, etablierte Presse)
SERIOESE_DOMAINS = {
    "federalreserve.gov", "ecb.europa.eu", "bis.org", "imf.org", "oecd.org",
    "destatis.de", "bls.gov", "bea.gov", "sec.gov", "europa.eu",
    "reuters.com", "ft.com", "bloomberg.com", "wsj.com", "bbc.co.uk",
    "finance.yahoo.com", "apnews.com", "handelsblatt.com", "faz.net", "nzz.ch",
}

SENSATIONSWORTE = (
    "garantiert", "sicher reich", "verdopple", "100 % rendite", "geheimtipp",
    "wirst du nicht glauben", "krypto-millionär", "sofort kaufen",
)

# Marktbezug: Welche Symbole betrifft ein Text?
SYMBOL_WOERTER: dict[str, tuple[str, ...]] = {
    "EURUSD": ("ezb", "ecb", "euro", "eurozone", "eur/usd", "euro area"),
    "USDJPY": ("boj", "bank of japan", "yen", "japan"),
    "GBPUSD": ("boe", "bank of england", "pfund", "pound", "uk inflation"),
    "US500": ("s&p", "s&p 500", "wall street", "nasdaq", "aktien", "equities", "us-aktien"),
    "US30": ("dow", "dow jones", "industrials"),
    "GER40": ("dax", "german stocks", "deutsche börse"),
    "XAUUSD": ("gold", "goldpreis", "bullion"),
    "XTIUSD": ("öl", "oil", "crude", "opec", "brent", "wti"),
    "BTCUSD": ("bitcoin", "btc", "krypto", "crypto"),
}


@dataclass(slots=True)
class Artikel:
    quelle: str
    typ: str
    titel: str
    url: str
    veroeffentlicht: str | None = None
    zusammenfassung: str = ""
    qualitaet: float = 0.0
    symbole: list[str] = field(default_factory=list)
    gewicht: float = 0.5
    abgerufen_am: str = ""

    @property
    def titel_hash(self) -> str:
        normal = re.sub(r"[^a-z0-9äöü]+", "", self.titel.lower())
        return hashlib.sha256(normal.encode("utf-8")).hexdigest()[:32]


def _text_saeubern(roh: str, grenze: int = 600) -> str:
    ohne_tags = re.sub(r"<[^>]+>", " ", roh or "")
    text = html_mod.unescape(ohne_tags)
    return re.sub(r"\s+", " ", text).strip()[:grenze]


def _text_aus_html(roh: str) -> str:
    """Liest den sichtbaren Text einer Seite. Skripte, Navigation und Fusszeilen fliegen raus."""
    ohne = re.sub(r"(?is)<(script|style|noscript|svg)[^>]*>.*?</\1>", " ", roh or "")
    ohne = re.sub(r"(?is)<(header|footer|nav|aside)[^>]*>.*?</\1>", " ", ohne)
    text = re.sub(r"(?s)<[^>]+>", " ", ohne)
    return re.sub(r"\s+", " ", html_mod.unescape(text)).strip()


def _symbole_erkennen(text: str) -> list[str]:
    klein = text.lower()
    return [symbol for symbol, woerter in SYMBOL_WOERTER.items()
            if any(w in klein for w in woerter)]


def _qualitaet(quelle_gewicht: float, url: str, titel: str, text: str,
              typ: str = "") -> float:
    """Heuristik, offen dokumentiert. Keine KI-Bewertung, keine erfundene Zahl.

    Forenbeiträge sind naturgemäss kurz; ohne eigene Regel fielen echte
    Diskussionen unter die Mindestqualität. Ein Beitrag ab 400 Zeichen mit
    Marktbegriff gilt deshalb als brauchbar, kurze Einzeiler weiterhin nicht.
    """
    wert = 0.15 + 0.35 * quelle_gewicht
    host = urlparse(url).netloc.lower().removeprefix("www.")
    if any(host.endswith(d) for d in SERIOESE_DOMAINS):
        wert += 0.2
    if len(text) >= 400:
        wert += 0.15
    elif len(text) < 80:
        wert -= 0.1
    if re.search(r"\d", text):
        wert += 0.05
    if re.search(r"\d{1,2}\.\s?\d{1,2}\.|\b20\d\d\b", text):
        wert += 0.05
    if any(w in (titel + " " + text).lower() for w in SENSATIONSWORTE):
        wert -= 0.35
    if titel.isupper() or titel.count("!") >= 2:
        wert -= 0.1
    if typ == "forum":
        if len(text) >= 400 and _symbole_erkennen(titel + " " + text):
            wert += 0.2
        else:
            wert -= 0.1
    return round(max(0.0, min(1.0, wert)), 2)


# Begriffe, die unabhängig von der Quelle auf ein marktbewegendes Ereignis deuten.
# Reine Stichwortliste, offen dokumentiert — keine KI-Bewertung.
KRITISCHE_BEGRIFFE = re.compile(
    r"\b(zoll|zölle|zoelle|tariff|tariffs|leitzins|zinsentscheid|rate cut|rate hike|"
    r"sanktion|sanktionen|sanction|sanctions|krieg|notstand|staatspleite|default|"
    r"insolvenz|bankrott|bank run|chapter 11|opec|lockdown)\b",
    re.IGNORECASE,
)


# Meldungen, die älter sind, sind keine Frühwarnung mehr — auch wenn die Quelle
# hochwertig ist. Sie werden als «normal» geführt, mit sichtbarem Grund.
MAX_ALTER_TAGE_PRIORITAET = 3


def _alter_tage(veroeffentlicht: str | None) -> float | None:
    if not veroeffentlicht:
        return None
    try:
        from datetime import datetime, timezone
        from email.utils import parsedate_to_datetime

        zeit = parsedate_to_datetime(veroeffentlicht)
        if zeit.tzinfo is None:
            zeit = zeit.replace(tzinfo=timezone.utc)
        return (datetime.now(timezone.utc) - zeit).total_seconds() / 86400
    except Exception:
        return None


def _prioritaet(artikel: Artikel, gewicht: float) -> tuple[str, str]:
    """Kritisch / Wichtig / Normal aus nachvollziehbaren Signalen.

    Regeln (bewusst einfach und prüfbar):
    - kritisch: Schlüsselbegriff und Qualität >= 0.55, oder Marktbezug + Qualität
      >= 0.7 bei Notenbank-/Unternehmensquelle bzw. Quellengewicht >= 0.9.
    - wichtig: Marktbezug und Qualität >= 0.6, oder hohes Quellengewicht.
    - normal: alles übrige.
    Die Begründung wird mitgespeichert, damit die Stufe nicht als Blackbox wirkt.
    """
    text = f"{artikel.titel} {artikel.zusammenfassung}"
    treffer = sorted({m.group(0).lower() for m in KRITISCHE_BEGRIFFE.finditer(text)})
    hohe_quelle = artikel.typ in ("notenbank", "unternehmensbericht") or gewicht >= 0.9
    teile = [f"Quelle {artikel.typ} (Gewicht {gewicht:.2f})",
             f"Qualität {artikel.qualitaet:.2f}",
             ("Marktbezug " + ", ".join(artikel.symbole)) if artikel.symbole else "kein Marktbezug"]
    if treffer:
        teile.append("Schlüsselbegriff " + ", ".join(treffer[:3]))
    alter = _alter_tage(artikel.veroeffentlicht)
    if alter is not None and alter > MAX_ALTER_TAGE_PRIORITAET:
        return "normal", f"normal: {alter:.0f} Tage alt; " + "; ".join(teile)
    if treffer and artikel.qualitaet >= 0.55:
        return "kritisch", "kritisch: " + "; ".join(teile)
    if artikel.symbole and artikel.qualitaet >= 0.7 and hohe_quelle:
        return "kritisch", "kritisch: " + "; ".join(teile)
    if (artikel.symbole and artikel.qualitaet >= 0.6) or hohe_quelle:
        return "wichtig", "wichtig: " + "; ".join(teile)
    return "normal", "normal: " + "; ".join(teile)


def _symbole_lesen(wert: Any) -> list[str]:
    """Liest die gespeicherte Symbolspalte als Liste, ohne etwas zu ergänzen."""
    if isinstance(wert, (list, tuple, set)):
        return [str(s) for s in wert if str(s).strip()]
    if not wert:
        return []
    try:
        geladen = json.loads(wert)
    except (TypeError, ValueError):
        return []
    if not isinstance(geladen, list):
        return []
    return [str(s) for s in geladen if str(s).strip()]


def netz_aus_artikeln(
    zeilen: Iterable[Mapping[str, Any]], max_knoten: int = 60
) -> dict[str, Any]:
    """Baut den Netz-Snapshot der Spider-Ansicht aus gespeicherten Artikeln.

    Knoten sind Quellen, Artikel und erkannte Symbole, Kanten führen von der
    Quelle zum Artikel und vom Artikel zum Symbol. Es werden ausschließlich
    gespeicherte Werte verwendet; nichts wird ergänzt oder geschätzt. Reicht das
    Knotenbudget nicht, bleiben die zuerst gelieferten Artikel erhalten und
    ``gekuerzt`` wird gesetzt.
    """
    knoten: dict[str, dict[str, Any]] = {}
    kanten: list[dict[str, Any]] = []
    gesehen: set[tuple[str, str, str]] = set()
    gekuerzt = False

    def lege_knoten(kennung: str, label: str, typ: str, tiefe: int) -> bool:
        if kennung in knoten:
            return True
        if len(knoten) >= max_knoten:
            return False
        knoten[kennung] = {"id": kennung, "label": label, "typ": typ, "tiefe": tiefe}
        return True

    def fuge_kante(von: str, nach: str, art: str) -> None:
        schluessel = (von, nach, art)
        if schluessel in gesehen:
            return
        gesehen.add(schluessel)
        kanten.append({"von": von, "nach": nach, "art": art})

    for zeile in zeilen:
        artikel_id = zeile.get("id")
        if artikel_id is None:
            continue
        quelle = str(zeile.get("quelle") or "unbekannte Quelle").strip()
        titel = str(zeile.get("titel") or zeile.get("url") or "Artikel").strip()
        quelle_kennung = f"q:{quelle}"
        artikel_kennung = f"a:{artikel_id}"
        if not lege_knoten(quelle_kennung, quelle, "quelle", 0):
            gekuerzt = True
            break
        if not lege_knoten(artikel_kennung, titel if len(titel) <= 70 else titel[:69] + "…",
                           "artikel", 1):
            gekuerzt = True
            break
        fuge_kante(quelle_kennung, artikel_kennung, "quelle")
        for symbol in _symbole_lesen(zeile.get("symbole")):
            symbol_kennung = f"s:{symbol}"
            if not lege_knoten(symbol_kennung, symbol, "symbol", 2):
                gekuerzt = True
                continue
            fuge_kante(artikel_kennung, symbol_kennung, "symbol")

    sortiert = sorted(knoten.values(), key=lambda k: (k["tiefe"], k["label"], k["id"]))
    return {
        "knoten": sortiert,
        "kanten": kanten,
        "gekuerzt": gekuerzt,
        "anzahl": {
            "quellen": sum(1 for k in sortiert if k["typ"] == "quelle"),
            "artikel": sum(1 for k in sortiert if k["typ"] == "artikel"),
            "symbole": sum(1 for k in sortiert if k["typ"] == "symbol"),
        },
    }


class Spider:
    """Sammelt, prüft und speichert Informationen. Jede Aussage behält ihre Quelle."""

    def __init__(
        self,
        cfg: Any,
        db: Facts,
        vault: Vault,
        abrufer: Callable[[str, int, str], bytes | None] | None = None,
        schlaf: Callable[[float], None] = time.sleep,
    ) -> None:
        self.cfg = cfg
        self.db = db
        self.vault = vault
        self.s = cfg.abschnitt("spider") or {}
        for schluessel, standard in (
            ("max_artikel_pro_lauf", 24), ("max_notizen_pro_lauf", 8),
            ("min_qualitaet", 0.35), ("timeout_sekunden", 10),
            ("min_abstand_sekunden", 1.5),
            ("max_seiten_pro_lauf", 6), ("max_text_zeichen", 6000),
            ("user_agent", "OrakelResearchBot/0.1"),
        ):
            self.s.setdefault(schluessel, standard)
        # Kontakt im User-Agent nur aus der Umgebung (wie beim Crawler); die
        # SEC verlangt ihn für EDGAR. Ohne Variable bleibt der Agent unverändert.
        kontakt = os.environ.get(KONTAKT_VARIABLE, "").strip()
        if kontakt and "(+" not in str(self.s["user_agent"]):
            self.s["user_agent"] = f"{self.s['user_agent']} (+{kontakt})"
        self.abrufer = abrufer or self._abrufen_std
        self.schlaf = schlaf
        self._robots: dict[str, RobotFileParser] = {}
        self._letzter_abruf: dict[str, float] = {}

    # ---------- Netzwerk ----------
    def _abrufen_std(self, url: str, timeout: int, user_agent: str) -> bytes | None:
        anfrage = urllib.request.Request(url, headers={"User-Agent": user_agent,  # noqa: S310 - URL stammt aus Register oder Datenbank, nicht aus einer Anfrage
                                                      "Accept": "application/rss+xml, application/xml, text/xml"})
        with urllib.request.urlopen(anfrage, timeout=timeout) as antwort:  # noqa: S310 - URL stammt aus Register oder Datenbank, nicht aus einer Anfrage
            return antwort.read(MAX_BYTES)

    def _robots_fuer(self, basis: str) -> RobotFileParser:
        if basis in self._robots:
            return self._robots[basis]
        parser = RobotFileParser()
        parser.set_url(f"{basis}/robots.txt")
        try:
            roh = self.abrufer(f"{basis}/robots.txt", int(self.s["timeout_sekunden"]),
                               str(self.s["user_agent"]))
            parser.parse((roh or b"").decode("utf-8", "replace").splitlines())
        except Exception:
            # Nicht erreichbar: wir behandeln es wie "keine Regel gefunden",
            # protokollieren das aber als Warnung.
            parser.parse([])
            self.db.ereignis("warnung", "Spider", f"robots.txt nicht lesbar: {basis}")
        self._robots[basis] = parser
        return parser

    def erlaubt(self, url: str) -> bool:
        teil = urlparse(url)
        if teil.scheme not in ("http", "https"):
            return False
        basis = f"{teil.scheme}://{teil.netloc}"
        return self._robots_fuer(basis).can_fetch(str(self.s["user_agent"]), url)

    def _host_abstand(self, url: str) -> None:
        host = urlparse(url).netloc
        letzter = self._letzter_abruf.get(host)
        if letzter is not None:
            wartezeit = float(self.s["min_abstand_sekunden"]) - (time.monotonic() - letzter)
            if wartezeit > 0:
                self.schlaf(wartezeit)
        self._letzter_abruf[host] = time.monotonic()

    # ---------- RSS ----------
    def _feed_lesen(self, quelle: dict[str, Any]) -> list[Artikel]:
        url = quelle["url"]
        if not self.erlaubt(url):
            self.db.ereignis("warnung", "Spider", f"robots.txt verbietet {url}")
            return []
        # Der Abstand und robots.txt sind Wartezeit bzw. Vorbedingung; gemessen
        # wird der eigentliche Abruf samt Parsen.
        self._host_abstand(url)
        beginn = time.perf_counter()
        name = str(quelle.get("name") or url)

        def messen(status: str, gelesen: int = 0) -> None:
            dauer, ende = latenz.abschluss(beginn)
            latenz.messen(
                self.db, "artikel_abruf", dauer, bezug=name,
                details={"art": "feed", "url": url, "status": status,
                         "gelesen": gelesen}, ende=ende,
            )

        try:
            roh = self.abrufer(url, int(self.s["timeout_sekunden"]), str(self.s["user_agent"]))
        except (urllib.error.URLError, TimeoutError, OSError) as exc:
            messen("fehler")
            self.db.ereignis("warnung", "Spider", f"{quelle['name']}: {exc}")
            return []
        if not roh:
            messen("leer")
            return []
        # Alle Einträge eines Feeds enden mit derselben Antwort; der Zeitpunkt
        # ist damit echt und nicht je Artikel geschätzt. Er liegt vor dem
        # Parsen, damit die Kette Abruf bis Weiterleitung das Parsen enthält.
        abgerufen_am = latenz.jetzt_utc().isoformat(timespec="microseconds")
        artikel = self._parse(roh, quelle)
        for eintrag in artikel:
            eintrag.abgerufen_am = abgerufen_am
        messen("ok" if artikel else "ohne_eintraege", len(artikel))
        return artikel

    def _parse(self, roh: bytes, quelle: dict[str, Any]) -> list[Artikel]:
        try:
            wurzel = ET.fromstring(roh)  # noqa: S314 - XML kommt vom Quellenhost des Feeds, nicht vom Nutzer
        except ET.ParseError as exc:
            self.db.ereignis("warnung", "Spider", f"{quelle['name']}: XML unlesbar ({exc})")
            return []

        raus: list[Artikel] = []
        atom = "{http://www.w3.org/2005/Atom}"
        eintraege = wurzel.findall(".//item") or wurzel.findall(f".//{atom}entry")
        for eintrag in eintraege[:40]:
            titel = (eintrag.findtext("title") or eintrag.findtext(f"{atom}title") or "").strip()
            link = (eintrag.findtext("link") or "").strip()
            if not link:
                link_el = eintrag.find(f"{atom}link")
                if link_el is not None:
                    link = link_el.attrib.get("href", "")
            beschreibung = (eintrag.findtext("description")
                            or eintrag.findtext(f"{atom}summary")
                            or eintrag.findtext(f"{atom}content") or "")
            datum = (eintrag.findtext("pubDate") or eintrag.findtext(f"{atom}updated") or None)
            if not titel or not link:
                continue

            zusammenfassung = _text_saeubern(beschreibung)
            artikel = Artikel(
                quelle=str(quelle["name"]),
                typ=str(quelle["typ"]),
                titel=_text_saeubern(titel, 200),
                url=link,
                veroeffentlicht=datum,
                zusammenfassung=zusammenfassung,
                symbole=_symbole_erkennen(titel + " " + zusammenfassung),
            )
            artikel.qualitaet = _qualitaet(float(quelle.get("gewicht", 0.5)), link,
                                           artikel.titel, zusammenfassung,
                                           str(quelle.get("typ") or ""))
            artikel.gewicht = float(quelle.get("gewicht", 0.5))
            raus.append(artikel)
        return raus

    def _seite_lesen(self, url: str) -> str | None:
        """Holt den Volltext einer Meldung — nur wenn robots.txt es erlaubt."""
        if not url.startswith(("http://", "https://")) or not self.erlaubt(url):
            return None
        self._host_abstand(url)
        try:
            roh = self.abrufer(url, int(self.s["timeout_sekunden"]), str(self.s["user_agent"]))
        except Exception as exc:
            self.db.ereignis("warnung", "Spider", f"Seite nicht lesbar: {url} ({exc})")
            return None
        if not roh:
            return None
        text = _text_aus_html(roh.decode("utf-8", "replace"))
        probe = text[:600]
        if len(text) < 80 or (probe and sum(ch.isalpha() for ch in probe) / len(probe) < 0.4):
            return None
        return text[: int(self.s["max_text_zeichen"])]

    @staticmethod
    def _auswahl(gesammelt: list[Artikel], limit: int) -> list[Artikel]:
        """Faire Auswahl pro Quelle statt «die lautesten gewinnen».

        Ohne Quote würde eine starke Quelle (Fed/SEC) alle Plätze des Laufs
        belegen und neue Quellen kämen nie zum Zug. Jede Quelle erhält daher
        zuerst ein Kontingent; freie Plätze gehen an die beste Restqualität.
        """
        pro_quelle: dict[str, list[Artikel]] = {}
        for artikel in gesammelt:
            pro_quelle.setdefault(artikel.quelle, []).append(artikel)
        for liste in pro_quelle.values():
            liste.sort(key=lambda a: a.qualitaet, reverse=True)
        quote = max(1, limit // max(1, len(pro_quelle)))
        auswahl = [a for liste in pro_quelle.values() for a in liste[:quote]]
        if len(auswahl) < limit:
            rest = [a for liste in pro_quelle.values() for a in liste[quote:]]
            rest.sort(key=lambda a: a.qualitaet, reverse=True)
            auswahl.extend(rest[: limit - len(auswahl)])
        auswahl.sort(key=lambda a: a.qualitaet, reverse=True)
        return auswahl[:limit]

    def _prioritaeten_nachziehen(self) -> int:
        """Altbestand ohne Priorität mit derselben Regel nachziehen.

        Das Gewicht der Quelle wurde damals nicht gespeichert; es wird mit 0.5
        angesetzt und im Grund als «nachgezogen» gekennzeichnet — keine stille
        Annahme.
        """
        gesetzt = 0
        for r in self.db.artikel_ohne_prioritaet(500):
            try:
                symbole = json.loads(r["symbole"] or "[]")
            except Exception:
                symbole = []
            artikel = Artikel(
                quelle=str(r["quelle"]), typ=str(r["typ"]), titel=str(r["titel"]),
                url=str(r["url"]), veroeffentlicht=r["veroeffentlicht"],
                zusammenfassung=str(r["zusammenfassung"] or ""),
                qualitaet=float(r["qualitaet"] or 0.0), symbole=symbole,
            )
            stufe, grund = _prioritaet(artikel, 0.5)
            self.db.artikel_prioritaet_setzen(int(r["id"]), stufe, "nachgezogen: " + grund)
            gesetzt += 1
        return gesetzt

    # ---------- Lauf ----------
    def lauf(self, nur_urls: Iterable[str] | None = None) -> dict[str, Any]:
        """Ein Lauf über alle Quellen; ``nur_urls`` beschränkt ihn auf diese Feeds
        (Abruf zum Veröffentlichungstermin). Ein solcher Teillauf überschreibt die
        Übersicht des vollen Laufs im Dashboard nicht."""
        self._prioritaeten_nachziehen()
        quellen = list(self.s.get("quelle") or [])
        teillauf = nur_urls is not None
        if teillauf:
            auswahl_urls = set(nur_urls or ())
            quellen = [q for q in quellen if str(q.get("url") or "") in auswahl_urls]
        limit = int(self.s["max_artikel_pro_lauf"])
        min_q = float(self.s["min_qualitaet"])
        max_notizen = int(self.s["max_notizen_pro_lauf"])

        gesammelt: list[Artikel] = []
        fehler: list[str] = []
        quellen_status: list[dict[str, Any]] = []
        for quelle in quellen:
            eintrag: dict[str, Any] = {
                "name": str(quelle.get("name") or quelle.get("url") or "unbekannt"),
                "url": str(quelle.get("url") or ""),
                "typ": str(quelle.get("typ") or ""),
                "gewicht": float(quelle.get("gewicht", 0.5)),
                "status": "ok", "gelesen": 0, "neu": 0,
                "fehler": None, "letzter_abruf": None,
            }
            try:
                gelesen = self._feed_lesen(quelle)
                # Foren-Feeds enthalten nur Teaser. Für die Qualitätsregel wird
                # bei den ersten Beiträgen der Volltext nachgeladen — robots.txt
                # und Host-Abstand gelten dabei unverändert.
                if str(quelle.get("typ") or "") == "forum" and gelesen:
                    for artikel in gelesen[:3]:
                        volltext = self._seite_lesen(artikel.url)
                        if not volltext:
                            continue
                        artikel.zusammenfassung = volltext[:600]
                        artikel.qualitaet = _qualitaet(
                            float(quelle.get("gewicht", 0.5)), artikel.url,
                            artikel.titel, volltext, "forum",
                        )
                eintrag["gelesen"] = len(gelesen)
                eintrag["letzter_abruf"] = jetzt()
                gesammelt.extend(gelesen)
            except Exception as exc:  # eine defekte Quelle stoppt nie den Lauf
                eintrag["status"] = "fehler"
                eintrag["fehler"] = str(exc)[:200]
                fehler.append(f"{quelle.get('name')}: {exc}")
            quellen_status.append(eintrag)

        # Bekannte Artikel vor der Auswahl aussortieren: Sonst belegen alte
        # Einträge die Plätze je Quelle, und neue Meldungen fallen bei häufigen
        # Läufen heraus. Dieselbe Regel wie beim Speichern (URL oder Titel-Hash).
        gesammelt = [a for a in gesammelt if not self.db.artikel_bekannt(a.url, a.titel_hash)]
        auswahl = self._auswahl(gesammelt, limit)
        neu = 0
        notizen = 0
        neu_ids: list[int] = []
        for artikel in auswahl:
            if artikel.qualitaet < min_q:
                continue
            stufe, grund = _prioritaet(artikel, artikel.gewicht)
            aid = self.db.artikel_speichern(
                artikel.quelle, artikel.typ, artikel.titel, artikel.url,
                artikel.veroeffentlicht, artikel.zusammenfassung, artikel.qualitaet,
                artikel.symbole, artikel.titel_hash, stufe, grund, jetzt(),
                abgerufen_am=artikel.abgerufen_am or None,
            )
            if not aid:
                continue
            neu += 1
            neu_ids.append(aid)
            for status in quellen_status:
                if status["name"] == artikel.quelle:
                    status["neu"] = int(status["neu"]) + 1
                    break
            if notizen < max_notizen:
                self.vault.notiz(
                    "wissen", artikel.titel,
                    f"**Quelle:** {artikel.quelle} ({artikel.typ})\n\n"
                    f"**Link:** {artikel.url}\n\n"
                    f"**Veröffentlicht:** {artikel.veroeffentlicht or 'unbekannt'}\n\n"
                    f"**Qualität (Heuristik):** {artikel.qualitaet}\n\n"
                    f"**Marktbezug:** {', '.join(artikel.symbole) or 'kein klarer Bezug'}\n\n"
                    f"{artikel.zusammenfassung or '_Keine Zusammenfassung in der Quelle._'}",
                    tags=["spider", artikel.typ, *(s.lower() for s in artikel.symbole)],
                    quelle=artikel.url,
                )
                notizen += 1

        # Volltext-Analyse: nur die neuesten Meldungen, begrenzt und höflich.
        analysiert = 0
        for aid in neu_ids:
            if analysiert >= int(self.s["max_seiten_pro_lauf"]):
                break
            zeile = self.db.artikel_by_ids([aid])
            if not zeile:
                continue
            a = zeile[0]
            volltext = self._seite_lesen(a["url"])
            if not volltext:
                continue
            try:
                symbole = set(json.loads(a["symbole"] or "[]"))
            except Exception:
                symbole = set()
            symbole |= set(_symbole_erkennen(a["titel"] + " " + volltext))
            qualitaet = float(a["qualitaet"])
            qualitaet += 0.05 if len(volltext) >= 800 else (-0.05 if len(volltext) < 200 else 0.0)
            qualitaet = round(max(0.0, min(1.0, qualitaet)), 2)
            self.db.artikel_inhalt_speichern(aid, volltext)
            self.db.artikel_aktualisieren(aid, qualitaet, sorted(symbole))
            analysiert += 1

        # Intervall und Abrufstand offen mitschreiben: Die Oberfläche darf nur
        # behaupten, was hier tatsächlich steht.
        try:
            intervall = int((self.cfg.abschnitt("betrieb") or {}).get("spider_intervall_minuten", 360))
        except (TypeError, ValueError):
            intervall = 360
        stand = jetzt()
        if not teillauf:
            self.db.zustand_setzen("spider_quellen_status", {
                "stand": stand, "intervall_minuten": intervall, "quellen": quellen_status,
            })
        self.db.ereignis(
            "info" if neu else "warnung", "Spider",
            f"{len(quellen)} Quellen, {len(gesammelt)} Artikel gelesen, {neu} neu gespeichert"
            + (f", {len(fehler)} Fehler" if fehler else ""),
        )
        ergebnis = {
            "quellen": len(quellen),
            "gelesen": len(gesammelt),
            "neu": neu,
            "notizen": notizen,
            "analysiert": analysiert,
            "neue_ids": neu_ids,
            "fehler": fehler,
            "stand": stand,
            "intervall_minuten": intervall,
            "quellen_status": quellen_status,
            "top": [{"titel": a.titel, "quelle": a.quelle, "qualitaet": a.qualitaet,
                     "symbole": a.symbole, "url": a.url} for a in gesammelt[:8]],
            "statistik": self.db.artikel_statistik(),
        }
        # Auch ein Einzellauf (CLI/Recherche-Knopf) muss im Dashboard sichtbar sein.
        self.db.zustand_setzen("spider_termin_lauf" if teillauf else "spider_letzter_lauf",
                               ergebnis)
        return ergebnis
