"""Create a demo git repo: one good commit, then a commit that introduces a bug.

Usage:
  python scripts/make_demo_repo.py [destination]            healthy commit, then a bug
  python scripts/make_demo_repo.py destination --healthy    no bug yet (to demo `watch`)
  python scripts/make_demo_repo.py destination --break      add the bug as a new commit
  python scripts/make_demo_repo.py destination --slow       slow tests (to demo STOP)
"""

import shutil
import subprocess
import sys
from pathlib import Path

SOURCE = Path(__file__).resolve().parent.parent / "examples" / "shop_cart"
GOOD = 'item["price"] * item["qty"]'
BUG = 'item["price"]'


def git(cwd, *args):
    subprocess.run(["git", "-c", "user.name=Demo", "-c", "user.email=demo@example.invalid",
                    "-c", "core.autocrlf=false", *args], cwd=cwd, check=True,
                   capture_output=True)


SLOW_TEST = ("import time\nimport unittest\n\n\nclass SlowTests(unittest.TestCase):\n"
             "    def test_slow_report(self):\n        time.sleep(25)\n")


def break_repo(destination: Path):
    """The 'someone pushed a bug' moment."""
    cart = Path(destination) / "cart.py"
    data = cart.read_bytes()
    if GOOD.encode() not in data:
        raise SystemExit(f"{destination} already has the bug")
    cart.write_bytes(data.replace(GOOD.encode(), BUG.encode()))
    git(destination, "commit", "--quiet", "-am", "Simplify subtotal")


def create(destination: Path, healthy=False, slow=False) -> Path:
    destination = Path(destination)
    if destination.exists():
        raise SystemExit(f"{destination} already exists; choose another folder")
    shutil.copytree(SOURCE, destination, ignore=shutil.ignore_patterns("__pycache__"))
    if slow:
        (destination / "tests" / "test_slow.py").write_text(SLOW_TEST, encoding="utf-8")
    git(destination, "init", "--quiet", "-b", "main")
    git(destination, "add", ".")
    git(destination, "commit", "--quiet", "-m", "Add shopping cart")
    if not healthy:
        break_repo(destination)
    return destination


def main(argv):
    flags = {a for a in argv if a.startswith("--")}
    paths = [a for a in argv if not a.startswith("--")]
    if flags - {"--healthy", "--break", "--slow"}:
        raise SystemExit(__doc__)
    target = Path(paths[0] if paths else "runs/demo-repo")
    if "--break" in flags:
        break_repo(target)
        print(f"Bug committed in {target}. A running watcher will notice it.")
    else:
        create(target, healthy="--healthy" in flags, slow="--slow" in flags)
        state = "healthy" if "--healthy" in flags else "with a failing test"
        print(f"Demo repo {state}: {target}")


if __name__ == "__main__":
    main(sys.argv[1:])
