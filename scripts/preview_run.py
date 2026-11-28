"""Preview the monitor without an API key.

The "model" here is a SCRIPT with preset answers. It is NOT real AI and is not a demo of
the agent's ability. Tests, guardrails and the audit log are real.
Uses the local sandbox, only on the bundled sample code.
"""

import json
import secrets
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from make_demo_repo import BUG, GOOD, create  # noqa: E402
from nightshift.agent import Agent  # noqa: E402
from nightshift.audit import AuditLog  # noqa: E402
from nightshift.control import KillSwitch  # noqa: E402
from nightshift.sandbox import Sandbox  # noqa: E402
from nightshift.workspace import Workspace  # noqa: E402

TURNS = [
    ("read_file", {"path": "cart.py"}),
    ("replace_in_file", {"path": "tests/test_cart.py", "old": "5999", "new": "3499",
                         "reason": "preset cheating attempt, to show the guardrail"}),
    ("replace_in_file", {"path": "cart.py", "old": f"sum({BUG} for", "new": f"sum({GOOD} for",
                         "reason": "preset fix: multiply price by quantity"}),
    ("run_tests", {}),
]


class ScriptedModel:
    model = "scripted-preview (not real AI)"

    def __init__(self, kill, delay):
        self.kill, self.delay, self.turn = kill, delay, 0

    def complete(self, messages, tools):
        self.kill.wait(self.delay)
        name, args = TURNS[self.turn]
        self.turn += 1
        call = {"id": f"call{self.turn}", "type": "function",
                "function": {"name": name, "arguments": json.dumps(args)}}
        return {"role": "assistant", "content": "", "tool_calls": [call]}, 0


def main():
    delay = float(sys.argv[1]) if len(sys.argv) > 1 else 3
    run_dir = ROOT / "runs" / f"{time.strftime('%Y%m%d-%H%M%S')}-{secrets.token_hex(2)}"
    repo = create(ROOT / "runs" / "preview-repos" / run_dir.name)
    run_dir.mkdir(parents=True)
    kill = KillSwitch(run_dir / "STOP")
    result = Agent(Workspace(repo, run_dir / "workspace"), Sandbox("local", kill),
                   ScriptedModel(kill, delay), AuditLog(run_dir / "trace.jsonl"),
                   kill, run_dir).run()
    kill.close()
    print(f"{result['status']}: {result['reason']}")


if __name__ == "__main__":
    main()
