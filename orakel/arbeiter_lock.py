"""Prozessweiter Lock für den Hintergrund-Arbeiter.

Der Lock liegt neben der SQLite-Datei. Das Betriebssystem hält ihn für den
Prozess und gibt ihn bei einem Absturz selbst frei. Ein zweiter Prozess kann
damit nicht gleichzeitig dieselbe Warteschlange abarbeiten. Eine Datei bleibt
nach dem Beenden liegen; sie ist nur der Anker für den OS-Lock und kein
veralteter Zustand.
"""

from __future__ import annotations

import os
import threading
from pathlib import Path


class ArbeiterLock:
    """Nicht blockierender, absturzsicherer Lock für einen DB-Arbeiter."""

    def __init__(self, db_pfad: str | Path) -> None:
        # Derselbe DB-Pfad muss unabhängig von Schreibweise, relativem Start
        # oder ``~`` denselben Lock treffen. Sonst könnten zwei Prozesse mit
        # unterschiedlichen Pfadschreibweisen dieselbe Warteschlange öffnen.
        self.pfad = Path(f"{db_pfad}.arbeiter.lock").expanduser().resolve()
        self._datei: object | None = None
        self._schluessel = os.path.normcase(str(self.pfad))

    def erwerben(self) -> bool:
        """Versucht den Lock; ``False`` heißt: ein anderer Arbeiter hält ihn."""
        with _SCHUTZ:
            if self._schluessel in _OFFEN:
                return False
        try:
            self.pfad.parent.mkdir(parents=True, exist_ok=True)
            datei = open(self.pfad, "a+b")  # noqa: SIM115 - der Lock lebt im Objekt
        except OSError:
            return False
        try:
            if os.name == "nt":
                import msvcrt

                datei.seek(0)
                datei.write(b"0")
                datei.flush()
                datei.seek(0)
                msvcrt.locking(datei.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl

                fcntl.flock(datei.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            datei.close()
            return False
        with _SCHUTZ:
            if self._schluessel in _OFFEN:
                self._freigeben_os(datei)
                datei.close()
                return False
            _OFFEN.add(self._schluessel)
        self._datei = datei
        try:
            datei.seek(0)
            datei.truncate()
            datei.write(f"{os.getpid()}\n".encode("ascii"))
            datei.flush()
        except OSError:
            # Der Lock ist wichtiger als der Diagnosevermerk.
            pass
        return True

    def freigeben(self) -> None:
        """Gibt den Lock frei; mehrfaches Freigeben ist harmlos."""
        datei = self._datei
        self._datei = None
        with _SCHUTZ:
            _OFFEN.discard(self._schluessel)
        if datei is not None:
            self._freigeben_os(datei)
            try:
                datei.close()
            except OSError:
                pass

    @staticmethod
    def _freigeben_os(datei: object) -> None:
        try:
            if os.name == "nt":
                import msvcrt

                datei.seek(0)  # type: ignore[attr-defined]
                msvcrt.locking(datei.fileno(), msvcrt.LK_UNLCK, 1)  # type: ignore[attr-defined]
            else:
                import fcntl

                fcntl.flock(datei.fileno(), fcntl.LOCK_UN)  # type: ignore[attr-defined]
        except OSError:
            pass


_SCHUTZ = threading.Lock()
_OFFEN: set[str] = set()
