"""URL-Normalisierung für die Deduplizierung (FR-3).

Zwei Schreibweisen derselben Seite ergeben dieselbe normalisierte URL:
Schema und Host klein, ohne ``www.``, ohne Standardport, ohne Fragment, ohne
Tracking-Parameter, Query-Parameter sortiert, leerer Pfad als ``/``. Zeichen
ausserhalb von ASCII (z. B. Umlaute in ``/wiki/Europäische_Zentralbank``) werden
in Pfad und Query prozentkodiert; vorhandene ``%XX`` bleiben unverändert.
Abgerufen wird weiterhin die zuerst gesehene Original-URL (kodiert).
"""
from __future__ import annotations

from urllib.parse import parse_qsl, quote, urlencode, urljoin, urlsplit, urlunsplit

SCHEMATA = ("http", "https")
STANDARD_PORTS = {"http": 80, "https": 443}

# Parameter, die nur der Reichweitenmessung dienen und den Inhalt nicht ändern.
TRACKING_PRAEFIXE = ("utm_",)
TRACKING_PARAMETER = frozenset({
    "fbclid", "gclid", "dclid", "msclkid", "mc_cid", "mc_eid", "igshid",
    "yclid", "_hsenc", "_hsmi", "mkt_tok",
})


# Zeichen, die in Pfad bzw. Query stehen bleiben dürfen (RFC 3986), dazu «%».
PFAD_ERLAUBT = "/%:@!$&'()*+,;=-._~"
QUERY_ERLAUBT = PFAD_ERLAUBT + "?"


def _kodiert(text: str, erlaubt: str) -> str:
    return quote(text, safe=erlaubt)


def _ist_tracking(name: str) -> bool:
    klein = name.lower()
    return klein in TRACKING_PARAMETER or klein.startswith(TRACKING_PRAEFIXE)


def host_von(url: str) -> str:
    """Hostname klein und ohne ``www.``; leer, wenn die URL keinen Host hat."""
    try:
        host = (urlsplit(url).hostname or "").lower().rstrip(".")
    except ValueError:
        return ""
    return host[4:] if host.startswith("www.") else host


def normalisiere(url: str, basis: str | None = None) -> str | None:
    """Normalisierte absolute URL oder ``None`` für nicht abrufbare Verweise.

    ``basis`` löst relative Verweise auf. ``mailto:``, ``javascript:``,
    reine Fragmente ohne Basis und URLs ohne Host ergeben ``None``.
    """
    roh = (url or "").strip()
    if not roh:
        return None
    if basis is not None:
        roh = urljoin(basis, roh)
    try:
        teile = urlsplit(roh)
        port = teile.port
    except ValueError:
        return None
    schema = teile.scheme.lower()
    if schema not in SCHEMATA:
        return None
    host = host_von(roh)
    if not host:
        return None
    netz = host if port in (None, STANDARD_PORTS[schema]) else f"{host}:{port}"
    pfad = _kodiert(teile.path or "/", PFAD_ERLAUBT)
    parameter = sorted(
        (name, wert) for name, wert in parse_qsl(teile.query, keep_blank_values=True)
        if not _ist_tracking(name)
    )
    return urlunsplit((schema, netz, pfad, urlencode(parameter), ""))


def abrufbar(url: str, basis: str | None = None) -> str | None:
    """Absolute Original-URL ohne Fragment zum Abrufen, oder ``None``."""
    roh = (url or "").strip()
    if not roh:
        return None
    if basis is not None:
        roh = urljoin(basis, roh)
    if normalisiere(roh) is None:
        return None
    teile = urlsplit(roh)
    return urlunsplit((teile.scheme.lower(), teile.netloc,
                       _kodiert(teile.path or "/", PFAD_ERLAUBT),
                       _kodiert(teile.query, QUERY_ERLAUBT), ""))
