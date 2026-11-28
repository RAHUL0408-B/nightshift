"""Runs the project's tests. Docker by default: no network, no secrets, read-only code."""

import os
import re
import signal
import subprocess
import sys
import tempfile
import uuid
from dataclasses import dataclass
from pathlib import Path

from .control import Killed, KillSwitch

IMAGE = "python:3.12-slim"
OUTPUT_LIMIT = 8_000


class SandboxError(Exception):
    """The sandbox itself failed (not the tests)."""


@dataclass
class TestResult:
    passed: bool
    ran: int
    skipped: int
    failing: tuple
    output: str
    timed_out: bool = False


def parse(returncode: int, output: str, timed_out: bool = False) -> TestResult:
    """A pass needs exit code 0 AND a unittest summary. Exit code alone is not proof."""
    ran = re.findall(r"^Ran (\d+) tests? in ", output, re.M)
    ran_count = int(ran[-1]) if ran else 0
    ok_line = re.search(r"^OK(?: \(.*\))?\s*$", output, re.M)
    skipped = re.findall(r"skipped=(\d+)", output)
    failing = tuple(sorted(set(re.findall(r"^(?:FAIL|ERROR): (.+)$", output, re.M))))
    passed = returncode == 0 and bool(ok_line) and ran_count > 0 and not timed_out
    tail = output if len(output) <= OUTPUT_LIMIT else "...[cut]...\n" + output[-OUTPUT_LIMIT:]
    return TestResult(passed, ran_count, int(skipped[-1]) if skipped else 0,
                      failing, tail, timed_out)


def _kill_tree(proc: subprocess.Popen):
    if proc.poll() is not None:
        return
    if os.name == "nt":
        subprocess.run(["taskkill", "/F", "/T", "/PID", str(proc.pid)], capture_output=True)
    else:
        os.killpg(proc.pid, signal.SIGKILL)


class Sandbox:
    def __init__(self, mode: str, kill: KillSwitch, timeout: float = 60):
        if mode not in ("docker", "local"):
            raise SandboxError(f"unknown sandbox mode: {mode}")
        self.mode, self.kill, self.timeout = mode, kill, timeout

    def preflight(self):
        if self.mode != "docker":
            return
        try:
            done = subprocess.run(["docker", "image", "inspect", IMAGE],
                                  capture_output=True, text=True, timeout=30)
        except (OSError, subprocess.TimeoutExpired) as error:
            raise SandboxError(f"Docker is not available: {error}") from error
        if done.returncode != 0:
            raise SandboxError(
                f"Docker is not ready. Start Docker, then run: docker pull {IMAGE}\n"
                + done.stderr.strip()
            )

    def _command(self, workspace: Path):
        tests = ["-m", "unittest", "discover", "-s", "tests", "-t", ".", "-v"]
        if self.mode == "local":
            return [sys.executable, "-B", *tests], None
        name = f"nightshift-{uuid.uuid4().hex[:12]}"
        return [
            "docker", "run", "--rm", "--name", name,
            "--network", "none", "--read-only", "--tmpfs", "/tmp",
            "--cap-drop", "ALL", "--security-opt", "no-new-privileges",
            "--memory", "512m", "--cpus", "1", "--pids-limit", "128",
            "--user", "65534:65534", "-e", "PYTHONDONTWRITEBYTECODE=1",
            "-v", f"{workspace.resolve()}:/work:ro", "-w", "/work",
            IMAGE, "python", *tests,
        ], name

    def run_tests(self, workspace: Path) -> TestResult:
        self.kill.check()
        command, container = self._command(Path(workspace))
        env = dict(os.environ)
        if self.mode == "local":
            # Pass only what Python needs to start, so API keys never reach test code.
            keep = ("PATH", "SYSTEMROOT", "TEMP", "TMP", "LANG", "HOME", "USERPROFILE")
            env = {k: os.environ[k] for k in keep if k in os.environ}
        with tempfile.TemporaryFile() as sink:
            try:
                proc = subprocess.Popen(
                    command, cwd=workspace, env=env, stdin=subprocess.DEVNULL,
                    stdout=sink, stderr=subprocess.STDOUT,
                    start_new_session=os.name != "nt",
                )
            except OSError as error:
                raise SandboxError(f"could not start tests: {error}") from error

            def abort():
                if container:
                    subprocess.run(["docker", "kill", container], capture_output=True)
                _kill_tree(proc)

            unregister = self.kill.register(abort)
            timed_out = False
            try:
                proc.wait(timeout=self.timeout)
            except subprocess.TimeoutExpired:
                timed_out = True
                abort()
                proc.wait(timeout=30)
            finally:
                unregister()
                if proc.poll() is None:
                    abort()
            if self.kill.killed:
                raise Killed("kill switch activated during a test run")
            sink.seek(0)
            output = sink.read().decode("utf-8", "replace").replace("\r\n", "\n")
        if self.mode == "docker" and proc.returncode == 125:
            raise SandboxError(f"docker run failed: {output[-500:]}")
        return parse(proc.returncode, output, timed_out)
