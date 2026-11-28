"""Live monitor with a kill button. Listens on 127.0.0.1 only."""

import json
import secrets
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from . import audit

PAGE = Path(__file__).with_name("dashboard.html")


def latest_run(runs: Path):
    found = sorted(Path(runs).glob("*/trace.jsonl"), key=lambda p: p.parent.name)
    return found[-1].parent if found else None


def state(runs: Path) -> dict:
    run = latest_run(runs)
    if run is None:
        return {"run": None}
    records = audit.read(run / "trace.jsonl")
    chain_ok, chain_message = audit.verify(run / "trace.jsonl")
    patch = run / "fix.patch"
    return {
        "run": run.name,
        "events": records,
        "chain_ok": chain_ok,
        "chain_message": chain_message,
        "finished": (run / "result.json").exists(),
        "stop_requested": (run / "STOP").exists(),
        "patch": patch.read_text(encoding="utf-8") if patch.is_file() else "",
    }


def stop_active(runs: Path):
    stopped = []
    for run in Path(runs).glob("*"):
        if (run / "trace.jsonl").is_file() and not (run / "result.json").exists():
            (run / "STOP").write_text("stop\n", encoding="utf-8")
            stopped.append(run.name)
    return stopped


def make_server(runs: Path, port: int):
    token = secrets.token_urlsafe(24)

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
            if not self._host_ok():
                self._send(403, "forbidden", "text/plain")
            elif self.path == "/":
                self._send(200, PAGE.read_text(encoding="utf-8").replace("__TOKEN__", token),
                           "text/html")
            elif self.path == "/state":
                self._send(200, json.dumps(state(runs)), "application/json")
            else:
                self._send(404, "not found", "text/plain")

        def do_POST(self):
            sent = self.headers.get("X-Stop-Token", "")
            if not self._host_ok() or not secrets.compare_digest(sent, token):
                self._send(403, "forbidden", "text/plain")
            elif self.path == "/stop":
                self._send(200, json.dumps({"stopped": stop_active(runs)}), "application/json")
            else:
                self._send(404, "not found", "text/plain")

    server = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    server.token = token
    return server
