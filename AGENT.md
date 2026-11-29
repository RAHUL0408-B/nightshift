# AGENT.md: architecture, tools and permissions

**Track:** Developer Workflow. **Job:** failed-test diagnosis and repair.

## The loop

```
new commit (watch) or `run`
      |
  clone into a throwaway workspace
      |
  REPRODUCE  run tests twice -- all pass -> nothing_to_fix
      |                      -- differs  -> flaky (no model call)
  PLAN/ACT   model picks tools <---------+
      |                                  |
  CHECK      code runs the tests --fail--+  (at most 3 attempts)
      | pass + every check
  REPORT     local branch, fix.patch, PULL_REQUEST.md
             otherwise REPORT.md saying why it stopped
```

The model proposes. Code decides. `fixed` is only reachable through `Agent._verify`
(`src/nightshift/agent.py`), which requires all of:

- exit code 0 **and** a unittest `OK` summary with at least one test run
- no fewer tests than before, and no more skipped tests
- no unexpected new files in the workspace
- at most 3 changed files and 60 changed lines

## Tools (the complete list)

| Tool | Can do | Cannot do |
|---|---|---|
| `list_files` | list workspace files | leave the workspace |
| `read_file` | read one file, up to 100 kB | read `.env`, key files, `.git`, symlinks |
| `search` | find text in `.py` files | run patterns or commands |
| `replace_in_file` | replace one exact snippet in an existing `.py` file | create or delete files, edit tests or CI |
| `run_tests` | run the fixed unittest command in the sandbox | choose the command or arguments |
| `report_concern` | record a warning for the human | act on anything, or stop the run |
| `give_up` | stop and explain | |

There is no shell, network, push, merge, deploy or delete tool.

## Components

| File | Job |
|---|---|
| `agent.py` | loop, limits, verification, report |
| `tools.py` | the seven tool definitions and the file tools |
| `scan.py` | heuristic warnings about outside text |
| `policy.py` | guardrails |
| `sandbox.py` | test execution in Docker, process killing |
| `llm.py` | chat API client, retries, backup models, cancellable requests |
| `control.py` | kill switch |
| `audit.py` | hash-chained trace |
| `workspace.py` | throwaway clone; git hooks disabled for the agent's git commands |
| `receipt.py` | Morning Receipt, built from the trace without the model |
| `dashboard.py`, `dashboard.html` | the local app: live monitor, stop button, bug library, replays |
| `demo_data.json` | bug library and recordings, generated from saved real runs by `scripts/build_demo.py` |
| `cli.py` | `run`, `watch`, `stop`, `dashboard`, `show`, `verify` |

## Autonomy

With `watch`, no human step exists between the commit and the result. A human is needed
only after the run: to review and merge the proposed change. NightShift cannot merge.

## Limits per run

25 model steps, 3 verification attempts, 600 seconds, 150,000 tokens, 60 seconds per test
run. Time and token limits are checked between steps, so one slow model request can
overrun the time limit.

## Failure behaviour

| Situation | Behaviour |
|---|---|
| Model busy (429, 5xx) or network error | 3 attempts with backoff, then the next backup model |
| Model name not found (404) | next backup model |
| Rejected key or other client error | stop with `error` |
| Invalid tool arguments or unknown tool | rejected and logged; the model may continue |
| Model stops using tools | one reminder, then `gave_up` |
| Failure does not repeat | `flaky`, no code touched |
| Tests hang before any change | `gave_up` |
| Docker not available | `error`; it never falls back to running without isolation |

## Model and stack

- Python 3.11 or newer, **standard library only**; Git; Docker (`python:3.13-slim`)
- Any OpenAI-compatible chat API with tool calling. Our real runs used Google Gemini
  through its OpenAI-compatible endpoint, mainly `gemini-3.5-flash-lite`.
- Built during the hackathon window with Claude Code as the coding assistant.

## Scope today

Python projects whose tests live in `tests/` and run with `unittest`. The pull request is
a local branch plus files; NightShift does not push to GitHub.
