"""Append-only, hash-chained JSONL audit log. It is also the run trace."""

import hashlib
import json
import threading
import time
from pathlib import Path

GENESIS = "0" * 64


def _digest(record: dict) -> str:
    body = {k: v for k, v in record.items() if k != "hash"}
    return hashlib.sha256(json.dumps(body, sort_keys=True).encode()).hexdigest()


class AuditLog:
    def __init__(self, path: Path, secrets=(), echo=None):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._secrets = [s for s in secrets if s]
        self._echo = echo
        self._lock = threading.Lock()
        self._seq = 0
        self._prev = GENESIS

    @property
    def head(self) -> str:
        return self._prev

    def _redact(self, value):
        if isinstance(value, str):
            for secret in self._secrets:
                value = value.replace(secret, "[REDACTED]")
            return value
        if isinstance(value, dict):
            return {k: self._redact(v) for k, v in value.items()}
        if isinstance(value, list):
            return [self._redact(v) for v in value]
        return value

    def write(self, event: str, **data):
        with self._lock:
            self._seq += 1
            record = {
                "seq": self._seq,
                "time": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                "event": event,
                "data": self._redact(data),
                "prev": self._prev,
            }
            record["hash"] = self._prev = _digest(record)
            with self.path.open("a", encoding="utf-8") as handle:
                handle.write(json.dumps(record) + "\n")
        if self._echo:
            self._echo(record)


def _recorded_head(path: Path):
    try:
        return json.loads((path.parent / "result.json").read_text("utf-8")).get("trace_head")
    except (OSError, ValueError, AttributeError):
        return None


def read(path: Path):
    records = []
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        try:
            records.append(json.loads(line))
        except json.JSONDecodeError:
            break  # a line may be half written while a run is live
    return records


def verify(path: Path):
    """Return (ok, message). Detects edited, removed or reordered lines.

    If result.json sits next to the log, lines cut off the end are detected too.
    Limit: someone who rewrites both the whole chain and result.json is not detected.
    """
    prev = GENESIS
    lines = Path(path).read_text(encoding="utf-8").splitlines()
    for number, line in enumerate(lines, 1):
        try:
            record = json.loads(line)
        except json.JSONDecodeError:
            return False, f"line {number}: not valid JSON"
        if record.get("seq") != number or record.get("prev") != prev:
            return False, f"line {number}: chain broken"
        if record.get("hash") != _digest(record):
            return False, f"line {number}: content was changed"
        prev = record["hash"]
    expected = _recorded_head(Path(path))
    if expected and expected != prev:
        return False, "the log does not end where result.json says it should"
    return True, f"{len(lines)} records, chain intact"
