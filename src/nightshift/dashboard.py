"""Live monitor with a kill button and practice runs. Listens on 127.0.0.1 only."""

import json
import re
import secrets
import subprocess
import sys
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

from . import audit
from .receipt import receipt

PAGE = Path(__file__).with_name("dashboard.html")
PREVIEW = Path(__file__).resolve().parents[2] / "scripts" / "preview_run.py"
SCENARIOS = ("fix", "attack", "honest")
RUN_NAME = re.compile(r"^\d{8}-\d{6}-[0-9a-f]{4}$")


def run_names(runs: Path):
    """Run folders, newest first. Names start with a timestamp."""
    return sorted((p.parent.name for p in Path(runs).glob("*/trace.jsonl")), reverse=True)


def _summary(run: Path):
    records = audit.read(run / "trace.jsonl")
    data = {r["event"]: r["data"] for r in records}
    model = data.get("run_started", {}).get("model", "")
    return {"name": run.name, "practice": model.startswith("scripted"), "model": model,
            "status": data.get("run_finished", {}).get("status", "no result yet")}


def state(runs: Path, name=None) -> dict:
    names = run_names(runs)
    if not names:
        return {"run": None, "runs": []}
    # Only names found on disk are accepted, so a request cannot choose another path.
    chosen = name if name in names else names[0]
    run = Path(runs) / chosen
    records = audit.read(run / "trace.jsonl")
    chain_ok, chain_message = audit.verify(run / "trace.jsonl")
    patch = run / "fix.patch"
    return {
        "run": chosen,
        "runs": [_summary(Path(runs) / n) for n in names[:15]],
        "events": records,
        "receipt": receipt(records, chain_ok),
        "chain_ok": chain_ok,
        "chain_message": chain_message,
        "finished": (run / "result.json").exists(),
        "stop_requested": (run / "STOP").exists(),
        "patch": patch.read_text(encoding="utf-8") if patch.is_file() else "",
    }


def stop_active(runs: Path):
    stopped = []
    if Path(runs).is_dir():   # also stops the commit watcher, so nothing new starts
        (Path(runs) / "STOP_WATCH").write_text("stop\n", encoding="utf-8")
    for run in Path(runs).glob("*"):
        # Only real run folders (timestamp names), including one that is just starting.
        if RUN_NAME.match(run.name) and run.is_dir() and not (run / "result.json").exists():
            (run / "STOP").write_text("stop\n", encoding="utf-8")
            stopped.append(run.name)
    return stopped


def make_server(runs: Path, port: int):
    token = secrets.token_urlsafe(24)
    lock = threading.Lock()
    practice = []

    def start_practice(scenario):
        """Start one fixed practice scenario. Never runs anything chosen by the caller."""
        with lock:
            if practice and practice[-1].poll() is None:
                return 409, {"error": "a practice run is already going"}
            practice[:] = [subprocess.Popen(
                [sys.executable, str(PREVIEW), SCENARIOS[SCENARIOS.index(scenario)]],
                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)]
        return 200, {"started": scenario}

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def _host_ok(self):
            # Rejects other hostnames pointed at 127.0.0.1 (DNS rebinding).
            port_now = self.server.server_address[1]
            return self.headers.get("Host") in (f"127.0.0.1:{port_now}", f"localhost:{port_now}")

        def _send(self, status, body, kind):
            data = body.encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", f"{kind}; charset=utf-8")
            self.send_header("Content-Length", str(len(data)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Frame-Options", "DENY")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.end_headers()
            self.wfile.write(data)

        def do_GET(self):
            url = urlsplit(self.path)
            if not self._host_ok():
                self._send(403, "forbidden", "text/plain")
            elif url.path == "/":
                self._send(200, PAGE.read_text(encoding="utf-8").replace("__TOKEN__", token),
                           "text/html")
            elif url.path == "/state":
                name = parse_qs(url.query).get("run", [None])[0]
                self._send(200, json.dumps(state(runs, name)), "application/json")
            else:
                self._send(404, "not found", "text/plain")

        def do_POST(self):
            sent = self.headers.get("X-Stop-Token", "")
            if not self._host_ok() or not secrets.compare_digest(sent.encode(), token.encode()):
                self._send(403, "forbidden", "text/plain")
            elif self.path == "/stop":
                self._send(200, json.dumps({"stopped": stop_active(runs)}), "application/json")
            elif self.path.startswith("/practice/") and self.path[10:] in SCENARIOS:
                status, body = start_practice(self.path[10:])
                self._send(status, json.dumps(body), "application/json")
            else:
                self._send(404, "not found", "text/plain")

    server = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    server.token = token
    return server
