"""Ein Crawler-Lauf: Warteschlange abarbeiten, höflich abrufen, Links einreihen.

Reihenfolge je Seite: Whitelist → ``robots.txt`` → Pause nach 429 →
Mindestabstand je Host → Abruf → Auswertung. Jede Anfrage steht in
``crawler_abrufe``; jede Seite endet in genau einem Zustand mit Grund.
"""
from __future__ import annotations

import hashlib
import json
import time
from dataclasses import dataclass, field, replace
from typing import Any, Callable

from ..kern.db import Facts, jetzt
from . import abruf, routing, speicher
from .einstellungen import Einstellungen, pruefen
from .extraktion import lese_html, text_hash
from .robots import Robots, basis_von
from .speicher import Speicher, Verweiseintrag, Zitateintrag
from .url import abrufbar, host_von, normalisiere

MAX_UMLEITUNGEN = 5
HTML_TYPEN = ("text/html", "application/xhtml+xml")


@dataclass(slots=True)
class Ergebnis:
    lauf_id: int
    status: str
    zaehler: dict[str, int] = field(default_factory=dict)


class Crawler:
    def __init__(self, einstellungen: Einstellungen, db: Facts,
                 abrufer: abruf.Abrufer | None = None, *,
                 uhr: Callable[[], float] = time.time,
                 monotonic: Callable[[], float] = time.perf_counter,
                 schlafen: Callable[[float], None] = time.sleep,
                 ereignis: Callable[[dict[str, Any]], None] | None = None) -> None:
        self.e = pruefen(einstellungen)
        self.speicher = Speicher(db)
        self.abrufer = abrufer or abruf.HttpAbrufer(
            self.e.user_agent, self.e.timeout_sekunden, self.e.max_bytes)
        self._uhr = uhr
        self._mono = monotonic
        self._schlafen = schlafen
        self._ereignis = ereignis or (lambda _daten: None)
        self._letzter: dict[str, float] = {}
        self._pause_bis: dict[str, float] = {}
        self._lauf_id = 0
        self._robots = Robots(self._robots_holen, self.e.user_agent, self.e.host_erlaubt)
        self._regeln_gespeichert: set[str] = set()

    # ---------- Einstieg ----------
    def starten(self) -> Ergebnis:
        # Die Aufbewahrungsgrenze ist Betriebsregel, nicht Teil des Laufzustands.
        self.speicher.laeufe_begrenzen(max(1, self.e.max_laeufe - 1))
        konfiguration = {k: v for k, v in self.e.als_dict().items() if k != "max_laeufe"}
        lauf_id = self.speicher.lauf_anlegen(konfiguration)
        self._start_urls_einreihen(lauf_id, self.e.start_urls)
        try:
            return self._laufen(lauf_id)
        finally:
            self.speicher.laeufe_begrenzen(self.e.max_laeufe)

    def fortsetzen(self, lauf_id: int, *, start_urls: tuple[str, ...] = ()) -> Ergebnis:
        """Setzt einen offenen Lauf fort; neue ``start_urls`` kommen in seine Warteschlange."""
        lauf = self.speicher.lauf(lauf_id)
        if lauf is None:
            raise ValueError(f"Crawler-Lauf {lauf_id} gibt es nicht")
        if lauf["status"] == "fertig":
            raise ValueError(f"Crawler-Lauf {lauf_id} ist bereits fertig")
        if start_urls:
            self._start_urls_einreihen(lauf_id, start_urls)
        try:
            self.speicher.leases_freigeben(lauf_id, self._uhr())
            return self._laufen(lauf_id)
        finally:
            self.speicher.laeufe_begrenzen(self.e.max_laeufe)

    def _start_urls_einreihen(self, lauf_id: int, urls: tuple[str, ...]) -> None:
        for url in urls:
            ziel = abrufbar(url)
            norm = normalisiere(url)
            if ziel and norm:
                self.speicher.einreihen(lauf_id, ziel, norm, host_von(ziel), 0, prioritaet=1.0)

    @staticmethod
    def einstellungen_des_laufs(db: Facts, lauf_id: int) -> Einstellungen:
        """Die beim Start gespeicherten Einstellungen; Fortsetzen nutzt dieselben."""
        lauf = Speicher(db).lauf(lauf_id)
        if lauf is None:
            raise ValueError(f"Crawler-Lauf {lauf_id} gibt es nicht")
        daten = json.loads(lauf["konfiguration"])
        daten["start_urls"] = tuple(daten["start_urls"])
        daten["host_whitelist"] = tuple(daten["host_whitelist"])
        daten["regeln"] = routing.regeln_aus_dict(daten.get("regeln"))
        return pruefen(Einstellungen(**daten))

    # ---------- Schleife ----------
    def _laufen(self, lauf_id: int) -> Ergebnis:
        self._lauf_id = lauf_id
        self.speicher.lauf_setzen(lauf_id, "laeuft", beendet=False)
        ende = self._mono() + self.e.zeitlimit_minuten * 60
        lease = self.e.timeout_sekunden * 2 + 60
        try:
            while True:
                if self.speicher.abgerufen(lauf_id) >= self.e.max_seiten:
                    status = "budget_erreicht"
                    break
                if self._mono() >= ende:
                    status = "zeitlimit"
                    break
                seite = self.speicher.naechste(lauf_id, self._uhr(), lease)
                if seite is None:
                    faellig = self.speicher.frueheste_faelligkeit(lauf_id)
                    if faellig is None:
                        status = "fertig"
                        break
                    warten = max(0.0, faellig - self._uhr())
                    if self._mono() + warten >= ende:
                        status = "zeitlimit"
                        break
                    self._schlafen(warten)
                    continue
                self._seite(seite)
        except KeyboardInterrupt:
            self.speicher.leases_freigeben(lauf_id, float("inf"))
            self.speicher.lauf_setzen(lauf_id, "unterbrochen", beendet=False)
            raise
        if status != "fertig":
            # Offene Leases freigeben, damit ein Fortsetzen dort weitermacht.
            self.speicher.leases_freigeben(lauf_id, float("inf"))
        self.speicher.lauf_setzen(lauf_id, status, beendet=True)
        ergebnis = Ergebnis(lauf_id, status, self.speicher.zaehler(lauf_id))
        self._ereignis({"art": "zaehler", "lauf_id": lauf_id, "status": status,
                        "zaehler": ergebnis.zaehler})
        return ergebnis

    # ---------- Abruf mit Abstand ----------
    def _warten_auf_host(self, host: str, abstand: float) -> None:
        letzter = self._letzter.get(host)
        if letzter is not None:
            rest = abstand - (self._mono() - letzter)
            if rest > 0:
                self._schlafen(rest)
        self._letzter[host] = self._mono()

    def _holen(self, url: str, seite_id: int | None, art: str, abstand: float,
               *, annehmen: str, nur_text: bool) -> abruf.Antwort:
        host = host_von(url)
        self._warten_auf_host(host, abstand)
        zeit = self._uhr()
        antwort = self.abrufer.abrufen(url, annehmen=annehmen, nur_text=nur_text)
        self.speicher.abruf_protokollieren(
            self._lauf_id, seite_id, art, url, host, zeit, antwort.http_status,
            antwort.fehlerklasse, antwort.dauer_ms)
        return antwort

    def _robots_holen(self, url: str) -> abruf.Antwort:
        return self._holen(url, None, "robots", self.e.min_abstand_sekunden,
                           annehmen="text/plain", nur_text=False)

    def _regel(self, url: str):  # type: ignore[no-untyped-def]
        regel = self._robots.regel(url)
        if regel.basis not in self._regeln_gespeichert:
            self._regeln_gespeichert.add(regel.basis)
            self.speicher.host_regel_speichern(
                regel.basis, regel.http_status, regel.crawl_delay,
                regel.text if regel.text is not None else regel.grund)
        return regel

    # ---------- Eine Seite ----------
    def _seite(self, seite: Any) -> None:
        sid = int(seite["id"])
        url = str(seite["url"])
        host = str(seite["host"])
        setzen = self.speicher.seite_setzen

        if not self.e.host_erlaubt(host):
            setzen(sid, status=speicher.UEBERSPRUNGEN, grund="host_nicht_erlaubt", lease_bis=None)
            return
        regel = self._regel(url)
        if not regel.erlaubt(url, self.e.user_agent):
            grund = ("robots: Pfad durch robots.txt gesperrt" if regel.zustand == "geladen"
                     else f"robots: {regel.grund}")
            setzen(sid, status=speicher.UEBERSPRUNGEN, grund=grund, lease_bis=None)
            self._melden(sid, url)
            return
        pause = self._pause_bis.get(basis_von(url), 0.0) - self._mono()
        if pause > 0:
            setzen(sid, status=speicher.WARTEND, lease_bis=None,
                   naechster_versuch=self._uhr() + pause)
            return

        abstand = max(self.e.min_abstand_sekunden, regel.crawl_delay or 0.0)
        antwort = self._holen(url, sid, "seite", abstand, annehmen="text/html", nur_text=True)
        versuche = int(seite["versuche"]) + 1
        basis = dict(versuche=versuche, http_status=antwort.http_status,
                     inhaltstyp=antwort.inhaltstyp or None, lease_bis=None)
        klasse = antwort.fehlerklasse

        if klasse is None:
            self._inhalt(seite, antwort, basis)
        elif klasse == abruf.WEITERLEITUNG:
            self._weiterleitung(seite, antwort, basis)
        elif klasse == abruf.HTTP_429 or klasse in abruf.WIEDERHOLBAR:
            self._wiederholen(seite, antwort, basis, versuche)
        elif klasse in (abruf.BINAER, abruf.ZU_GROSS):
            setzen(sid, status=speicher.UEBERSPRUNGEN, grund=klasse, geholt_am=jetzt(), **basis)
        else:
            grund = f"{klasse} (HTTP {antwort.http_status})" if antwort.http_status else klasse
            setzen(sid, status=speicher.FEHLER, grund=grund, geholt_am=jetzt(), **basis)
        self._melden(sid, url)

    def _inhalt(self, seite: Any, antwort: abruf.Antwort, basis: dict[str, Any]) -> None:
        url = str(seite["url"])
        text = antwort.inhalt.decode(antwort.charset or "utf-8", errors="replace")
        felder = dict(basis, status=speicher.OK, grund=None, geholt_am=jetzt(),
                      bytes=len(antwort.inhalt))
        if antwort.inhaltstyp not in HTML_TYPEN:
            haupttext = "\n".join(" ".join(z.split()) for z in text.splitlines() if z.strip())
            felder.update(zeichenzahl=len(haupttext), inhalt_hash=text_hash(haupttext))
            self._text_speichern(seite, felder, haupttext, [], [], titel="", sprache=None)
            return
        inhalt = lese_html(text)
        felder.update(titel=inhalt.titel or None, sprache=inhalt.sprache,
                      zeichenzahl=len(inhalt.haupttext), inhalt_hash=inhalt.inhalt_hash)
        basis_url = abrufbar(inhalt.basis, basis=url) if inhalt.basis else url
        zitate = [Zitateintrag(z.art, z.text, z.position, z.absatz,
                               abrufbar(z.quelle, basis=basis_url) if z.quelle else None)
                  for z in inhalt.zitate]
        folgen = int(seite["tiefe"]) < self.e.max_tiefe and not inhalt.nofollow
        eintraege: list[Verweiseintrag] = []
        for verweis in inhalt.verweise:
            norm = normalisiere(verweis.href, basis=basis_url)
            ziel = abrufbar(verweis.href, basis=basis_url)
            if norm is None or ziel is None:
                continue
            eintraege.append(Verweiseintrag(
                norm=norm, ziel=ziel, host=host_von(ziel), art=verweis.art,
                ankertext=verweis.ankertext, position=verweis.position, rel=verweis.rel,
                rahmen=verweis.rahmen,
                einreihen=(folgen and verweis.art in ("link", "zitat") and not verweis.nofollow
                           and self.e.host_erlaubt(host_von(ziel)))))
        self._text_speichern(seite, felder, inhalt.haupttext, zitate, eintraege,
                             titel=inhalt.titel, sprache=inhalt.sprache)

    def _text_speichern(self, seite: Any, felder: dict[str, Any], haupttext: str,
                        zitate: list[Zitateintrag], eintraege: list[Verweiseintrag], *,
                        titel: str, sprache: str | None) -> None:
        """Seite, Text, Zitate, Entscheidungen, Kanten und neue Ziele in einer
        Transaktion.

        Hat eine frühere Seite desselben Laufs denselben Haupttext, wird die
        Seite als Duplikat vermerkt; ihre Verweise werden nicht erneut
        eingereiht und nicht neu entschieden, weil die Vorlage das schon getan
        hat. Sonst routet die Entscheidungs-Engine jedes neue Linkziel
        (``link_folgen``) und den Inhalt der Seite (``daten_uebernehmen``).
        """
        sid = int(seite["id"])
        lauf_id = int(seite["lauf_id"])
        tiefe_ziel = int(seite["tiefe"]) + 1
        entscheidung: routing.Entscheidung | None = None
        vorlage = (self.speicher.duplikat_von(lauf_id, sid, str(felder["inhalt_hash"]))
                   if haupttext else None)
        if vorlage is not None:
            felder.update(duplikat_von=vorlage, grund=f"duplikat von Seite {vorlage}")
            eintraege = [replace(v, einreihen=False) for v in eintraege]
        else:
            eintraege = self._links_routen(lauf_id, tiefe_ziel, eintraege)
            if haupttext:
                entscheidung = routing.daten_uebernehmen(
                    str(seite["url_normal"]), titel=titel, haupttext=haupttext,
                    sprache=sprache, zitate=sum(z.art == "woertlich" for z in zitate),
                    belege=sum(z.art == "beleg" for z in zitate), regeln=self.e.regeln)
        gekuerzt = len(haupttext) > self.e.max_text_zeichen
        self.speicher.seite_mit_verweisen(
            lauf_id, sid, tiefe_ziel, felder, eintraege,
            haupttext=haupttext[: self.e.max_text_zeichen], gekuerzt=gekuerzt, zitate=zitate,
            entscheidung=entscheidung)

    def _links_routen(self, lauf_id: int, tiefe_ziel: int,
                      eintraege: list[Verweiseintrag]) -> list[Verweiseintrag]:
        """``link_folgen`` je neuem Ziel: einreihen nur bei «folgen», mit Priorität.

        Je Ziel gilt im Lauf genau eine Entscheidung. Kommt ein Ziel auf einer
        Seite mehrfach vor, zählt das stärkste Vorkommen (Freigabeverdacht vor
        höchster Konfidenz); ein schon früher entschiedenes Ziel wird nicht neu
        bewertet. Ziele, die robots.txt sperrt, bewertet das Routing nicht: Sie
        werden wie bisher eingereiht und dort mit Grund «robots» übersprungen.
        """
        kandidaten = [v for v in eintraege
                      if v.einreihen and self._regel(v.ziel).erlaubt(v.ziel, self.e.user_agent)]
        gesperrt = {v.norm for v in eintraege if v.einreihen} - {v.norm for v in kandidaten}
        bekannt = self.speicher.link_ergebnisse(lauf_id, {v.norm for v in kandidaten})
        beste: dict[str, routing.Entscheidung] = {}
        for v in kandidaten:
            if v.norm in bekannt:
                continue
            e = routing.link_folgen(v.norm, ankertext=v.ankertext, art=v.art,
                                    im_rahmen=v.rahmen, tiefe_ziel=tiefe_ziel,
                                    max_tiefe=self.e.max_tiefe, regeln=self.e.regeln)
            alt = beste.get(v.norm)
            if alt is None or ((e.route == routing.MENSCH, e.konfidenz)
                               > (alt.route == routing.MENSCH, alt.konfidenz)):
                beste[v.norm] = e
        ergebnis: list[Verweiseintrag] = []
        vergeben: set[str] = set()
        for v in eintraege:
            if not v.einreihen or v.norm in gesperrt:
                ergebnis.append(v)
            elif v.norm in bekannt:
                art, p = bekannt[v.norm]
                ergebnis.append(replace(v, einreihen=art == routing.FOLGEN, prioritaet=p))
            else:
                e = beste[v.norm]
                ergebnis.append(replace(v, einreihen=e.ergebnis == routing.FOLGEN,
                                        prioritaet=e.konfidenz,
                                        entscheidung=None if v.norm in vergeben else e))
                vergeben.add(v.norm)
        return ergebnis

    def _weiterleitung(self, seite: Any, antwort: abruf.Antwort, basis: dict[str, Any]) -> None:
        sid = int(seite["id"])
        url = str(seite["url"])
        ziel = abrufbar(antwort.ziel or "", basis=url)
        norm = normalisiere(antwort.ziel or "", basis=url)
        felder = dict(basis, geholt_am=jetzt())
        if ziel is None or norm is None:
            self.speicher.seite_setzen(sid, status=speicher.FEHLER,
                                       grund="weiterleitung ohne gültiges Ziel", **felder)
            return
        umleitungen = int(seite["umleitungen"]) + 1
        nach_id: int | None = None
        if umleitungen > MAX_UMLEITUNGEN:
            grund = f"zu viele Weiterleitungen -> {ziel}"
        elif not self.e.host_erlaubt(host_von(ziel)):
            grund = f"Ziel nicht auf der Whitelist -> {ziel}"
        else:
            grund = f"-> {ziel}"
            nach_id, _neu = self.speicher.einreihen(
                int(seite["lauf_id"]), ziel, norm, host_von(ziel), int(seite["tiefe"]),
                umleitungen)
        self.speicher.seite_setzen(sid, status=speicher.WEITERLEITUNG, grund=grund, **felder)
        self.speicher.kante(int(seite["lauf_id"]), sid, norm, nach_id, "weiterleitung")

    def _wiederholen(self, seite: Any, antwort: abruf.Antwort, basis: dict[str, Any],
                     versuche: int) -> None:
        sid = int(seite["id"])
        klasse = str(antwort.fehlerklasse)
        if klasse == abruf.HTTP_429:
            warten = (antwort.retry_after if antwort.retry_after is not None
                      else self.e.backoff_sekunden * 2 ** (versuche - 1))
            if warten > self.e.max_pause_sekunden:
                self.speicher.seite_setzen(
                    sid, status=speicher.FEHLER, geholt_am=jetzt(),
                    grund=f"http_429: Retry-After {warten:.0f} s über max_pause_sekunden",
                    **basis)
                return
            self._pause_bis[basis_von(str(seite["url"]))] = self._mono() + warten
        else:
            warten = self.e.backoff_sekunden * 2 ** (versuche - 1)
        if versuche >= self.e.max_versuche:
            self.speicher.seite_setzen(sid, status=speicher.FEHLER, geholt_am=jetzt(),
                                       grund=f"{klasse} nach {versuche} Versuchen", **basis)
            return
        self.speicher.seite_setzen(sid, status=speicher.WARTEND, grund=klasse,
                                   naechster_versuch=self._uhr() + warten, **basis)

    def _melden(self, seite_id: int, url: str) -> None:
        zeile = self.speicher.seite(seite_id)
        self._ereignis({"art": "seite", "lauf_id": self._lauf_id, "seite_id": seite_id,
                        "url": url, "status": zeile["status"] if zeile else None,
                        "grund": zeile["grund"] if zeile else None})
