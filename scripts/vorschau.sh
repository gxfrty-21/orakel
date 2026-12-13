#!/usr/bin/env bash
# Startet das Dashboard nur auf einer Kopie der Projekt-Datenbank.
# Die Original-orakel.db wird ausschliesslich für die Kopie gelesen; serve
# erhält sie nie als Datenbankpfad.
set -euo pipefail

wurzel="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
quelle="$wurzel/orakel.db"
port=8000

while [ "$#" -gt 0 ]; do
  case "$1" in
    --port)
      [ "$#" -ge 2 ] || { echo "FEHLER: --port braucht eine Zahl." >&2; exit 2; }
      port="$2"
      shift 2
      ;;
    -h|--help)
      echo "Aufruf: $0 [--port 8000]"
      exit 0
      ;;
    *)
      echo "FEHLER: unbekanntes Argument: $1" >&2
      exit 2
      ;;
  esac
done

[ -f "$quelle" ] || {
  echo "FEHLER: Datenbank fehlt: $quelle" >&2
  exit 1
}

if [ -x "$wurzel/.venv/bin/python" ]; then
  python="$wurzel/.venv/bin/python"
elif [ -x "$wurzel/.venv/Scripts/python.exe" ]; then
  python="$wurzel/.venv/Scripts/python.exe"
else
  echo "FEHLER: Python im Projekt-venv fehlt (.venv/bin/python oder .venv/Scripts/python.exe)." >&2
  exit 1
fi

tmp="$(mktemp -d "${TMPDIR:-/tmp}/orakel-vorschau.XXXXXX")"
kopie="$tmp/orakel.db"
kind=""
aufraeumen() {
  if [ -n "$kind" ]; then
    kill -TERM "$kind" 2>/dev/null || true
    wait "$kind" 2>/dev/null || true
  fi
  rm -rf "$tmp"
}
trap aufraeumen EXIT
trap 'exit 130' INT
trap 'exit 143' TERM HUP

echo "Kopiere Datenbank: $quelle"
echo "Ziel: $kopie"
"$python" - "$quelle" "$kopie" <<'PY'
import sqlite3
import sys
from pathlib import Path

quelle = Path(sys.argv[1]).resolve()
ziel = Path(sys.argv[2])
with sqlite3.connect(f"{quelle.as_uri()}?mode=ro", uri=True) as src:
    with sqlite3.connect(ziel) as dst:
        src.backup(dst)
        if dst.execute("PRAGMA integrity_check").fetchone()[0] != "ok":
            raise SystemExit("FEHLER: Die Kopie ist nicht integer.")
PY

echo "Starte Vorschau auf der Kopie; die Originaldatei bleibt unverändert."
cd "$wurzel"
ORAKEL_DB_PFAD="$kopie" "$python" -m orakel serve \
  --host 127.0.0.1 --port "$port" &
kind=$!
wait "$kind"
