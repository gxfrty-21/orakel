#!/usr/bin/env python3
"""Kurzer Soak-Monitor für den Railway-Dauerbetrieb.

Der Monitor fragt den öffentlichen Health-Endpunkt jede Minute ab und holt
alle zehn Minuten den vollständigen Betriebszustand über Railway-SSH. Die
Tiefen-Probe prüft zusätzlich Audit-Kette, Company-Queue und Backup-Restore.
Die Messreihen und eine fortlaufend aktualisierte Zusammenfassung landen unter
``artifacts/`` und werden nicht versioniert. Ein Ausgabeverzeichnis mit
vorhandenen Messdateien wird abgelehnt; ein neuer Lauf braucht ein neues
Verzeichnis.

Vor dem ersten Health-Sample prüft eine Vorstart-Probe den Railway-/SSH-Zugang
mit einem echten Tiefen-Sample. Schlägt sie fehl, beginnt kein Lauf.
"""

from __future__ import annotations

import argparse
import json
import shutil
import signal
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.request
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

HEALTH_URL = "https://orakel-production-fb18.up.railway.app/api/health"
PROBE_PFAD = Path(__file__).with_name("soak_probe.py")
RAILWAY_CLI_VERSION = "5.77.0"
DEEP_RETRY_SEKUNDEN = 15.0
RAILWAY_ZIEL = [
    "ssh",
    "--service",
    "orakel",
    "--environment",
    "production",
    "--",
]
RAILWAY_PROBE = [
    "sh",
    "-lc",
    "cd /app && ORAKEL_DB_PFAD=/data/orakel.db "
    "ORAKEL_CONFIG=/app/config.toml "
    "ORAKEL_BACKUP_ORDNER=/data/backups python -",
]
STOP = threading.Event()


def railway_befehl(*befehl: str) -> list[str]:
    """Baut den Railway-SSH-Aufruf; ``befehl`` folgt nach dem ``--``.

    Unter nativem Windows heisst der Starter ``npx.cmd``; ein festes ``npx``
    scheitert dort mit ``FileNotFoundError``. Die CLI-Version ist gepinnt, damit
    Monitor und Vorstart dieselbe CLI benutzen.
    """
    npx = shutil.which("npx") or shutil.which("npx.cmd")
    if not npx:
        raise RuntimeError("npx nicht gefunden; Node.js installieren oder PATH prüfen")
    return [npx, "--yes", f"@railway/cli@{RAILWAY_CLI_VERSION}", *RAILWAY_ZIEL, *befehl]


def jetzt() -> datetime:
    return datetime.now(timezone.utc)


def iso(wert: datetime | None = None) -> str:
    return (wert or jetzt()).isoformat(timespec="seconds")


def zahl(wert: Any) -> float | None:
    return float(wert) if isinstance(wert, (int, float)) else None


def health_holen(timeout: float) -> dict[str, Any]:
    req = urllib.request.Request(HEALTH_URL, headers={"User-Agent": "orakel-soak-monitor/1"})
    start = time.monotonic()
    try:
        with urllib.request.urlopen(req, timeout=timeout) as antwort:  # noqa: S310 - URL stammt aus Register oder Datenbank, nicht aus einer Anfrage
            rohtext = antwort.read().decode("utf-8")
            daten = json.loads(rohtext)
            return {
                "ts": iso(),
                "ts_epoch": time.time(),
                "ok": True,
                "http": int(getattr(antwort, "status", 200)),
                "dauer_ms": round((time.monotonic() - start) * 1000),
                "daten": daten,
            }
    except Exception as exc:
        return {
            "ts": iso(),
            "ts_epoch": time.time(),
            "ok": False,
            "fehler": f"{type(exc).__name__}: {exc}",
            "dauer_ms": round((time.monotonic() - start) * 1000),
        }


