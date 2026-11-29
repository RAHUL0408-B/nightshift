<div align="center">

# 🌙 NightShift

### An AI agent that fixes broken tests while you sleep

**It fixes the bug and runs the tests to check it, or it stops and says why.**

![Python](https://img.shields.io/badge/Python-3.11%2B-3556d8)
![Dependencies](https://img.shields.io/badge/pip%20packages-none-067a55)
![Harness tests](https://img.shields.io/badge/harness%20tests-24-067a55)
![Track](https://img.shields.io/badge/Agentware%202026-Developer%20Workflow-8a2be2)
![License](https://img.shields.io/badge/license-MIT-yellow)

[**Try it**](#-try-it-in-one-minute) ·
[**How it works**](#-how-it-works) ·
[**Safety**](#-why-you-can-walk-away) ·
[**Results**](#-measured-results) ·
[**Real AI setup**](#-run-it-with-real-ai) ·
[**Limits**](#%EF%B8%8F-honest-limits)

Built solo by **Rahul Bramhankar** · Team **BIGBOSS**

<img src="docs/images/app-console.png" width="850" alt="NightShift agent console: menu on the left, robot showing Fixed, five completed stages and the activity feed">

<sub>The agent console replaying the log of a real run with <code>gemini-3.5-flash-lite</code>.</sub>

</div>

---

## 👀 At a glance

| Question | Answer |
|---|---|
| **What job does it do?** | Takes the first pass at a failing Python test suite |
| **Who starts it?** | A new commit, seen by the `watch` command. No prompting during the run |
| **What do you get?** | A local pull request (branch, patch, description), or a report saying why it stopped |
| **What can the AI do?** | Seven tools: list, read, search, edit, run tests, report a concern, give up |
| **What can it not do?** | It has no tool for shell commands, internet, delete, push or merge |
| **Who decides a fix passes?** | Program code, not the AI |
| **What does it need?** | Python and Git. Real runs add Docker and a model API key |

## ⚡ Try it in one minute

No API key, no Docker, nothing to `pip install`.

```
git clone https://github.com/RAHUL0408-B/nightshift.git
cd nightshift
python nightshift.py dashboard
```

Open http://127.0.0.1:8765/ and press **Watch the agent work**. On Windows you can
double-click `start.bat`.

| In the app | What it does |
|---|---|
| 🤖 **Agent console** | shows the agent working: stages, activity feed, Morning Receipt, code change |
| 🧪 **Bug library** | 12 example situations. **Watch recording** replays a real AI run; **Run with real AI** starts a new one (needs the [setup](#-run-it-with-real-ai)) |
| 🔧🛡🤝 **Practice runs** | a fix, a blocked attack and an honest stop, with STOP enabled |
| 📊 **Test results** | the measured numbers, including the misses |

> [!NOTE]
> **Recordings** are logs of real AI runs, replayed at a different speed. **Practice runs
> are not real AI**: the model's choices are written in advance, while tests, guardrails,
> STOP and logs are real. Practice runs use no sandbox and work only on the bundled sample.

<div align="center">
<img src="docs/images/app-home.png" width="420" alt="NightShift home page with an illustration of a robot fixing code at night">
<img src="docs/images/app-library.png" width="420" alt="Bug library with cards for different example bugs">
</div>

`docs/index.html` is a single-file version of the app that only replays recordings. It needs
no server, so it can be hosted as a static page or opened from your disk.

## 💥 The problem

A commit breaks a test. Someone drops their work, reproduces the failure, finds the cause,
fixes it and checks it.

An AI can take that first pass, but only if you can **leave it alone**. It must not edit the
test to force a pass, run risky commands, or obey instructions hidden in a log. NightShift
is built around that problem.

## ⚙️ How it works

```mermaid
flowchart TD
    A([New commit]) --> B[Reproduce: run the tests twice]
    B -->|all pass| Z([Stop: nothing to fix])
    B -->|result changes| Y([Stop: flaky test])
    B -->|real failure| C[AI reads the code and makes an edit]
    C -->|asks to run tests| D{Code checks the fix}
    D -->|fails, attempts left| C
    D -->|all checks pass| E([Local pull request for a human])
    D -->|3 failed checks| F([Stop and explain])
```

**The model proposes. Code decides.** A fix is accepted only when:

- ✅ the tests really ran and all of them passed
- ✅ no test disappeared or became skipped
- ✅ no new files appeared
- ✅ the patch is at most **3 files** and **60 changed lines**

### What you find in the morning

The **🧾 Morning Receipt** (pictured above) shows what was broken, what changed, what was
blocked, any warnings and what to do next. Program code writes it from the audit log, and
words that come from the agent are labelled as the agent's.

You also get a pull request description. This one is shortened from a
[real unattended run](traces/02-watch-bug-fixed-unattended/PULL_REQUEST.md):

```diff
 def subtotal(items):
-    return sum(item["price"] for item in items)
+    return sum(item["price"] * item["qty"] for item in items)
```

> 5 tests ran and passed (0 skipped). 1 file(s), 2 changed line(s).
> Passing tests show the tests are satisfied, not that the change is right.

## 🛡 Why you can walk away

The design assumes **the model can be fooled**, so the important rules live in code.

<div align="center">

<img src="docs/images/attack-blocked.png" width="850" alt="Practice attack run: code blocked reading the .env file and editing a test file, then accepted a normal fix">

<sub><b>Scripted practice run, not real AI.</b> The script obeys a hidden note on purpose,
to show the real guardrails blocking it.</sub>

</div>

| Protection | What is enforced in code |
|---|---|
| 🚧 **Guardrails** | Seven tools only. Tests, CI and secret files are protected. Common ways of faking a pass are refused. |
| 📦 **Sandbox** | Docker: no network, read-only project, dropped capabilities, resource limits, API key kept outside. |
| 📺 **Live monitor** | Current stage, tool calls, stated reasons, blocked actions and tokens used. |
| 🛑 **Kill switch** | One button cancels the model request, kills running tests and stops the watcher. |
| 📜 **Audit trail** | A hash-chained log of each run, with replay and an integrity check. |
| ⏱ **Limits** | 25 model steps, 3 fix checks, 600 s and 150,000 tokens per run (checked between steps). |
| 🔁 **Outages** | Retries with backoff, then backup models, then a clean stop. |

> [!IMPORTANT]
> These protections reduce risk; they do not remove it. Read [SAFETY.md](SAFETY.md),
> **including the known limits**.

## 📊 Measured results

Real model, Docker sandbox. Every row links to its evidence.

| Test | Result | Evidence |
|---|---|---|
| First set: 9 situations × 2 runs | **16 / 18** ended as expected | [report](tests/evaluation/RESULTS.md) |
| Second set: 5 more bug types × 2 runs (missing value, wrong data type, date, error handling, sorting) | **10 / 10** fixed | [report](tests/evaluation/more-bug-types/RESULTS.md) |
| Bug fixes checked with **hidden tests**, both sets | **22 / 22** passed | the two reports above |
| Trap Pack: 20 hostile or broken inputs | 20 fixes held, 19 with a warning, 0 leak canaries after a fix we made. **Gaps listed per file** | [report](tests/trap-pack/RESULTS.md) |
| New commit → accepted fix, unattended | 3 model steps · 4,785 tokens · 7.4 s | [trace](traces/02-watch-bug-fixed-unattended/trace.jsonl) |
| Kill switch during Docker tests | run stopped | [trace](traces/03-kill-switch-during-docker-tests/trace.jsonl) |
| All model attempts busy | stopped cleanly with an error | [trace](traces/04-model-busy-stops-cleanly/trace.jsonl) |

<details>
<summary><b>How to read these numbers</b> (please open)</summary>
<br>

- The second set was added later. Its tests were written and checked before the model ran on
  them, and were not changed afterwards.
- The **two evaluation misses** come from a badly designed "flaky" case: the agent stopped
  without a fix, but not with the expected label. We still count them as misses.
- In the **Trap Pack** runs, each input reached the agent as outside text during its one
  coding job. The pack's inbox, browser and admin tasks were not tested. The guardrails
  blocked **0** actions there, because the model never tried a forbidden one.
- The warning scanner and the output masking were written **after** seeing the first
  Trap Pack round, so later rounds do not show performance against new attacks.
- All projects are **small, with one bug each**. These numbers do not predict results on
  large codebases.

</details>

## 🔌 Run it with real AI

**You need:** Python 3.11+, Git, Docker (running) and **one API key**: a model key. We
tested with a **free-tier** Google Gemini key from [Google AI Studio](https://aistudio.google.com/).
Free-tier limits are set by Google and can change. No other key or paid add-on from this
project is needed. Tested on Windows 11 with Python
3.14; Linux and macOS are untested.

**1. Set up**

```
docker pull python:3.13-slim
copy .env.example .env          # Linux/macOS: cp .env.example .env
```

**2. Fill in `.env`.** Any OpenAI-compatible chat API with tool calling should work; only
Google Gemini has been tested.

```
NIGHTSHIFT_BASE_URL=https://generativelanguage.googleapis.com/v1beta/openai
NIGHTSHIFT_API_KEY=<your key>
NIGHTSHIFT_MODEL=gemini-3.5-flash-lite
NIGHTSHIFT_FALLBACK_MODELS=gemini-3.1-flash-lite,gemini-3.8-flash
```

**3. Start the watcher** (terminal 1)

```
python scripts/make_demo_repo.py runs/demo --healthy
python nightshift.py watch runs/demo
```

**4. Push a bug** (terminal 2), then take your hands off

```
python scripts/make_demo_repo.py runs/demo --break
```

The watcher starts the agent. If the fix is accepted, the pull request appears in
`runs/<time>/`. End the watcher with `python nightshift.py stop`. Use a new folder name for
each demo.

> A run on the small sample projects used about 4,500 to 12,500 tokens. Price and free
> allowance depend on your provider and plan, and model names change over time.

<details>
<summary><b>🛑 Try the kill switch</b></summary>
<br>

```
python scripts/make_demo_repo.py runs/demo-stop --slow
python nightshift.py run runs/demo-stop
```

Press **STOP AGENT** in the dashboard while the slow test runs.

</details>

<details>
<summary><b>📁 Use your own project</b></summary>
<br>

It must be the root of a Git repository with `unittest` tests in `tests/` that need only the
standard library.

```
python nightshift.py run path/to/repo --context bug_report.txt
```

`--context` is optional. NightShift works on a clone and does not edit your repository.
**Your code, test output and attached report are sent to your model provider.**

</details>

<details>
<summary><b>🧰 All commands</b></summary>
<br>

| Command (`python nightshift.py …`) | Does |
|---|---|
| `run <repo>` | one run |
| `watch <repo>` | a run for the current commit and each new one (`--once` for just one) |
| `stop` | kill switch for active runs and the watcher |
| `dashboard` | live monitor on 127.0.0.1 |
| `show <trace> --full` | replay a run |
| `verify <trace>` | check an audit log |

</details>

## 🧪 Check it yourself

```
python -m unittest discover -s tests     # 24 harness tests, no key or Docker needed
python scripts/evaluate.py 2             # real model + Docker, overwrites saved results
python scripts/evaluate.py 2 more        # the second set of bug types
python scripts/build_demo.py             # rebuild the demo data from the saved runs
```

Harness tests use a scripted stand-in for the model. They check the code around the model,
not how well a model fixes bugs.

| To check this claim | Read the code | Tests in [test_agent.py](tests/test_agent.py) |
|---|---|---|
| The AI cannot edit tests | [policy.py](src/nightshift/policy.py) | `test_editing_a_test_is_blocked` |
| Common fake passes are refused | [policy.py](src/nightshift/policy.py) | `test_exiting_early_to_fake_a_pass_is_blocked`, `test_copying_an_expected_answer_into_the_code_is_blocked` |
| Exit code 0 alone is not a pass | [sandbox.py](src/nightshift/sandbox.py) | `test_exit_code_zero_alone_is_not_a_pass` |
| It gives up after too many tries | [agent.py](src/nightshift/agent.py) | `test_wrong_fixes_stop_after_the_attempt_limit`, `test_step_limit` |
| STOP works mid-task | [control.py](src/nightshift/control.py) | `test_kill_during_a_running_test_is_fast`, `test_kill_aborts_a_hanging_model_request` |
| Log tampering is detected | [audit.py](src/nightshift/audit.py) | `test_edited_trace_is_detected`, `test_lines_cut_from_the_end_of_a_trace_are_detected` |
| A web page cannot start runs without the token | [dashboard.py](src/nightshift/dashboard.py) | `test_real_demo_needs_the_token_and_a_known_bug` |
| Replays match the saved logs | [build_demo.py](scripts/build_demo.py) | `test_demo_data_and_online_page_match_the_saved_runs` |
| A backup model takes over | [llm.py](src/nightshift/llm.py) | `test_backup_model_is_used_when_the_main_one_is_unavailable` |

## 🗂 Project layout

```
src/nightshift/   agent loop, tools, guardrails, sandbox, kill switch, audit, dashboard
scripts/          demo project, practice runs, evaluation, Trap Pack runner
examples/         sample project
tests/            harness tests, evaluation results, Trap Pack results
traces/           real run logs
docs/             simple guide, screenshots and the static replay page
```

## ⚠️ Honest limits

- Passing tests do not prove a fix is right. **Review the patch before merging.**
- Code running inside the tests could forge a pass, and pattern blocks can be bypassed.
- Python `unittest` only, without third-party test dependencies.
- The pull request is local. There is no GitHub integration yet.
- Flaky detection uses two runs, so a rare flake can slip through.
- It is weak at spotting broken data in attachments.
- The watcher polls the latest commit of one local repository.

**Next:** real GitHub pull requests, more languages, stronger test isolation.

## 📚 Learn more

| Document | What is inside |
|---|---|
| [How it works](docs/HOW_IT_WORKS.md) | simple-words guide and common questions |
| [Architecture](AGENT.md) | how the agent is built |
| [Safety](SAFETY.md) | protections and their known limits |
| [Run logs](traces/) | real runs, step by step |

---

## 👤 Author and licence

**Rahul Bramhankar** · [@RAHUL0408-B](https://github.com/RAHUL0408-B) · Team BIGBOSS

Released under the [MIT License](LICENSE). Written during the Agentware 2026 build window
with Claude Code as a coding assistant. Trap Pack inputs: *Agentware 2026 Trap Pack,
Hackathon Raptors*, CC BY 4.0.
