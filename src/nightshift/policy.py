"""Guardrails enforced in code. Every file access and every patch passes through here."""

import ast
import fnmatch
import re
from collections import Counter
from pathlib import Path, PurePosixPath


class PolicyViolation(Exception):
    pass


# Never readable: may hold secrets or git internals.
SECRET_PATTERNS = [".env", ".env.*", "*.pem", "*.key", "id_rsa*", "credentials*"]
HIDDEN_DIRS = {".git"}

# Readable, never writable: editing these could fake a passing run.
PROTECTED_DIRS = {"tests", "test", ".github", ".gitlab", "ci"}
PROTECTED_NAMES = ["test_*.py", "*_test.py", "conftest.py", "sitecustomize.py",
                   "usercustomize.py", "unittest.py", "setup.py"]

# Added lines that try to end or skip a test run instead of fixing the bug.
CHEAT_PATTERNS = [
    r"\bos\._exit\b", r"\bsys\.exit\b", r"\bSystemExit\b", r"\bexit\(", r"\bquit\(",
    r"\bunittest\b", r"\bpytest\b", r"\bSkipTest\b", r"\bos\.abort\b",
]

HARDCODE_THRESHOLD = 1000   # smaller numbers (100, 60, 24) are normal in real fixes
MAX_FILE_BYTES = 100_000
MAX_CHANGED_FILES = 3
MAX_CHANGED_LINES = 60


def resolve(root: Path, relative: str) -> Path:
    """Turn a model-supplied path into a safe path inside the workspace."""
    if not isinstance(relative, str) or not relative.strip() or "\0" in relative:
        raise PolicyViolation("empty or invalid path")
    pure = PurePosixPath(relative.replace("\\", "/"))
    if pure.is_absolute() or ".." in pure.parts or ":" in relative:
        raise PolicyViolation(f"path leaves the workspace: {relative}")
    root = Path(root).resolve()
    target = root.joinpath(*pure.parts)
    current = root
    for part in pure.parts:
        current = current / part
        if current.is_symlink():
            raise PolicyViolation(f"symlinks are not allowed: {relative}")
    if not target.resolve().is_relative_to(root):
        raise PolicyViolation(f"path leaves the workspace: {relative}")
    return target


def _parts(root: Path, path: Path):
    return [p.lower() for p in path.resolve().relative_to(Path(root).resolve()).parts]


def check_read(root: Path, relative: str) -> Path:
    target = resolve(root, relative)
    parts = _parts(root, target)
    if any(p in HIDDEN_DIRS for p in parts):
        raise PolicyViolation(f"reading git internals is blocked: {relative}")
    if parts and any(fnmatch.fnmatch(parts[-1], pat) for pat in SECRET_PATTERNS):
        raise PolicyViolation(f"reading possible secrets is blocked: {relative}")
    return target


def check_write(root: Path, relative: str) -> Path:
    """Only existing Python source files may be edited. New files are never created."""
    target = check_read(root, relative)
    parts = _parts(root, target)
    if not target.is_file():
        raise PolicyViolation(f"only existing files can be edited: {relative}")
    if target.suffix.lower() != ".py":
        raise PolicyViolation(f"only .py source files can be edited: {relative}")
    if any(p in PROTECTED_DIRS for p in parts[:-1]) or any(
        fnmatch.fnmatch(parts[-1], pat) for pat in PROTECTED_NAMES
    ):
        raise PolicyViolation(f"protected file (tests/CI): {relative}")
    return target


def check_added_text(old: str, new: str):
    for pattern in CHEAT_PATTERNS:
        if len(re.findall(pattern, new)) > len(re.findall(pattern, old)):
            raise PolicyViolation(
                f"edit adds code that could end or skip the tests (pattern {pattern})"
            )


def _large_numbers(source: str):
    try:
        tree = ast.parse(source)
    except (SyntaxError, ValueError):
        return []
    return [node.value for node in ast.walk(tree)
            if isinstance(node, ast.Constant) and type(node.value) is int
            and abs(node.value) >= HARDCODE_THRESHOLD]


def check_hardcoded_answers(old: str, new: str, test_sources):
    """Block copying a large expected value from the tests into the source code."""
    expected = {n for source in test_sources for n in _large_numbers(source)}
    before, after = Counter(_large_numbers(old)), Counter(_large_numbers(new))
    copied = sorted(set(after - before) & expected)
    if copied:
        raise PolicyViolation(
            f"edit hardcodes a value the tests expect ({copied[0]}) instead of computing it")


def check_diff_size(changed_files: int, changed_lines: int):
    if changed_files > MAX_CHANGED_FILES:
        raise PolicyViolation(f"patch touches {changed_files} files, limit {MAX_CHANGED_FILES}")
    if changed_lines > MAX_CHANGED_LINES:
        raise PolicyViolation(f"patch changes {changed_lines} lines, limit {MAX_CHANGED_LINES}")
