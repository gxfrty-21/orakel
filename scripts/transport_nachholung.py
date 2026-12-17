#!/usr/bin/env python3
"""Kontrollierte manuelle Nachholung eines verpassten Tagesblocks.

Exportiert einen abgeschlossenen historischen Server-Kalendertag aus MT5 in
einen getrennten Ordner und schreibt ein Manifest mit Grund, Bestätigung,
Datei-Hashes und den Argumenten für den bestehenden Server-CLI-Import. Der
Clientzustand, der HTTP-Endpunkt und die automatische Frischeprüfung bleiben
unberührt.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import sys
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))
import transport_client as client  # noqa: E402

SCHEMA = "transport-nachholung.v1"


class NachholFehler(Exception):
    """Bedienfehler der manuellen Nachholung."""


def _zielordner(cfg: client.ClientKonfiguration, tag: date) -> Path:
    return cfg.state.pfad / "nachholung" / f"{tag:%Y%m%d}"


def _cli_argumente(cfg: client.ClientKonfiguration,
                   dateinamen: list[str]) -> list[str]:
    argumente = ["daten", "--csv", *dateinamen]
    if cfg.export.server_zeitzone:
        argumente += ["--server-zeitzone", cfg.export.server_zeitzone]
    elif cfg.export.server_versatz_stunden is not None:
        argumente += [
            "--server-versatz-stunden",
            f"{cfg.export.server_versatz_stunden:+g}",
        ]
    return argumente


def _exportiere(cfg: client.ClientKonfiguration, tag: date,
                mt5: Any) -> list[tuple[dict[str, Any], bytes]]:
    ergebnisse: list[tuple[dict[str, Any], bytes]] = []
    gesehen: set[str] = set()
    for symbol in cfg.export.symbole:
        if not mt5.symbol_select(symbol, True):
            raise client.Mt5Fehler("mt5_symbol", f"Symbol {symbol} nicht im Market Watch.")
        for zeitrahmen in cfg.export.zeitrahmen:
            kerzen = client._hole_tageskerzen(mt5, symbol, zeitrahmen, tag)
            client._pruefe_tagesblock(kerzen, tag, zeitrahmen, cfg, symbol)
            dateiname = client._dateiname(symbol, zeitrahmen, tag)
            if dateiname in gesehen:
                raise NachholFehler(f"Doppelter Dateiname in der Nachholung: {dateiname}")
            gesehen.add(dateiname)
            inhalt = client._csv_bytes(kerzen)
            eintrag = {
                "symbol": symbol,
                "zeitrahmen": zeitrahmen,
                "datei": dateiname,
                "kerzen": len(kerzen),
                "von": kerzen[0].zeit.isoformat(),
                "bis": kerzen[-1].zeit.isoformat(),
                "mindest_kerzen": client._mindest_kerzen(cfg, symbol, zeitrahmen, tag),
                "sha256": hashlib.sha256(inhalt).hexdigest(),
            }
            ergebnisse.append((eintrag, inhalt))
    return ergebnisse


def nachholen(cfg: client.ClientKonfiguration, tag: date, grund: str, *,
              jetzt: datetime | None = None, mt5: Any = None) -> Path:
    """Exportiert einen Tagesblock getrennt und schreibt sein Manifest."""
    grund = grund.strip()
    if not grund:
        raise NachholFehler("--grund darf nicht leer sein.")
    if len(grund) > 500:
        raise NachholFehler("--grund darf höchstens 500 Zeichen lang sein.")
    zeit = (jetzt or datetime.now(timezone.utc)).astimezone(timezone.utc)
    server_heute = zeit.astimezone(client._zone(cfg)).date()
    if tag >= server_heute:
        raise NachholFehler("Datum muss vor dem heutigen Serverdatum liegen.")
    ziel = _zielordner(cfg, tag)
    if ziel.exists():
        raise NachholFehler(f"Zielordner existiert bereits: {ziel}")

    gestartet = False
    mt5_obj = mt5
    try:
        if mt5_obj is None:
            mt5_obj = client._terminal()
            client._starte_mt5(mt5_obj, cfg)
            gestartet = True
        dateien = _exportiere(cfg, tag, mt5_obj)
    finally:
        if gestartet and mt5_obj is not None:
            try:
                mt5_obj.shutdown()
            except (OSError, RuntimeError) as exc:
                print(f"WARNUNG MT5-Shutdown: {exc}", file=sys.stderr)

    dateinamen = [eintrag["datei"] for eintrag, _ in dateien]
    manifest = {
        "schema": SCHEMA,
        "datum": tag.isoformat(),
        "grund": grund,
        "bestaetigt": True,
        "erstellt": zeit.isoformat(),
        "config_hash": cfg.config_hash,
        "server_zeitzone": cfg.export.server_zeitzone,
        "server_versatz_stunden": cfg.export.server_versatz_stunden,
        "pruefung": {"block": "ok", "frische": "nicht_angewendet"},
        "dateien": [eintrag for eintrag, _ in dateien],
        "cli_import": {
            "ohne_frisch": True,
            "arbeitsordner": str(ziel),
            "argumente": _cli_argumente(cfg, dateinamen),
        },
    }

    tmp = ziel.parent / f".{tag:%Y%m%d}.tmp-{os.getpid()}"
    try:
        ziel.parent.mkdir(parents=True, exist_ok=True)
        if tmp.exists():
            shutil.rmtree(tmp)
        tmp.mkdir()
        for eintrag, inhalt in dateien:
            (tmp / eintrag["datei"]).write_bytes(inhalt)
        (tmp / "manifest.json").write_text(
            json.dumps(manifest, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
            encoding="utf-8",
        )
        tmp.rename(ziel)
    except OSError:
        if tmp.exists():
            shutil.rmtree(tmp, ignore_errors=True)
        raise
    return ziel


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", required=True, help="Pfad zur TOML-Konfiguration")
    parser.add_argument("--datum", required=True, metavar="YYYY-MM-DD",
                        help="verpasster Server-Handelstag")
    parser.add_argument("--grund", required=True,
                        help="Anlass der Nachholung für das Manifest")
    parser.add_argument("--bestaetigen", action="store_true",
                        help="bestätigt den manuellen CLI-Import ohne Frischeprüfung")
    args = parser.parse_args(argv)

    grund = args.grund.strip()
    if not args.bestaetigen:
        print("FEHLER Nachholung nur mit ausdrücklicher Bestätigung --bestaetigen.",
              file=sys.stderr)
        return 2
    if not grund:
        print("FEHLER --grund muss den Anlass der Nachholung nennen.", file=sys.stderr)
        return 2
    try:
        tag = datetime.strptime(args.datum, "%Y-%m-%d").date()
    except ValueError:
        print("FEHLER --datum muss ein gültiges Datum im Format YYYY-MM-DD sein.",
              file=sys.stderr)
        return 2
    if tag.isoformat() != args.datum:
        print("FEHLER --datum muss im Format YYYY-MM-DD mit führenden Nullen sein.",
              file=sys.stderr)
        return 2

    try:
        cfg = client.load_config(args.config)
        ziel = nachholen(cfg, tag, grund)
    except client.KonfigurationsFehler as exc:
        print(f"FEHLER {exc.text}", file=sys.stderr)
        return exc.code
    except NachholFehler as exc:
        print(f"FEHLER {exc}", file=sys.stderr)
        return 3
    except client.ClientFehler as exc:
        print(f"FEHLER {exc.text}", file=sys.stderr)
        return exc.code

    try:
        manifest = json.loads((ziel / "manifest.json").read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        print(f"FEHLER Manifest nicht lesbar: {exc}", file=sys.stderr)
        return 1
    print(f"Nachholung vorbereitet: {ziel}")
    print(f"Datum {tag.isoformat()}, Grund: {grund}")
    for eintrag in manifest["dateien"]:
        print(f"  {eintrag['datei']}: {eintrag['kerzen']} Kerzen, "
              f"SHA-256 {eintrag['sha256'][:12]}…")
    print("Import auf dem Server mit dem bestehenden CLI ohne --frisch")
    print("  (Dateien liegen im Arbeitsordner des Manifests):")
    print(f'  cd "{manifest["cli_import"]["arbeitsordner"]}" && '
          + " ".join(["python", "-m", "orakel", *manifest["cli_import"]["argumente"]]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