def deep_holen(timeout: float) -> dict[str, Any]:
    start = time.monotonic()
    try:
        probe = PROBE_PFAD.read_text(encoding="utf-8")
        proc = subprocess.run(  # noqa: S603 - Programmaufruf mit fester Argumentliste, ohne Shell
            railway_befehl(*RAILWAY_PROBE),
            input=probe,
            capture_output=True,
            encoding="utf-8",
            timeout=timeout,
            check=False,
        )
        if proc.returncode != 0:
            stderr = (proc.stderr or "").strip().splitlines()
            letzte = " | ".join(stderr[-3:]) if stderr else "kein stderr"
            raise RuntimeError(f"Railway-SSH rc={proc.returncode}: {letzte}")
        text = proc.stdout or ""
        start_json = text.find("{")
        if start_json < 0:
            raise RuntimeError("kein JSON in der SSH-Antwort")
        daten = json.loads(text[start_json:])
        return {
            "ts": iso(),
            "ok": True,
            "dauer_ms": round((time.monotonic() - start) * 1000),
            "daten": daten,
        }
    except Exception as exc:
        return {
            "ts": iso(),
            "ok": False,
            "fehler": f"{type(exc).__name__}: {exc}",
            "dauer_ms": round((time.monotonic() - start) * 1000),
        }


def deep_holen_mit_wiederholung(timeout: float) -> dict[str, Any]:
    """Holt ein Tiefen-Sample; ein Fehlversuch wird einmal wiederholt."""
    ergebnis = deep_holen(timeout)
    versuche = 1
    erster_fehler: str | None = None
    if not ergebnis.get("ok"):
        erster_fehler = str(ergebnis.get("fehler") or "unbekannt")
        if not STOP.is_set():
            STOP.wait(DEEP_RETRY_SEKUNDEN)
            if not STOP.is_set():
                ergebnis = deep_holen(timeout)
                versuche = 2
    ergebnis["versuche"] = versuche
    if erster_fehler is not None:
        ergebnis["erster_fehler"] = erster_fehler
    return ergebnis


def vorstart_probe(timeout: float) -> dict[str, Any]:
    """Prüft Railway-/SSH-Zugang und den Abruf eines Tiefen-Samples.

    Die inhaltliche Abnahme bleibt soak_abnahme.py; hier wird nur geprüft, ob
    die Probe über Railway-SSH ein verwertbares JSON-Objekt liefert. Der
    Sample wird nicht in die Messreihe übernommen.
    """
    ergebnis = deep_holen_mit_wiederholung(timeout)
    if not ergebnis.get("ok"):
        return ergebnis
    if not isinstance(ergebnis.get("daten"), dict):
        return {
            **ergebnis,
            "ok": False,
            "fehler": "Tiefen-Sample ist kein JSON-Objekt",
        }
    return ergebnis


def anhaengen(pfad: Path, zeile: dict[str, Any]) -> None:
    with pfad.open("a", encoding="utf-8") as datei:
        datei.write(json.dumps(zeile, ensure_ascii=False) + "\n")
        datei.flush()


def _health_daten(zeilen: list[dict[str, Any]]) -> list[dict[str, Any]]:
    return [z["daten"] for z in zeilen if z.get("ok") and isinstance(z.get("daten"), dict)]


def _deep_daten(zeilen: list[dict[str, Any]]) -> list[dict[str, Any]]:
    return [z["daten"] for z in zeilen if z.get("ok") and isinstance(z.get("daten"), dict)]


def _betrieb(daten: dict[str, Any]) -> dict[str, Any]:
    return daten.get("betrieb") if isinstance(daten.get("betrieb"), dict) else {}


