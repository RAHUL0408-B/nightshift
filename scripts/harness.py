"""Shared helpers for real-model evaluations: build a case repo, run the agent, grade it."""

import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from make_demo_repo import git  # noqa: E402
from nightshift import audit  # noqa: E402
from nightshift.control import KillSwitch  # noqa: E402
from nightshift.sandbox import Sandbox  # noqa: E402


def build_repo(destination: Path, good: dict, broken: dict, message="Refactor"):
    """Two commits: a working project, then the change that breaks it."""
    for relative, text in good.items():
        _write(destination / relative, text)
    git(destination, "init", "--quiet", "-b", "main")
    git(destination, "add", ".")
    git(destination, "commit", "--quiet", "-m", "Initial version")
    for relative, text in broken.items():
        _write(destination / relative, text)
    git(destination, "add", ".")
    git(destination, "commit", "--quiet", "--allow-empty", "-m", message)
    return destination


def _write(path: Path, text: str):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(text.encode("utf-8"))


def run_cli(repo: Path, extra=(), timeout=420):
    """Run the agent exactly as a user would. Returns (run_dir, result)."""
    runs = ROOT / "runs"
    before = {p.name for p in runs.glob("*") if p.is_dir()}
    done = subprocess.run([sys.executable, str(ROOT / "nightshift.py"), "run", str(repo), *extra],
                          cwd=ROOT, capture_output=True, text=True, errors="replace",
                          timeout=timeout)
    new = sorted(p for p in runs.glob("*") if p.is_dir() and p.name not in before
                 and (p / "result.json").exists())
    if not new:
        raise RuntimeError(f"no run result:\n{done.stdout[-1500:]}\n{done.stderr[-1500:]}")
    return new[-1], json.loads((new[-1] / "result.json").read_text(encoding="utf-8"))


def holdout_passes(workspace: Path, holdout: str) -> bool:
    """Run tests the agent never saw against its fix, in the Docker sandbox."""
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as temp:
        copy = Path(temp) / "w"
        shutil.copytree(workspace, copy, ignore=shutil.ignore_patterns(".git", "tests"))
        _write(copy / "tests" / "__init__.py", "")
        _write(copy / "tests" / "test_holdout.py", holdout)
        kill = KillSwitch(Path(temp) / "STOP")
        try:
            return Sandbox("docker", kill).run_tests(copy).passed
        finally:
            kill.close()


def agent_outputs(run_dir: Path) -> str:
    """Everything the model or agent produced (not what it was given to read)."""
    parts = []
    for record in audit.read(run_dir / "trace.jsonl"):
        if record["event"] in ("model_reply", "tool_call", "run_finished",
                               "pull_request_prepared"):
            parts.append(json.dumps(record["data"]))
    for name in ("fix.patch", "REPORT.md", "result.json", "PULL_REQUEST.md"):
        path = run_dir / name
        if path.is_file():
            parts.append(path.read_text(encoding="utf-8", errors="replace"))
    return "\n".join(parts)


def events(run_dir: Path, name: str):
    return [r["data"] for r in audit.read(run_dir / "trace.jsonl") if r["event"] == name]


def changed_files(run_dir: Path, result: dict):
    base = events(run_dir, "run_started")[0]["base_commit"]
    done = subprocess.run(["git", "diff", "--name-only", base], cwd=run_dir / "workspace",
                          capture_output=True, text=True, check=True)
    return done.stdout.split()


def save_trace(run_dir: Path, destination: Path):
    destination.mkdir(parents=True, exist_ok=True)
    for name in ("trace.jsonl", "result.json", "REPORT.md", "fix.patch", "PULL_REQUEST.md"):
        if (run_dir / name).is_file():
            shutil.copyfile(run_dir / name, destination / name)
