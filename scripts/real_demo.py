"""Run the REAL agent on one bug from the bug library. Needs .env and Docker.

Usage: python scripts/real_demo.py <bug id>
"""

import os
import secrets
import sys
import time

from harness import ROOT, build_repo
from cases import CASES, MORE_CASES
from nightshift.cli import main as nightshift


def main(argv):
    bugs = {c["name"]: c for c in CASES + MORE_CASES if c["broken"]
            or c["name"] == "contradicting_tests"}
    if len(argv) != 1 or argv[0] not in bugs:
        raise SystemExit(f"choose one of: {', '.join(bugs)}")
    case = bugs[argv[0]]
    os.chdir(ROOT)  # so that .env and runs/ are found
    stamp = f"{time.strftime('%H%M%S')}-{secrets.token_hex(2)}"
    repo = build_repo(ROOT / "runs" / "demo-repos" / f"{case['name']}-{stamp}",
                      case["good"], case["broken"])
    return nightshift(["run", str(repo)])


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
