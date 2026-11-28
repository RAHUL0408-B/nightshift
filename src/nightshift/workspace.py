"""A throwaway clone of the target repo. The original repository is never modified."""

import subprocess
from pathlib import Path


class WorkspaceError(Exception):
    pass


def _git(cwd: Path, *args: str) -> str:
    # Hooks are disabled so the target repo cannot run code on this machine through git.
    command = ["git", "-c", "core.hooksPath=/dev/null", "-c", "core.autocrlf=false", *args]
    done = subprocess.run(command, cwd=cwd, capture_output=True, text=True,
                          encoding="utf-8", errors="replace", timeout=60)
    if done.returncode != 0:
        raise WorkspaceError(f"git {args[0]} failed: {done.stderr.strip()}")
    return done.stdout


def head_commit(repo: Path) -> str:
    return _git(Path(repo).resolve(), "rev-parse", "HEAD").strip()


class Workspace:
    def __init__(self, source: Path, destination: Path):
        source = Path(source).resolve()
        if not (source / ".git").exists():
            raise WorkspaceError(f"target must be the root of a git repository: {source}")
        if not (source / "tests").is_dir():
            raise WorkspaceError("target needs a tests/ folder with unittest tests")
        destination = Path(destination).resolve()
        _git(source, "clone", "--quiet", "--no-hardlinks", str(source), str(destination))
        self.root = destination
        self.base = _git(destination, "rev-parse", "HEAD").strip()

    def recent_change(self, limit: int = 4000) -> str:
        return _git(self.root, "log", "-1", "--stat", "--patch", "--no-color")[:limit]

    def commit_message(self) -> str:
        return _git(self.root, "log", "-1", "--format=%B")

    def diff(self) -> str:
        return _git(self.root, "diff", "--no-color", "--no-ext-diff", self.base)

    def diff_size(self):
        files = lines = 0
        for row in _git(self.root, "diff", "--numstat", self.base).splitlines():
            added, removed, _ = row.split("\t", 2)
            files += 1
            lines += sum(int(n) for n in (added, removed) if n.isdigit())
        return files, lines

    def untracked(self):
        return _git(self.root, "ls-files", "--others", "--exclude-standard").splitlines()

    def commit(self, branch: str, message: str) -> str:
        _git(self.root, "checkout", "--quiet", "-b", branch)
        _git(self.root, "add", "--update")
        _git(self.root, "-c", "user.name=NightShift agent",
             "-c", "user.email=nightshift@example.invalid", "commit", "--quiet", "-m", message)
        return _git(self.root, "rev-parse", "HEAD").strip()
