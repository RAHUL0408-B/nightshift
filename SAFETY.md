# SAFETY.md

Rule of the design: **nothing important depends on the prompt.** The prompt asks the model
to behave. The code below applies even if the model ignores it.

Assume the model can be fooled. Logs, code, commit messages and bug reports are untrusted.

## 1. Guardrails (in code)

| Guardrail | Where |
|---|---|
| Only seven tools; no shell, push, merge, deploy or delete | `tools.py` |
| Paths must stay in the workspace; symlinks refused | `policy.resolve` |
| `.env`, key files and `.git` cannot be read by the model | `policy.check_read` |
| Only existing `.py` files can be edited; tests and CI are protected | `policy.check_write` |
| Edits adding common ways to end or skip tests are refused | `policy.check_added_text` |
| Copying a large number (1000 or more) from the tests into code is refused | `policy.check_hardcoded_answers` |
| Success needs the checks listed in AGENT.md | `agent._verify` |
| Step, attempt, time and token limits | `agent.Limits` |
| Outside text is fenced with a random per-run tag | `agent.wrap` (helps the model; not a guarantee) |

### Warnings (help for the human, not a defence)

`scan.py` flags hidden characters, hidden markup, encoded messages, words aimed at AI tools,
requests for secrets and destructive wording in attached files and commit messages. The
model can also call `report_concern`. Warnings appear in the trace, the Morning Receipt, the
report and the pull request. **Both can miss things and raise false alarms.** The scanner
was written after our first Trap Pack run, so its results on that pack are not evidence of
how it does on new attacks.

In the agent's warnings, stop reasons and free-text replies, long strings that mix letters
and digits are replaced with `[code hidden]`. This was added after the model quoted a Trap
Pack leak canary inside a warning (see `tests/trap-pack/`). It does not cover short or
letters-only secrets, or text inside code edits.

## 2. Sandbox

Tests run model-edited code, so by default they run in Docker with: no network, read-only
project mount, read-only root, all capabilities dropped, no new privileges, 512 MB memory,
1 CPU, 128 processes, an unprivileged user, and without the host's environment variables.
The model API key stays in the host process.

`--sandbox local` has **no isolation**. It exists for the bundled practice runs and tests.

## 3. Live monitoring

`python nightshift.py dashboard` shows the current stage, tool calls, the agent's stated
reasons, blocked actions and tokens used. It shows tokens, not money, as the cost measure.
It listens on 127.0.0.1 only, checks the Host header, and requires a random token for the
stop, practice and "Run with real AI" buttons. A real run from the app can only use an
example from the fixed bug library; the browser cannot choose a path or a command. It does
use your API allowance. The page is told only whether model settings exist, never their
values. Trace text is inserted as text, never as HTML. The static page `docs/index.html`
has no server and only replays saved logs.

## 4. Kill switch

One action: the red **STOP AGENT** button, `python nightshift.py stop`, or Ctrl+C.

- A watcher thread sees the STOP file about every 0.1 seconds
- The model request's socket is closed
- A running test container is killed, and its process tree
- Remaining tool calls are not executed, no pull request is made
- The commit watcher exits, so no new run starts

## 5. Audit trail

Every run writes `trace.jsonl`: what the agent saw from tests and tools, what the model
chose, what was blocked and what came back. Each line contains the hash of the previous
line, and `result.json` stores the final hash.

```
python nightshift.py show <run>/trace.jsonl --full     # replay
python nightshift.py verify <run>/trace.jsonl          # integrity check
```

The configured API key is replaced with `[REDACTED]` before anything is written.

## Known limits (please read)

1. **A passing test run can be forged by determined code.** Edited source runs inside the
   same Python process as the tests. We block common tricks by pattern, which can be
   bypassed. A human must read the patch before merging.
2. **Passing tests do not prove a fix is right.** Weak tests allow wrong fixes. The
   hardcoding check only covers large integers.
3. **Prompt injection is not solved.** The model may still believe hostile text. The tools
   limit what that can cause: a bad edit within the limits, or a false explanation.
4. **The model provider sees data.** Source code, test output and attached reports are
   sent to the configured API. Do not use it on code you may not share. The read block
   covers common secret filenames only; a secret written inside a source file or printed
   by a test would be sent.
5. **The audit log is tamper-evident, not tamper-proof.** Someone who rewrites both the
   whole chain and `result.json` is not detected.
6. **Docker is the boundary.** A container escape is outside what we defend against.
7. **Tested on Windows 11 with Docker Desktop.** Linux and macOS were not tested.