def _markdown_zusammenfassung(
    start: datetime,
    ende: datetime,
    health: list[dict[str, Any]],
    deep: list[dict[str, Any]],
    out: Path,
) -> str:
    hd = _health_daten(health)
    dd = _deep_daten(deep)
    fehler_health = [z for z in health if not z.get("ok")]
    fehler_deep = [z for z in deep if not z.get("ok")]
    status = Counter(str(_betrieb(d).get("status") or "unbekannt") for d in hd)
    commits = sorted({str(d.get("commit")) for d in hd if d.get("commit")})
    takte = sorted({str(_betrieb(d).get("letzter_takt")) for d in hd
                    if _betrieb(d).get("letzter_takt")})
    paper = sorted({str(d.get("paper_tick")) for d in hd if d.get("paper_tick")})
    warnungen = [_betrieb(d).get("warnungen") for d in hd]
    hinweise = [_betrieb(d).get("hinweise") for d in hd]
    db_werte = [zahl(_betrieb(d).get("db_mb")) for d in hd]
    db_werte = [x for x in db_werte if x is not None]
    rss_werte = [zahl(_betrieb(d).get("rss_mb")) for d in hd]
    rss_werte = [x for x in rss_werte if x is not None]
    luecken = []
    for a, b in zip(hd, hd[1:]):
        luecken.append(float(b.get("ts_epoch", 0)) - float(a.get("ts_epoch", 0)))

    job_stats: dict[str, dict[str, Any]] = defaultdict(lambda: {
        "max_fehler": 0, "max_backoff": 0, "letzter_erfolg": None,
        "letzter_fehler": "", "fehlertexte": set(),
    })
    laeufe: dict[tuple[str, Any], dict[str, Any]] = {}
    deep_warnungen: set[tuple[str, str, str]] = set()
    for d in dd:
        for job in d.get("jobs") or []:
            if not isinstance(job, dict):
                continue
            name = str(job.get("name") or "?")
            s = job_stats[name]
            s["max_fehler"] = max(s["max_fehler"], int(job.get("fehlschluesse") or 0))
            s["max_backoff"] = max(s["max_backoff"], int(job.get("backoff_sekunden") or 0))
            if job.get("letzter_erfolg"):
                s["letzter_erfolg"] = job["letzter_erfolg"]
            fehler = job.get("letzter_fehler") or {}
            if isinstance(fehler, dict) and fehler.get("text"):
                s["letzter_fehler"] = str(fehler["text"])
                s["fehlertexte"].add(str(fehler["text"]))
            elif fehler:
                s["letzter_fehler"] = str(fehler)
                s["fehlertexte"].add(str(fehler))
        for lauf in d.get("letzte_laeufe") or []:
            if isinstance(lauf, dict):
                laeufe[(str(lauf.get("job")), lauf.get("id"))] = lauf
        for w in d.get("warnungen") or []:
            if isinstance(w, dict):
                deep_warnungen.add((str(w.get("stufe")), str(w.get("job")),
                                    str(w.get("text"))))

    lauf_counts: dict[str, Counter[str]] = defaultdict(Counter)
    for lauf in laeufe.values():
        lauf_counts[str(lauf.get("job"))][str(lauf.get("status"))] += 1
    spider_runs = sorted(
        (lauf for lauf in laeufe.values() if lauf.get("job") == "spider"),
        key=lambda x: str(x.get("zeit") or ""),
    )
    company_samples = [d["company"] for d in dd
                       if isinstance(d.get("company"), dict)]
    queue_werte = [x for c in company_samples
                   if (x := zahl(c.get("queue_alter_max_s"))) is not None]
    queue_offen_max = max((int(c.get("queue_offen") or 0) for c in company_samples),
                          default=0)
    dead_letter_max = max((int(c.get("dead_letter") or 0) for c in company_samples),
                          default=0)
    queue_blocked_max = max((int(c.get("blocked") or 0) for c in company_samples),
                            default=0)
    queue_fehler = sorted({str(c.get("fehler")) for c in company_samples
                           if c.get("fehler")})

    def minmax(werte: list[float]) -> str:
        if not werte:
            return "keine Messwerte"
        return f"min {min(werte):.2f}, max {max(werte):.2f}, zuletzt {werte[-1]:.2f}"

    zeilen = [
        "# Orakel Dauerbetrieb – Soak",
        "",
        f"- Start: `{iso(start)}`",
        f"- Ende: `{iso(ende)}`",
        f"- Laufzeit: `{(ende - start).total_seconds():.0f} s`",
        f"- Health-Samples: `{len(health)}` (Fehler: `{len(fehler_health)}`)",
        f"- Tiefen-Samples: `{len(deep)}` (Fehler: `{len(fehler_deep)}`)",
        f"- Commit(s): `{', '.join(commits) or 'keine'}`",
        "",
        "## Takt und Health",
        "",
        f"- Status: `{', '.join(f'{k}={v}' for k, v in sorted(status.items())) or 'keine'} `",
        f"- Verschiedene Taktzeitpunkte: `{len(takte)}`",
        f"- Verschiedene Paper-Tick-Zeitpunkte: `{len(paper)}`",
        f"- Maximale Health-Lücke: `{max(luecken):.1f} s`" if luecken else "- Maximale Health-Lücke: `keine`",
        f"- Warnungen (max.): `{max([int(x) for x in warnungen if isinstance(x, int)] or [0])}`",
        f"- Hinweise (max.): `{max([int(x) for x in hinweise if isinstance(x, int)] or [0])}`",
        "",
        "## Ressourcen",
        "",
        f"- DB: `{minmax(db_werte)} MB`",
        f"- Prozess-RSS: `{minmax(rss_werte)} MB`",
        "",
        "## Company-Queue",
        "",
        f"- Tiefen-Samples mit Queue-Daten: `{len(company_samples)}`",
        f"- Offene Tasks (max.): `{queue_offen_max}`",
        f"- Dead-Letter (max.): `{dead_letter_max}`",
        f"- Blockiert (max.): `{queue_blocked_max}`",
        (f"- Max. Alter offener Tasks: `{max(queue_werte):.1f} s`"
         if queue_werte else "- Max. Alter offener Tasks: `keine offenen Tasks`"),
        f"- Probe-Fehler: `{', '.join(queue_fehler) or 'keine'}`",
        "",
        "## Jobs, Backoff und Spider",
        "",
        "| Job | Läufe ok | Fehler | übersprungen | max. Fehlversuche | max. Backoff | letzter Erfolg |",
        "|---|---:|---:|---:|---:|---:|---|",
    ]
    for name in sorted(job_stats):
        s = job_stats[name]
        counts = lauf_counts.get(name, Counter())
        zeilen.append(
            f"| `{name}` | {counts.get('ok', 0)} | {counts.get('fehler', 0)} | "
            f"{counts.get('uebersprungen', 0)} | {s['max_fehler']} | "
            f"{s['max_backoff']} s | `{s['letzter_erfolg'] or '–'}` |"
        )
    zeilen += ["", "### Spider-Läufe", ""]
    if spider_runs:
        for lauf in spider_runs:
            zeilen.append(
                f"- `{lauf.get('zeit')}`: **{lauf.get('status')}** "
                f"({lauf.get('dauer_ms')} ms)"
                + (f" – {lauf.get('fehler')}" if lauf.get("fehler") else "")
            )
    else:
        zeilen.append("- Keine Spider-Läufe in den Tiefen-Samples.")
    zeilen += ["", "## Tiefe Warnungen", ""]
    if deep_warnungen:
        for stufe, job, text in sorted(deep_warnungen):
            zeilen.append(f"- `{stufe}` / `{job}`: {text}")
    else:
        zeilen.append("- Keine Warnungen in den Tiefen-Samples.")
    zeilen += ["", "## Auffälligkeiten", ""]
    auffaellig = []
    if fehler_health:
        auffaellig.append(f"{len(fehler_health)} Health-Abrufe fehlgeschlagen")
    if fehler_deep:
        auffaellig.append(f"{len(fehler_deep)} Tiefenabrufe fehlgeschlagen")
    if luecken and max(luecken) > 180:
        auffaellig.append(f"Health-Lücke {max(luecken):.0f} s > 180 s")
    if any(k != "laeuft" for k in status):
        auffaellig.append("Taktstatus war nicht durchgehend `laeuft`")
    if any(int(x) for x in warnungen if isinstance(x, int)):
        auffaellig.append("Health meldete Warnungen")
    if any(s["max_backoff"] for s in job_stats.values()):
        auffaellig.append("Mindestens ein Job hatte Backoff")
    if dead_letter_max:
        auffaellig.append(f"{dead_letter_max} Dead-Letter-Task(s)")
    if queue_blocked_max:
        auffaellig.append(f"{queue_blocked_max} blockierte Task(s)")
    if queue_werte and max(queue_werte) > 3600:
        auffaellig.append(f"Queue-Alter {max(queue_werte):.0f} s > 3600 s")
    if queue_fehler:
        auffaellig.append("Company-Queue-Probe meldete Fehler")
    if not auffaellig:
        auffaellig.append("Keine Auffälligkeiten.")
    zeilen += [f"- {x}" for x in auffaellig]
    zeilen += ["", f"_Messreihen: `{out / 'health.jsonl'}` und `{out / 'betrieb.jsonl'}`._", ""]
    return "\n".join(zeilen)


