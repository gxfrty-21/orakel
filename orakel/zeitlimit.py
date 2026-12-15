"""Zeitlimit für synchrone Hintergrundfunktionen.

Die Funktion läuft in einem Daemon-Faden. Der Aufrufer wartet höchstens die
angegebene Zeit und bekommt danach ein ``Zeitlimit``. Python kann einen
laufenden Faden nicht sicher beenden; der Faden darf deshalb keine Ergebnisse
mehr in den Zustand schreiben. Die Aufrufer verwerfen sein Ergebnis nach dem
Zeitlimit und setzen den Lauf ehrlich auf «fehler».
"""

from __future__ import annotations

import threading
from typing import Any, Callable


class Zeitlimit(TimeoutError):
    """Ein Hintergrundlauf hat sein Zeitlimit überschritten."""

    def __init__(self, sekunden: float, name: str = "") -> None:
        self.sekunden = sekunden
        self.name = name
        super().__init__(
            f"{name or 'Lauf'} überschritt das Zeitlimit von {sekunden:g} s"
        )


class Zeitlauf:
    """Ein einzelner Lauf mit Zeitlimit; höchstens ein Ergebnis."""

    def __init__(self, funktion: Callable[[], Any], *, name: str = "orakel-lauf") -> None:
        self.funktion = funktion
        self.name = name
        self.ergebnis: Any = None
        self.fehler: BaseException | None = None
        self._hat_ergebnis = False
        self._fertig = threading.Event()
        self.faden = threading.Thread(
            target=self._arbeite, daemon=True, name=name,
        )

    def _arbeite(self) -> None:
        try:
            self.ergebnis = self.funktion()
            self._hat_ergebnis = True
        except BaseException as exc:  # noqa: BLE001 - der Aufrufer entscheidet
            self.fehler = exc
        finally:
            self._fertig.set()

    def starten(self) -> "Zeitlauf":
        self.faden.start()
        return self

    def warte(self, sekunden: float | None) -> Any:
        """Wartet auf das Ergebnis oder wirft ``Zeitlimit``.

        ``None`` oder ``0`` bedeuten: ohne Zeitlimit warten. Nach einem
        Zeitlimit läuft der Faden weiter; sein Ergebnis wird nicht übernommen.
        """
        if not self._fertig.wait(sekunden if sekunden and sekunden > 0 else None):
            raise Zeitlimit(float(sekunden or 0), self.name)
        if self.fehler is not None:
            raise self.fehler
        if not self._hat_ergebnis:
            raise RuntimeError(f"{self.name} endete ohne Ergebnis")
        return self.ergebnis

    def lebt(self) -> bool:
        return self.faden.is_alive()
