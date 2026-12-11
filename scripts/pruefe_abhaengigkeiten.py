#!/usr/bin/env python3
"""Prüft die installierten Python-Abhängigkeiten mit ``pip-audit``.

Der Befehl ändert nichts: Er liest die aktuelle Umgebung und fragt die
PyPI-/OSV-Datenbank nach bekannten Sicherheitslücken. Die Exit-Codes sind
bewusst getrennt:

* ``0`` – keine bekannten Sicherheitslücken,
* ``1`` – mindestens ein Fund (pip-audit-Ergebnis),
* ``2`` – das Prüfwerkzeug fehlt oder pip-audit konnte nicht laufen.

Es gibt keinen ``--fix``-Pfad und keine automatischen Upgrades. Ein Fund wird
im Bericht genannt und getrennt behoben.
"""
from __future__ import annotations

import importlib.util
import subprocess
import sys

PIP_AUDIT_VERSION = "2.10.1"


def _befehl() -> list[str]:
    return [
        sys.executable,
        "-m",
        "pip_audit",
        "--progress-spinner",
        "off",
        "--format",
        "columns",
        "--desc",
        "on",
    ]


def pruefe_umgebung(lauf=subprocess.run) -> int:
    """Startet pip-audit und übersetzt dessen Exit-Code in die Prüf-Codes."""
    if importlib.util.find_spec("pip_audit") is None:
        print(
            "Abhängigkeits-Prüfung nicht möglich: pip-audit fehlt. "
            f"Installieren mit: python -m pip install pip-audit=={PIP_AUDIT_VERSION}",
            file=sys.stderr,
        )
        return 2

    ergebnis = lauf(_befehl(), check=False)  # noqa: S603 - feste Argumentliste, keine Shell
    if ergebnis.returncode == 0:
        print("Abhängigkeiten OK: keine bekannten Sicherheitslücken.")
        return 0
    if ergebnis.returncode == 1:
        print(
            "Abhängigkeits-Prüfung fehlgeschlagen: mindestens ein Fund. "
            "Keine automatische Änderung; Fund prüfen und bewusst beheben.",
            file=sys.stderr,
        )
        return 1
    print(
        "Abhängigkeits-Prüfung nicht möglich: pip-audit endete mit "
        f"Exit-Code {ergebnis.returncode}.",
        file=sys.stderr,
    )
    return 2


def main() -> int:
    return pruefe_umgebung()


if __name__ == "__main__":
    raise SystemExit(main())