def zusammenfassung_schreiben(
    start: datetime, health: list[dict[str, Any]], deep: list[dict[str, Any]],
    out: Path, ende: datetime | None = None,
) -> None:
    text = _markdown_zusammenfassung(start, ende or jetzt(), health, deep, out)
    ziel = out / "summary.md"
    tmp = out / ".summary.md.tmp"
    tmp.write_text(text, encoding="utf-8")
    tmp.replace(ziel)


def _pruefe_ausgabe(out: Path, parser: argparse.ArgumentParser) -> None:
    """Verhindert, dass ein neuer Lauf an einen beendeten Lauf anhängt."""
    vorhanden = [
        name for name in ("monitor-status.json", "health.jsonl")
        if (out / name).exists()
    ]
    if vorhanden:
        parser.error(
            f"Ausgabeverzeichnis {out} enthält bereits {', '.join(vorhanden)}. "
            "Ein abgeschlossener oder abgebrochener Lauf wird nicht fortgesetzt; "
            "für einen neuen Lauf ein neues Verzeichnis wählen."
        )


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--duration-hours", type=float, default=24.0)
    parser.add_argument("--interval-seconds", type=float, default=60.0)
    parser.add_argument("--deep-interval-seconds", type=float, default=600.0)
    parser.add_argument("--health-timeout", type=float, default=20.0)
    parser.add_argument("--ssh-timeout", type=float, default=75.0)
    parser.add_argument("--output-dir", type=Path, default=None)
    args = parser.parse_args()

    if args.duration_hours <= 0 or args.interval_seconds <= 0:
        parser.error("Dauer und Intervall müssen positiv sein")

    start_versuch = jetzt()
    out = args.output_dir or Path("artifacts") / f"soak-{start_versuch.strftime('%Y%m%d-%H%M%S')}"
    _pruefe_ausgabe(out, parser)

    print(f"SOAK_VORSTART {iso()} Railway-/SSH-Tiefenprobe", flush=True)
    vorstart = vorstart_probe(args.ssh_timeout)
    if not vorstart.get("ok"):
        print(f"SOAK_VORSTART FEHLER {vorstart.get('fehler') or 'unbekannt'}",
              flush=True)
        print("SOAK_NICHT_GESTARTET Der 24-Stunden-Lauf wurde nicht begonnen; "
              "Railway-/SSH-Zugang und Tiefen-Sample prüfen.", flush=True)
        return 1
    print(f"SOAK_VORSTART OK dauer_ms={vorstart.get('dauer_ms')} "
          f"versuche={vorstart.get('versuche')}", flush=True)

    start = jetzt()
    out.mkdir(parents=True, exist_ok=True)
    health: list[dict[str, Any]] = []
    deep: list[dict[str, Any]] = []
    health_pfad = out / "health.jsonl"
    deep_pfad = out / "betrieb.jsonl"

    abbruch_grund: str | None = None

    def stoppe(signum: int, _frame: Any) -> None:
        nonlocal abbruch_grund
        if abbruch_grund is None:
            abbruch_grund = f"Signal {signum}"
        STOP.set()

    signal.signal(signal.SIGINT, stoppe)
    signal.signal(signal.SIGTERM, stoppe)

    print(f"SOAK_START {iso(start)}", flush=True)
    print(f"OUTPUT_DIR {out}", flush=True)
    print(f"DAUER {args.duration_hours:g} h, HEALTH {args.interval_seconds:g} s, "
          f"DEEP {args.deep_interval_seconds:g} s", flush=True)

    deadline = time.monotonic() + args.duration_hours * 3600
    next_deep = time.monotonic()
    while not STOP.is_set() and time.monotonic() < deadline:
        h = health_holen(args.health_timeout)
        health.append(h)
        anhaengen(health_pfad, h)
        if h["ok"]:
            b = _betrieb(h["daten"])
            print(f"{h['ts']} health status={b.get('status')} "
                  f"takt={b.get('letzter_takt')} paper={h['daten'].get('paper_tick')} "
                  f"warn={b.get('warnungen')} hinweis={b.get('hinweise')} "
                  f"db={b.get('db_mb')} rss={b.get('rss_mb')}", flush=True)
        else:
            print(f"{h['ts']} health FEHLER {h.get('fehler')}", flush=True)

        if time.monotonic() >= next_deep:
            d = deep_holen_mit_wiederholung(args.ssh_timeout)
            deep.append(d)
            anhaengen(deep_pfad, d)
            if d["ok"]:
                daten = d["daten"]
                jobs = daten.get("jobs") or []
                company = daten.get("company") or {}
                print(f"{d['ts']} deep takt={daten.get('takt', {}).get('status')} "
                      f"spider={next((j.get('letzter_erfolg') for j in jobs if j.get('name') == 'spider'), None)} "
                      f"queue={company.get('queue_offen')} "
                      f"queue_age={company.get('queue_alter_max_s')} "
                      f"dead={company.get('dead_letter')} "
                      f"warnungen={len(daten.get('warnungen') or [])}", flush=True)
            else:
                print(f"{d['ts']} deep FEHLER {d.get('fehler')}", flush=True)
            next_deep = time.monotonic() + args.deep_interval_seconds

        zusammenfassung_schreiben(start, health, deep, out)
        rest = min(args.interval_seconds, max(0.0, deadline - time.monotonic()))
        if rest > 0:
            STOP.wait(rest)

    ende = jetzt()
    zusammenfassung_schreiben(start, health, deep, out, ende)
    regulaer = abbruch_grund is None and not STOP.is_set()
    monitor_status = {
        "start": iso(start),
        "ende": iso(ende),
        "regulaer": regulaer,
        "abbruch": not regulaer,
        "abbruch_grund": abbruch_grund or ("STOP gesetzt" if STOP.is_set() else None),
        "dauer_sekunden": round(max(0.0, (ende - start).total_seconds()), 1),
        "soll_dauer_sekunden": round(args.duration_hours * 3600, 1),
        "samples": len(health),
        "deep_samples": len(deep),
        "summary": str(out / "summary.md"),
    }
    status_pfad = out / "monitor-status.json"
    tmp = out / ".monitor-status.json.tmp"
    tmp.write_text(
        json.dumps(monitor_status, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    tmp.replace(status_pfad)
    print(f"SOAK_ENDE {iso(ende)} samples={len(health)} deep={len(deep)} "
          f"ausgang={'regulaer' if regulaer else 'abgebrochen'} "
          f"summary={out / 'summary.md'}", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
