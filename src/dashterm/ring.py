"""The sound an alarm makes: a repeating two-tone beep on Windows."""

import sys
import threading
from collections.abc import Callable


def _windows_beep() -> Callable[[int, int], None] | None:
    if sys.platform != "win32":
        return None
    try:
        import winsound

        return winsound.Beep
    except ImportError:
        return None


class Ringer:
    """Beeps in the background until stopped (or after max_seconds)."""

    def __init__(self, beep: Callable[[int, int], None] | None = None, max_seconds: float = 60) -> None:
        self._beep = beep if beep is not None else _windows_beep()
        self.max_seconds = max_seconds
        self._stop = threading.Event()
        self._thread: threading.Thread | None = None

    @property
    def ringing(self) -> bool:
        return self._thread is not None and self._thread.is_alive()

    def start(self) -> None:
        if self._beep is None or self.ringing:
            return
        self._stop.clear()
        self._thread = threading.Thread(target=self._run, daemon=True)
        self._thread.start()

    def stop(self) -> None:
        self._stop.set()
        if self._thread is not None:
            self._thread.join(timeout=2)
            self._thread = None

    def _run(self) -> None:
        waited = 0.0
        while not self._stop.is_set() and waited < self.max_seconds:
            try:
                self._beep(880, 180)
                self._beep(1175, 180)
            except Exception:  # no sound device: stay quiet rather than crash
                return
            if self._stop.wait(0.6):
                return
            waited += 0.96
