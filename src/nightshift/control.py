"""Kill switch. One STOP file aborts the model request and kills running commands."""

import threading
from pathlib import Path


class Killed(Exception):
    """Raised as soon as the kill switch is on."""


class KillSwitch:
    def __init__(self, stop_file: Path, poll_seconds: float = 0.1):
        self.stop_file = Path(stop_file)
        self._event = threading.Event()
        self._closed = threading.Event()
        self._lock = threading.Lock()
        self._cancellers = {}
        self._next_id = 0
        self._poll = poll_seconds
        threading.Thread(target=self._watch, daemon=True).start()

    def _watch(self):
        while not self._closed.is_set():
            if self.stop_file.exists():
                self.trigger()
                return
            self._closed.wait(self._poll)

    def trigger(self):
        with self._lock:
            if self._event.is_set():
                return
            self._event.set()
            cancellers = list(self._cancellers.values())
        for cancel in cancellers:
            _quietly(cancel)

    @property
    def killed(self) -> bool:
        return self._event.is_set() or self.stop_file.exists()

    def check(self):
        if self.killed:
            self.trigger()
            raise Killed("kill switch activated")

    def register(self, cancel):
        """Register a function that aborts in-flight work. Returns an unregister function."""
        with self._lock:
            key = self._next_id
            self._next_id += 1
            self._cancellers[key] = cancel
            already = self._event.is_set()
        if already:
            _quietly(cancel)
        return lambda: self._cancellers.pop(key, None)

    def wait(self, seconds: float):
        """Sleep that the kill switch can interrupt."""
        self._event.wait(seconds)
        self.check()

    def close(self):
        self._closed.set()


def _quietly(fn):
    try:
        fn()
    except Exception:  # a failing canceller must never stop the others
        pass
