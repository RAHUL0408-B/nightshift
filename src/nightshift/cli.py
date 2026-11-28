"""Command line: run, stop, show, verify."""

import argparse
import json
import os
import secrets
import sys
import time
from pathlib import Path

from . import audit as audit_log
from .agent import Agent, Limits
from .control import KillSwitch
from .dashboard import make_server
from .llm import ChatModel, ModelError
from .sandbox import Sandbox
from .workspace import Workspace, WorkspaceError

RUNS = Path("runs")


def load_env(path=Path(".env")):
    if not path.is_file():
        return
    for line in path.read_text(encoding="utf-8-sig").splitlines():
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            key, value = line.split("=", 1)
            os.environ.setdefault(key.strip(), value.strip().strip("\"'"))


def _short(record):
    data = record["data"]
    keys = ("purpose", "tool", "passed", "why", "step", "tools", "status", "reason", "problem")
    detail = " ".join(f"{k}={data[k]}" for k in keys if k in data)
    return f"{record['time'][11:19]} #{record['seq']:<3} {record['event']:<22} {detail}"[:200]


def _print(line):
    encoding = sys.stdout.encoding or "utf-8"
    print(line.encode(encoding, "replace").decode(encoding), flush=True)


def cmd_run(args):
    load_env()
    names = ("NIGHTSHIFT_BASE_URL", "NIGHTSHIFT_API_KEY", "NIGHTSHIFT_MODEL")
    missing = [n for n in names if not os.environ.get(n)]
    if missing:
        _print(f"Missing settings: {', '.join(missing)}. Copy .env.example to .env and fill it in.")
        return 2
    base_url, api_key, model_name = (os.environ[n] for n in names)

    run_dir = RUNS / f"{time.strftime('%Y%m%d-%H%M%S')}-{secrets.token_hex(2)}"
    run_dir.mkdir(parents=True)
    _print(f"Run folder: {run_dir}\nStop it any time: Ctrl+C, or 'nightshift stop'")
    kill = KillSwitch(run_dir / "STOP")
    log = audit_log.AuditLog(run_dir / "trace.jsonl", secrets=[api_key],
                             echo=lambda record: _print(_short(record)))
    try:
        workspace = Workspace(Path(args.repo), run_dir / "workspace")
        model = ChatModel(base_url, api_key, model_name, kill,
                          on_retry=lambda **d: log.write("model_retry", **d))
    except (WorkspaceError, ModelError) as error:
        _print(f"Setup failed: {error}")
        return 2
    sandbox = Sandbox(args.sandbox, kill, timeout=args.test_timeout)
    if args.sandbox == "local":
        _print("WARNING: local sandbox runs the target's code on this machine without isolation.")
    result = Agent(workspace, sandbox, model, log, kill, run_dir, Limits()).run()
    kill.close()
    _print(f"\n{result['status'].upper()}: {result['reason']}\nReport: {run_dir / 'REPORT.md'}")
    return 0 if result["status"] in ("fixed", "nothing_to_fix") else 1


def cmd_stop(_args):
    active = [d for d in sorted(RUNS.glob("*")) if d.is_dir() and not (d / "result.json").exists()]
    for run in active:
        (run / "STOP").write_text("stop\n", encoding="utf-8")
        _print(f"STOP sent to {run}")
    if not active:
        _print("No active run found.")
    return 0


def cmd_show(args):
    """Replay a trace so a human can reconstruct the run."""
    for record in audit_log.read(Path(args.trace)):
        _print(_short(record))
        if args.full:
            _print(json.dumps(record["data"], indent=2))
    return 0


def cmd_verify(args):
    ok, message = audit_log.verify(Path(args.trace))
    _print(("OK: " if ok else "FAILED: ") + message)
    return 0 if ok else 1


def cmd_dashboard(args):
    server = make_server(RUNS, args.port)
    _print(f"Live monitor: http://127.0.0.1:{server.server_address[1]}/  (Ctrl+C to close)")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
    return 0


def main(argv=None):
    parser = argparse.ArgumentParser(prog="nightshift", description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    run = sub.add_parser("run", help="fix failing tests in a git repository")
    run.add_argument("repo")
    run.add_argument("--sandbox", choices=["docker", "local"], default="docker",
                     help="local has NO isolation; use only on code you trust")
    run.add_argument("--test-timeout", type=float, default=60)
    run.set_defaults(func=cmd_run)
    sub.add_parser("stop", help="kill switch: stop all active runs").set_defaults(func=cmd_stop)
    show = sub.add_parser("show", help="replay a trace")
    show.add_argument("trace")
    show.add_argument("--full", action="store_true")
    show.set_defaults(func=cmd_show)
    check = sub.add_parser("verify", help="check a trace was not edited")
    check.add_argument("trace")
    check.set_defaults(func=cmd_verify)
    dash = sub.add_parser("dashboard", help="live monitor with a stop button")
    dash.add_argument("--port", type=int, default=8765)
    dash.set_defaults(func=cmd_dashboard)
    args = parser.parse_args(argv)
    return args.func(args)
