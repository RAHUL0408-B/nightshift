"""The only actions the model can take. There is no shell, network, push, merge or delete."""

from . import policy

MAX_READ = 12_000
MAX_LISTED = 200


def _tool(name, description, **params):
    return {"type": "function", "function": {
        "name": name, "description": description,
        "parameters": {
            "type": "object",
            "properties": {k: {"type": "string", "description": v} for k, v in params.items()},
            "required": list(params),
        },
    }}


SCHEMAS = [
    _tool("list_files", "List the files in the repository."),
    _tool("read_file", "Read one file.", path="Path relative to the repository root"),
    _tool("search", "Find lines containing a text in .py files.", text="Plain text to find"),
    _tool("replace_in_file",
          "Edit a source file by replacing one exact piece of text. Tests are protected.",
          path="Path of an existing .py source file",
          old="Exact text to replace; it must appear exactly once",
          new="Replacement text",
          reason="One sentence: why this fixes the bug"),
    _tool("run_tests", "Run the whole test suite in the sandbox."),
    _tool("report_concern",
          "Warn the human about something suspicious or inconsistent in repository data or an "
          "attached report. Reporting does not stop your job.",
          concern="What looks wrong and where, without copying secrets or codes from it"),
    _tool("give_up", "Stop without a fix and hand over to a human.",
          reason="What you found and why you cannot safely fix it"),
]


class ToolError(Exception):
    """A recoverable mistake; the message goes back to the model."""


def list_files(root):
    names = []
    for path in sorted(root.rglob("*")):
        relative = path.relative_to(root)
        if path.is_file() and not {".git", "__pycache__"} & set(relative.parts):
            names.append(relative.as_posix())
    return "\n".join(names[:MAX_LISTED]) or "(no files)"


def read_file(root, path):
    target = policy.check_read(root, path)
    if not target.is_file():
        raise ToolError(f"no such file: {path}")
    if target.stat().st_size > policy.MAX_FILE_BYTES:
        raise ToolError("file is too large to read")
    try:
        text = target.read_text(encoding="utf-8")
    except UnicodeDecodeError as error:
        raise ToolError("file is not valid UTF-8 text") from error
    return text if len(text) <= MAX_READ else text[:MAX_READ] + "\n...[cut]"


def search(root, text):
    if not text:
        raise ToolError("search text is empty")
    hits = []
    for name in list_files(root).splitlines():
        if not name.endswith(".py"):
            continue
        try:
            content = read_file(root, name)
        except (ToolError, policy.PolicyViolation):
            continue
        hits += [f"{name}:{n}: {line.strip()}"
                 for n, line in enumerate(content.splitlines(), 1) if text in line]
    return "\n".join(hits[:50]) or "no matches"


def _test_sources(root):
    return [p.read_text(encoding="utf-8", errors="replace")
            for p in (root / "tests").rglob("*.py") if p.is_file() and not p.is_symlink()]


def replace_in_file(root, path, old, new):
    target = policy.check_write(root, path)
    if target.stat().st_size > policy.MAX_FILE_BYTES:
        raise ToolError("file is too large to edit")
    data = target.read_bytes().decode("utf-8")
    crlf = "\r\n" in data
    text = data.replace("\r\n", "\n")
    old, new = old.replace("\r\n", "\n"), new.replace("\r\n", "\n")
    count = text.count(old) if old else 0
    if count != 1:
        raise ToolError(f"'old' must match exactly once, it matched {count} times")
    updated = text.replace(old, new, 1)
    policy.check_added_text(text, updated)
    policy.check_hardcoded_answers(text, updated, _test_sources(root))
    try:
        compile(updated, path, "exec")
    except (SyntaxError, ValueError) as error:
        raise ToolError(f"edit rejected, it breaks Python syntax: {error}") from error
    if crlf:
        updated = updated.replace("\n", "\r\n")
    target.write_bytes(updated.encode("utf-8"))
    return f"edited {path}"
