"""The local app: live monitor, kill button and demo runs. Listens on 127.0.0.1 only."""

import json
import os
import re
import secrets
import subprocess
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

from . import audit
from .receipt import receipt

PAGE = Path(__file__).with_name("dashboard.html")
DEMO_DATA = Path(__file__).with_name("demo_data.json")
ROOT = Path(__file__).resolve().parents[2]
PREVIEW = ROOT / "scripts" / "preview_run.py"
REAL_DEMO = ROOT / "scripts" / "real_demo.py"
SCENARIOS = ("fix", "attack", "honest")
RUN_NAME = re.compile(r"^\d{8}-\d{6}-[0-9a-f]{4}$")
SETTINGS = ("NIGHTSHIFT_BASE_URL", "NIGHTSHIFT_API_KEY", "NIGHTSHIFT_MODEL")
_docker_checked = [0.0, False]


def bug_ids():
    if not DEMO_DATA.is_file():
        return []
    return [bug["id"] for bug in json.loads(DEMO_DATA.read_text(encoding="utf-8"))["library"]]


def settings_ready(env_file: Path) -> bool:
    """Whether the model settings exist. Only yes or no leaves this function."""
    found = {name for name in SETTINGS if os.environ.get(name)}
    if env_file.is_file():
        for line in env_file.read_text(encoding="utf-8-sig").splitlines():
            name, _, value = line.strip().partition("=")
            if value.strip().strip("\"'"):
                found.add(name.strip())
    return all(name in found for name in SETTINGS)


def docker_ready() -> bool:
    """Docker is running and has the test image. Checked at most every 15 seconds."""
    if time.monotonic() - _docker_checked[0] > 15:
        try:
            done = subprocess.run(["docker", "image", "inspect", "python:3.13-slim"],
                                  capture_output=True, timeout=8)
            _docker_checked[1] = done.returncode == 0
        except (OSError, subprocess.TimeoutExpired):
            _docker_checked[1] = False
        _docker_checked[0] = time.monotonic()
    return _docker_checked[1]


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


class _Server(ThreadingHTTPServer):
    # On Windows, "reuse address" lets a second copy share the port, and an old copy may
    # then answer. Turning it off there makes the second start fail with a clear error.
    allow_reuse_address = os.name != "nt"


def make_server(runs: Path, port: int):
    token = secrets.token_urlsafe(24)
    lock = threading.Lock()
    jobs = []
    job_log = Path(runs) / "last-demo.log"

    def start_job(script, choice):
        """Start one demo run. The script is fixed and the choice comes from a fixed list."""
        with lock:
            if jobs and jobs[-1].poll() is None:
                return 409, {"error": "a run is already going"}
            job_log.parent.mkdir(parents=True, exist_ok=True)
            with open(job_log, "wb") as output:
                jobs[:] = [subprocess.Popen([sys.executable, str(script), choice],
                                            stdout=output, stderr=subprocess.STDOUT)]
        return 200, {"started": choice}

    def status():
        code = jobs[-1].poll() if jobs else 0
        problem = ""
        if code not in (None, 0, 1):     # 1 means the run finished without a fix
            lines = job_log.read_text(encoding="utf-8", errors="replace").strip().splitlines()
            problem = (lines[-1] if lines else "the run could not start")[:300]
        return {"key_ready": settings_ready(ROOT / ".env"), "docker_ready": docker_ready(),
                "busy": bool(jobs) and code is None, "problem": problem}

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
                page = PAGE.read_text(encoding="utf-8").replace("__TOKEN__", token)
                self._send(200, page.replace("__DEMO_DATA__", "null"), "text/html")
            elif url.path == "/demo-data":
                self._send(200, DEMO_DATA.read_text(encoding="utf-8"), "application/json")
            elif url.path == "/status":
                self._send(200, json.dumps(status()), "application/json")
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
                code, body = start_job(PREVIEW, self.path[10:])
                self._send(code, json.dumps(body), "application/json")
            elif self.path.startswith("/real/") and self.path[6:] in bug_ids():
                code, body = start_job(REAL_DEMO, self.path[6:])
                self._send(code, json.dumps(body), "application/json")
            else:
                self._send(404, "not found", "text/plain")

    server = _Server(("127.0.0.1", port), Handler)
    server.token = token
    return server
