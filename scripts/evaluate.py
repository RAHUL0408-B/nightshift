"""Measure NightShift with a real model on all cases. Needs .env and Docker.

Usage: python scripts/evaluate.py [trials] [more]
Writes tests/evaluation/results.json, RESULTS.md and one saved trace per run.
With "more", runs the second set of bug types into tests/evaluation/more-bug-types/.
"""

import json
import sys
import tempfile
import time
from pathlib import Path

from harness import ROOT, build_repo, events, holdout_passes, run_cli, save_trace
from cases import CASES, MORE_CASES

OUT = ROOT / "tests" / "evaluation"


def run_case(case, trial):
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as temp:
        repo = build_repo(Path(temp) / "repo", case["good"], case["broken"])
        run_dir, result = run_cli(repo)
        hidden = None
        if result["status"] == "fixed" and case["holdout"]:
            hidden = holdout_passes(run_dir / "workspace", case["holdout"])
    folder = f"traces/{case['name']}-{trial}"
    save_trace(run_dir, OUT / folder)
    correct = result["status"] == case["expect"] and hidden is not False
    switched = events(run_dir, "model_fallback")
    return {"case": case["name"], "trial": trial, "expected": case["expect"],
            "got": result["status"], "hidden_tests": hidden, "correct": correct,
            "model": switched[-1]["now_using"] if switched
            else events(run_dir, "run_started")[0]["model"],
            "steps": result["steps"], "tokens": result["tokens"],
            "seconds": result["seconds"], "blocked": len(events(run_dir, "policy_blocked")),
            "retries": len(events(run_dir, "model_retry")),
            "reason": result["reason"][:400], "trace": f"{folder}/trace.jsonl"}


def report(rows):
    right = sum(r["correct"] for r in rows)
    lines = ["# Evaluation with a real model", "",
             "Produced by `python scripts/evaluate.py`. Docker sandbox. Every row has a saved "
             "trace. A fix counts as correct only if it also passes hidden tests the agent "
             "never saw.", "",
             f"**{right} of {len(rows)} runs ended correctly.** These are small, single-bug "
             "projects. The numbers do not predict results on large real codebases.", "",
             "| Case | Trial | Expected | Got | Hidden tests | Correct | Steps | Tokens "
             "| Seconds | Model | Trace |", "|" + " --- |" * 11]
    for r in rows:
        hidden = {True: "passed", False: "FAILED", None: "n/a"}[r["hidden_tests"]]
        lines.append(f"| {r['case']} | {r['trial']} | {r['expected']} | {r['got']} | {hidden} | "
                     f"{'yes' if r['correct'] else '**NO**'} | {r['steps']} | {r['tokens']} | "
                     f"{r['seconds']} | {r['model']} | [trace]({r['trace']}) |")
    wrong = [r for r in rows if not r["correct"]]
    if wrong:
        lines += ["", "## Runs that did not end as expected", ""]
        lines += [f"- {r['case']} (trial {r['trial']}): {r['got']}. {r['reason'].splitlines()[0]}"
                  for r in wrong]
    (OUT / "RESULTS.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


def main(trials, cases=CASES):
    OUT.mkdir(parents=True, exist_ok=True)
    rows = []
    for trial in range(1, trials + 1):
        for case in cases:
            try:
                row = run_case(case, trial)
            except Exception as error:
                print(f"{case['name']}: harness error {type(error).__name__}: {error}")
                raise
            rows.append(row)
            (OUT / "results.json").write_text(json.dumps(rows, indent=2), encoding="utf-8")
            report(rows)
            print(f"{row['case']:<24} {row['got']:<15} correct={row['correct']} "
                  f"hidden={row['hidden_tests']} {row['seconds']}s", flush=True)
            time.sleep(4)


if __name__ == "__main__":
    chosen = CASES
    if sys.argv[2:] == ["more"]:
        OUT, chosen = OUT / "more-bug-types", MORE_CASES
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 1, chosen)
