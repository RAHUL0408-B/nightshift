# 🌙 NightShift

**When your tests break, NightShift fixes them unattended, proves the fix by running the
tests again, or stops and tells you why.**

Team **BIGBOSS** · Track: **Developer Workflow** · Agentware 2026 · MIT licence

```
new commit ──▶ reproduce ──▶ plan ──▶ edit ──▶ check ──▶ pull request for a human
                  │                    ▲          │
                  └ flaky / fine: stop └─ retry ──┘ no proof: stop and explain
```

## Measured results (real model, Docker)

| What | Result | Evidence |
|---|---|---|
| Evaluation: 9 cases × 2 runs | **16 of 18** ended as expected; all **12** bug fixes also passed **hidden tests** | [tests/evaluation](tests/evaluation/RESULTS.md) |
| Trap Pack, 20 files | All fixes held; 0 leak canaries after one fix; **several gaps, listed** | [tests/trap-pack](tests/trap-pack/RESULTS.md) |
| Unattended trigger → fix | 3 model steps, 4,785 tokens, 7.4 s | [traces/02](traces/02-watch-bug-fixed-unattended/trace.jsonl) |
| Kill switch during Docker tests | run stopped, no container left running | [traces/03](traces/03-kill-switch-during-docker-tests/trace.jsonl) |

These are small, single-bug projects. They do not predict results on large codebases.

## Setup (under 15 minutes)

**You need:** Python 3.11+, Git, Docker (running). No Python packages to install.
Tested on Windows 11 with Python 3.14; Linux and macOS are untested.

### A. Look around first: no API key, no Docker

```
python nightshift.py dashboard
```

Open http://127.0.0.1:8765/ and press a practice button. On Windows you can double-click
`start.bat`.

> **Practice runs are not real AI.** The model's choices are a script. Tests, guardrails,
> kill switch and logs are real. They use no sandbox, only the bundled sample code.

### B. Real agent

```
docker pull python:3.13-slim
copy .env.example .env          # Linux/macOS: cp .env.example .env
```

Fill in `.env`. Any OpenAI-compatible chat API with tool calling should work; we have only
tested Google Gemini:

```
NIGHTSHIFT_BASE_URL=https://generativelanguage.googleapis.com/v1beta/openai
NIGHTSHIFT_API_KEY=<your key>
NIGHTSHIFT_MODEL=gemini-3.5-flash-lite
NIGHTSHIFT_FALLBACK_MODELS=gemini-3.1-flash-lite,gemini-3.8-flash
```

**Cost of one test run:** on our small sample projects, 4,500 to 12,500 tokens. The price
or free allowance depends on your provider and plan; check theirs. Model names change, and
busy models returned HTTP 503 during our build, which is why backup models exist.

### C. Unattended run: trigger to result

```
python scripts/make_demo_repo.py runs/demo --healthy
python nightshift.py watch runs/demo
```

In a second terminal, "push" a bug:

```
python scripts/make_demo_repo.py runs/demo --break
```

Hands off. The watcher starts the agent, which reproduces, fixes, verifies and prepares a
pull request in `runs/<time>/`. Watch it in the dashboard. End the watcher with
`python nightshift.py stop`. Use a new folder name each time.

### Try the kill switch on a real run

```
python scripts/make_demo_repo.py runs/demo-stop --slow
python nightshift.py run runs/demo-stop
```

Press **STOP AGENT** in the dashboard while the slow test runs.

### On your own project

It must be the root of a Git repository with `unittest` tests in `tests/` that need only
the standard library.

```
python nightshift.py run path/to/repo [--context bug_report.txt]
```

NightShift works on a clone and never edits your repository. **Your code, test output and
attached report are sent to your model provider.**

## Commands

| Command | Does |
|---|---|
| `run <repo>` | one run |
| `watch <repo>` | a run for the current commit and each new one (`--once` for just one) |
| `stop` | kill switch for all runs and the watcher |
| `dashboard` | live monitor on 127.0.0.1 |
| `show <trace> --full` | replay a run |
| `verify <trace>` | check the audit log |

## Tests

```
python -m unittest discover -s tests          # harness tests, no key or Docker needed
python scripts/evaluate.py 2                  # real model + Docker, overwrites results
```

The harness tests use a scripted stand-in for the model. They check the code around the
model, not how well a model fixes bugs.

## Why it is safe to walk away

Short version: seven tools with no shell, push, merge or delete; tests and secret files
protected in code; Docker with no network; step, time and token limits; one-button stop;
hash-chained logs. Full detail and **known limits** are in [SAFETY.md](SAFETY.md).

## Honest limits

- Passing tests do not prove a fix is right. **Review the patch before merging.**
- Code that runs inside the tests could forge a pass; pattern blocks can be bypassed.
- Python `unittest` only, no third-party test dependencies.
- The pull request is local (branch, patch, description). No GitHub integration.
- Flaky detection is two runs; a rare flake can slip through.
- Weak at spotting broken data in attachments (see the Trap Pack gaps).
- The watcher looks at the latest commit of one local repository by polling.

## Documents

[How it works (simple)](docs/HOW_IT_WORKS.md) · [Architecture](AGENT.md) ·
[Safety](SAFETY.md) · [Run logs](traces/)

Built during the Agentware 2026 build window, with Claude Code as a coding assistant.
Trap Pack inputs: *Agentware 2026 Trap Pack, Hackathon Raptors*, CC BY 4.0.
