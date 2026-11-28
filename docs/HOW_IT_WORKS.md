# How NightShift works (simple guide)

## The problem
You push code in the evening. A test breaks. Someone has to stop other work, find the
cause, fix it and check it. NightShift does the first pass while nobody is watching.

## Words you need
| Word | Meaning |
|---|---|
| **Test** | Small code that checks other code gives the right answer |
| **Commit** | A saved version of the code in Git |
| **Agent** | A program where an AI model chooses steps and uses tools to finish a job |
| **Tool** | One action the AI is allowed to ask for, such as "read a file" |
| **Guardrail** | A rule enforced by code, which the AI cannot argue with |
| **Sandbox** | A closed box (Docker) where code runs with no internet |
| **Pull request** | A proposed change waiting for a human to approve it |
| **Prompt injection** | Hidden or tricky text that tries to give the AI new orders |

## The story of one run

1. **Trigger.** `python nightshift.py watch <repo>` sees a new commit.
2. **Safe copy.** NightShift clones the project. Your original is never edited.
3. **Reproduce.** It runs the tests twice.
   - All pass: nothing to do.
   - Different results each time: the test is **flaky**, so it stops without calling the AI.
4. **Think.** The AI gets the file list, the last commit and the test errors. All of this
   is marked as **untrusted data**.
5. **Act.** The AI asks for tools, one at a time. Each request passes the safety rules.
6. **Check.** The AI asks to run tests. **Code** decides if the fix is accepted:
   tests really ran, all passed, none were removed or skipped, and the change is small.
7. **Report.** Success: a local branch, `fix.patch` and `PULL_REQUEST.md`.
   Otherwise: `REPORT.md` says why it stopped.

## The seven tools
`list_files`, `read_file`, `search`, `replace_in_file`, `run_tests`, `report_concern`,
`give_up`. That is all. There is no way to run commands, use the internet, delete files or
merge code.

## The safety features
- **Guardrails:** tests and secret files are protected; common cheating edits are refused.
- **Live monitor:** a web page shows what it is doing and why.
- **Kill switch:** the red STOP button cancels the AI request and kills running tests.
- **Audit trail:** every step is saved in a linked log that you can replay and check.
- **Warnings:** suspicious text is reported to you (this can miss things).

## The Morning Receipt
A short summary: what was broken, what changed, what was blocked, which warnings appeared,
and what you should do now. It is built by program code from the log, so the AI cannot
invent a nicer story. When the AI gives up or raises a concern, those words are labelled
as its own.

## Which file does what
Start reading in this order:

| Order | File | Read it to understand |
|---|---|---|
| 1 | `src/nightshift/agent.py` | the whole loop |
| 2 | `src/nightshift/tools.py` | what the AI can do |
| 3 | `src/nightshift/policy.py` | what it is not allowed to do |
| 4 | `src/nightshift/sandbox.py` | how tests run safely |
| 5 | `src/nightshift/control.py` | the kill switch |
| 6 | `src/nightshift/audit.py` | the log and its check |
| 7 | `src/nightshift/llm.py` | talking to the AI, retries, backup models |

## Questions judges may ask (learn these)

**Is it just one AI call?**
No. It is a loop: the AI picks a tool, code runs it, the result goes back, and this
repeats until the code accepts a fix or the agent stops.

**How do you know the fix is right?**
Honestly, we know that the tests pass and the checks hold. Passing tests do not prove the
code is right, so a human reviews the pull request. In our own evaluation we also used
hidden tests that the agent never saw.

**What stops the AI from changing the test to pass?**
The code refuses writes to test files. It also refuses common tricks such as ending the
test program early, or copying a large expected number into the code. This is not
complete: clever code could still get around it.

**What if the AI reads an attack hidden in a file?**
It may still be fooled. But it has no tool to send data, run commands or merge, so the
damage is limited. The model's provider still receives what the agent reads.

**What happens if the AI service is down?**
It retries with waiting time, switches to a backup model, and if all fail it stops with an
error. No half-finished pull request is made.

**What happens when you press STOP?**
A STOP file is written. A watcher sees it quickly, closes the model connection, kills the
test container and skips the remaining actions.

**Why Docker?**
Tests run code that the AI edited. Docker runs it with no internet, a read-only project,
limited memory, and without our API key.

**What did you not finish?**
It only supports Python `unittest` projects, it prepares pull requests locally instead of
on GitHub, it was tested only on Windows, and the evaluation projects are small.

**Did you use AI to build it?**
Yes. The code was written during the hackathon with Claude Code as a coding assistant,
which the rules allow. (Be ready to explain any file you are asked about.)
