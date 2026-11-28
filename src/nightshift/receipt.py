"""The Morning Receipt: a plain-language summary built by code from the audit log.

The model writes none of it. The only model text shown is its stated reason for stopping,
which is labelled as the agent's own words.
"""

HEADLINES = {
    "fixed": ("good", "Fixed. A pull request is ready for you to review.",
              "Read the code change below. Merge it only if you agree with it."),
    "gave_up": ("warn", "Stopped without a fix. A human needs to look.",
                "Read the reason below, then fix it yourself or clarify the tests."),
    "flaky": ("warn", "The failure did not repeat. No code was changed.",
              "Check for a test that depends on time, order or the network."),
    "nothing_to_fix": ("good", "All tests already pass. Nothing to do.", "No action needed."),
    "killed": ("bad", "You stopped the agent. No pull request was made.",
               "Start a new run when you are ready."),
    "error": ("bad", "The run could not continue because of an error.",
              "Read the reason below. If the model was busy, try again or change model."),
}


def receipt(records: list, chain_ok: bool) -> dict:
    def of(event):
        return [r["data"] for r in records if r["event"] == event]

    end = (of("run_finished") or [None])[-1]
    if end:
        tone, headline, next_step = HEADLINES.get(end["status"], HEADLINES["error"])
    else:
        tone, headline, next_step = ("warn", "The agent has not finished yet.",
                                     "Watch the steps, or press STOP at any time.")

    points = []
    tests = of("tests_finished")
    if tests:
        first = tests[0]
        points.append(f"Before: {len(first['failing'])} test problem(s) out of "
                      f"{first['ran']} tests." if not first["passed"]
                      else f"Before: all {first['ran']} tests passed.")
        checks = [t for t in tests if t["purpose"] == "verify"]
        if checks:
            last = checks[-1]
            points.append(f"Last check: {last['ran']} tests ran and "
                          + ("passed." if last["passed"] else "did not pass."))
    edited = sorted({c["args"].get("path", "?") for c, ok in _edits(records) if ok})
    points.append("Files edited: " + (", ".join(edited) if edited else "none") + ".")
    blocked = of("policy_blocked")
    points.append(f"Risky actions blocked by code: {len(blocked)}.")
    points += [f"Blocked: {b['why']}" for b in blocked]
    retries = len(of("model_retry"))
    if retries:
        points.append(f"The model service failed and was retried {retries} time(s).")
    warnings = of("warning_raised")
    if warnings:
        points.append(f"Warnings for you: {len(warnings)}.")
        points += [f"Warning ({w['source']}): {w['text']}" for w in warnings]
    for switch in of("model_fallback"):
        points.append(f"Switched to backup model {switch['now_using']}.")
    if end:
        points.append(f"Used {end['steps']} model step(s), {end['tokens']} tokens, "
                      f"{end['seconds']} seconds.")
    points.append("Audit log check: " + ("no changed or reordered lines found." if chain_ok
                                         else "FAILED, the log was altered."))

    reason = ""
    if end:
        label = "Agent's own words" if end["status"] == "gave_up" else "Reason"
        reason = f"{label}: {end['reason']}"
    return {"tone": tone, "headline": headline, "points": points,
            "reason": reason, "next_step": next_step}


def _edits(records):
    """Pair each edit request with whether it actually happened."""
    pending = None
    for record in records:
        event, data = record["event"], record["data"]
        if event == "tool_call" and data.get("tool") == "replace_in_file":
            pending = data
        elif pending and event in ("tool_result", "policy_blocked", "tool_error"):
            yield pending, event == "tool_result"
            pending = None
