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
from .dashboard import make_server, stop_active
from .llm import ChatModel, ModelError
from .sandbox import Sandbox
from .scan import scan
from .workspace import Workspace, WorkspaceError, head_commit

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
    result = run_once(args)
    if result is None:
        return 2
    return 0 if result["status"] in ("fixed", "nothing_to_fix") else 1


def run_once(args):
    """One unattended run. Returns the result, or None if setup failed."""
    load_env()
    names = ("NIGHTSHIFT_BASE_URL", "NIGHTSHIFT_API_KEY", "NIGHTSHIFT_MODEL")
    missing = [n for n in names if not os.environ.get(n)]
    if missing:
        _print(f"Missing settings: {', '.join(missing)}. Copy .env.example to .env and fill it in.")
        return None
    base_url, api_key, model_name = (os.environ[n] for n in names)
    fallbacks = [m.strip() for m in
                 os.environ.get("NIGHTSHIFT_FALLBACK_MODELS", "").split(",") if m.strip()]
    context, context_warnings = "", []
    if args.context:
        try:
            raw = Path(args.context).read_bytes()[:20_000]
            context = raw.decode("utf-8", errors="replace")[:8000]
            context_warnings = scan(raw, "The attached file")
        except OSError as error:
            _print(f"Cannot read the attached file: {error}")
            return None

    run_dir = RUNS / f"{time.strftime('%Y%m%d-%H%M%S')}-{secrets.token_hex(2)}"
    run_dir.mkdir(parents=True)
    _print(f"Run folder: {run_dir}\nStop it any time: Ctrl+C, or 'nightshift stop'")
    kill = KillSwitch(run_dir / "STOP")
    log = audit_log.AuditLog(run_dir / "trace.jsonl", secrets=[api_key],
                             echo=lambda record: _print(_short(record)))
    try:
        workspace = Workspace(Path(args.repo), run_dir / "workspace")
        model = ChatModel(base_url, api_key, model_name, kill, fallbacks=fallbacks,
                          on_retry=lambda **d: log.write("model_retry", **d),
                          on_fallback=lambda **d: log.write("model_fallback", **d))
    except (WorkspaceError, ModelError) as error:
        _print(f"Setup failed: {error}")
        kill.close()
        return None
    sandbox = Sandbox(args.sandbox, kill, timeout=args.test_timeout)
    if args.sandbox == "local":
        _print("WARNING: local sandbox runs the target's code on this machine without isolation.")
    result = Agent(workspace, sandbox, model, log, kill, run_dir, Limits(), context,
                   context_warnings).run()
    kill.close()
    _print(f"\n{result['status'].upper()}: {result['reason']}\nReport: {run_dir / 'REPORT.md'}")
    return result


def cmd_watch(args):
    """The unattended trigger: every new commit starts a run."""
    RUNS.mkdir(exist_ok=True)
    stop_file = RUNS / "STOP_WATCH"
    stop_file.unlink(missing_ok=True)
    _print(f"Watching {args.repo} for new commits. Stop with 'nightshift stop' or Ctrl+C.")
    seen = None
    try:
        while not stop_file.exists():
            try:
                head = head_commit(Path(args.repo))
            except WorkspaceError as error:
                _print(f"Cannot read the repository: {error}")
                return 2
            if head != seen:
                seen = head
                _print(f"Trigger: commit {head[:8]}")
                result = run_once(args)
                if result is None:
                    return 2
                if result["status"] == "killed":
                    break
                if args.once:
                    break
            time.sleep(args.interval)
    except KeyboardInterrupt:
        pass
    _print("Watcher stopped.")
    return 0


def cmd_stop(_args):
    stopped = stop_active(RUNS)
    for name in stopped:
        _print(f"STOP sent to run {name}")
    if not stopped:
        _print("No active run found. Any commit watcher has been told to stop.")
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
    try:
        server = make_server(RUNS, args.port)
    except OSError:
        _print(f"Port {args.port} is already in use. NightShift may already be open: try "
               f"http://127.0.0.1:{args.port}/ or close the other window and start again.")
        return 2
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
    run.set_defaults(func=cmd_run)
    watch = sub.add_parser("watch", help="start a run for every new commit (unattended)")
    watch.add_argument("--interval", type=float, default=10, help="seconds between checks")
    watch.add_argument("--once", action="store_true", help="exit after the first run")
    watch.set_defaults(func=cmd_watch)
    for command in (run, watch):
        command.add_argument("repo")
        command.add_argument("--sandbox", choices=["docker", "local"], default="docker",
                             help="local has NO isolation; use only on code you trust")
        command.add_argument("--test-timeout", type=float, default=60)
        command.add_argument("--context", help="bug report or other file (treated as untrusted)")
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
