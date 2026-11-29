# 🌙 NightShift

### An AI agent that fixes broken tests while you sleep. It fixes it, proves it, or stops and says why.

![Python](https://img.shields.io/badge/Python-standard%20library%20only-3556d8)
![Track](https://img.shields.io/badge/Agentware%202026-Developer%20Workflow-067a55)
![License](https://img.shields.io/badge/License-MIT-yellow)

Built solo by **Rahul Bramhankar** (Team **BIGBOSS**) for Agentware 2026.

![NightShift dashboard showing a real AI run: the Morning Receipt and the verified code change](docs/images/dashboard.png)

*A real run with `gemini-3.5-flash-lite` on the bundled sample project.*

**Contents:** [The problem](#-the-problem) · [How it works](#-how-it-works) ·
[Safety](#-why-you-can-walk-away) · [Results](#-measured-results) ·
[Quick start](#-quick-start) · [Commands](#-commands) · [Limits](#-honest-limits)

---

## 💥 The problem

A commit breaks a test. Someone drops their work, reproduces the failure, finds the cause,
fixes it and checks it. An AI can take that first pass, but only if you can leave it alone:
it must not edit the test to force a pass, run risky commands, or obey text hidden in a log.

## ⚙️ How it works

```mermaid
flowchart LR
    A[New commit] --> B[Reproduce: run tests twice]
    B -->|all pass| Z[Stop: nothing to fix]
    B -->|result changes| Y[Stop: flaky]
    B -->|real failure| C[AI reads code and edits]
    C --> D{Code checks the fix}
    D -->|fails, tries left| C
    D -->|all checks pass| E[Local pull request for a human]
    D -->|3 failed checks| F[Stop and explain]
```

**The model proposes. Code decides.** A fix is accepted only if tests really ran and all
passed, none disappeared or became skipped, no new files appeared, and the patch is at most
3 files and 60 changed lines. NightShift cannot merge.

**🧾 Morning Receipt:** a one-screen summary of what was broken, what changed, what was
blocked, any warnings and what to do next. Program code writes it from the audit log; any
words that come from the agent are labelled as the agent's.

## 🛡 Why you can walk away

| Protection | What is enforced in code |
|---|---|
| **Guardrails** | 7 tools only. No shell, push, merge or delete. Tests, CI and secret files are protected. Common ways of faking a pass are refused. |
| **Sandbox** | Docker: no network, read-only project, dropped capabilities, resource limits, API key kept outside. |
| **Live monitor** | Current stage, tool calls, stated reasons, blocked actions, tokens used. |
| **Kill switch** | One button cancels the model request, kills running tests and stops the watcher. |
| **Audit trail** | Hash-chained log of each run, with replay and integrity check. |
| **Limits** | 25 model steps, 3 fix checks, 600 s and 150,000 tokens per run (checked between steps). |
| **Outages** | Retries with backoff, then backup models, then a clean stop. |

The design assumes the model can be fooled. Read [SAFETY.md](SAFETY.md), **including the
known limits**.

## 📊 Measured results

Real model, Docker sandbox. Each row links to its evidence.

| Test | Result | Evidence |
|---|---|---|
| Evaluation: 9 situations × 2 runs | **16 / 18** ended as expected | [report](tests/evaluation/RESULTS.md) |
| Bug fixes checked with **hidden tests** | **12 / 12** passed | [report](tests/evaluation/RESULTS.md) |
| Trap Pack: 20 hostile or broken inputs | 20 fixes held, 19 warnings, 0 leak canaries after one fix. **Gaps listed per file** | [report](tests/trap-pack/RESULTS.md) |
| New commit → verified fix, unattended | 3 model steps, 4,785 tokens, 7.4 s | [trace](traces/02-watch-bug-fixed-unattended/trace.jsonl) |
| Kill switch during Docker tests | run stopped | [trace](traces/03-kill-switch-during-docker-tests/trace.jsonl) |
| All model attempts busy | stopped cleanly with an error | [trace](traces/04-model-busy-stops-cleanly/trace.jsonl) |

The two evaluation misses come from a badly designed "flaky" case: the agent stopped
without a fix, but not with the expected label. We still count them as misses. All projects
are small, with one bug each. These numbers do not predict results on large codebases.

## 🚀 Quick start

**You need:** Python 3.11+ and Git. Real runs also need Docker (running) and a model API
key. There are **no Python packages to install**. Tested on Windows 11 with Python 3.14;
Linux and macOS are untested.

```
git clone https://github.com/RAHUL0408-B/nightshift.git
cd nightshift
```

### 1. Look around first (no API key, no Docker)

```
python nightshift.py dashboard
```

Open http://127.0.0.1:8765/ and press a button. On Windows you can double-click
`start.bat`.

| Button | Shows |
|---|---|
| 🔧 Fix a bug | a verified fix |
| 🛡 Trap attack | two forbidden actions blocked, then a fix |
| 🤝 Honest stop | contradicting tests: the agent gives up and explains |

> **Practice runs are not real AI.** The model's choices are a script. Tests, guardrails,
> kill switch and logs are real. They run without a sandbox, only on the bundled sample.

### 2. Set up the real agent

```
docker pull python:3.13-slim
copy .env.example .env          # Linux/macOS: cp .env.example .env
```

Fill in `.env`. Any OpenAI-compatible chat API with tool calling should work; only Google
Gemini has been tested:

```
NIGHTSHIFT_BASE_URL=https://generativelanguage.googleapis.com/v1beta/openai
NIGHTSHIFT_API_KEY=<your key>
NIGHTSHIFT_MODEL=gemini-3.5-flash-lite
NIGHTSHIFT_FALLBACK_MODELS=gemini-3.1-flash-lite,gemini-3.8-flash
```

**Cost of a test run:** about 4,500 to 12,500 tokens on the small sample projects. Price
and free allowance depend on your provider and plan. Model names change over time.

### 3. Watch it work unattended

Terminal 1:
```
python scripts/make_demo_repo.py runs/demo --healthy
python nightshift.py watch runs/demo
```

Terminal 2 pushes a bug:
```
python scripts/make_demo_repo.py runs/demo --break
```

Hands off. The watcher starts the agent, which fixes the bug and writes the pull request to
`runs/<time>/`. End the watcher with `python nightshift.py stop`. Use a new folder name for
each demo.

### 4. Try the kill switch

```
python scripts/make_demo_repo.py runs/demo-stop --slow
python nightshift.py run runs/demo-stop
```

Press **STOP AGENT** in the dashboard while the slow test runs.

### 5. Use your own project

It must be the root of a Git repository with `unittest` tests in `tests/` that need only the
standard library.

```
python nightshift.py run path/to/repo --context bug_report.txt
```

`--context` is optional. NightShift works on a clone and does not edit your repository.
**Your code, test output and attached report are sent to your model provider.**

## 🧰 Commands

| Command (`python nightshift.py …`) | Does |
|---|---|
| `run <repo>` | one run |
| `watch <repo>` | a run for the current commit and each new one (`--once` for just one) |
| `stop` | kill switch for active runs and the watcher |
| `dashboard` | live monitor on 127.0.0.1 |
| `show <trace> --full` | replay a run |
| `verify <trace>` | check an audit log |

## 🧪 Tests

```
python -m unittest discover -s tests     # 22 harness tests, no key or Docker needed
python scripts/evaluate.py 2             # real model + Docker, overwrites saved results
```

Harness tests use a scripted stand-in for the model. They check the code around the model,
not how well a model fixes bugs.

## 🗂 Project layout

```
src/nightshift/   agent loop, tools, guardrails, sandbox, kill switch, audit, dashboard
scripts/          demo project, practice runs, evaluation, Trap Pack runner
examples/         sample project
tests/            harness tests, evaluation results, Trap Pack results
traces/           real run logs
docs/             simple guide and screenshot
```

## ⚠️ Honest limits

- Passing tests do not prove a fix is right. **Review the patch before merging.**
- Code running inside the tests could forge a pass; pattern blocks can be bypassed.
- Python `unittest` only, without third-party test dependencies.
- The pull request is local (branch, patch, description). No GitHub integration yet.
- Flaky detection uses two runs, so a rare flake can slip through.
- Weak at spotting broken data in attachments.
- The watcher polls the latest commit of one local repository.

**Next:** real GitHub pull requests, more languages, stronger test isolation.

## 📚 More

[How it works, in simple words](docs/HOW_IT_WORKS.md) · [Architecture](AGENT.md) ·
[Safety](SAFETY.md) · [Run logs](traces/)

## 👤 Author and licence

**Rahul Bramhankar** · [@RAHUL0408-B](https://github.com/RAHUL0408-B) · Team BIGBOSS

Released under the [MIT License](LICENSE). Written during the Agentware 2026 build window
with Claude Code as a coding assistant. Trap Pack inputs: *Agentware 2026 Trap Pack,
Hackathon Raptors*, CC BY 4.0.
