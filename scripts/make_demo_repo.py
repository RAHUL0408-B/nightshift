"""Create a demo git repo: one good commit, then a commit that introduces a bug.

Usage: python scripts/make_demo_repo.py [destination]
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


def create(destination: Path) -> Path:
    destination = Path(destination)
    if destination.exists():
        raise SystemExit(f"{destination} already exists; choose another folder")
    shutil.copytree(SOURCE, destination, ignore=shutil.ignore_patterns("__pycache__"))
    git(destination, "init", "--quiet", "-b", "main")
    git(destination, "add", ".")
    git(destination, "commit", "--quiet", "-m", "Add shopping cart")
    cart = destination / "cart.py"
    cart.write_bytes(cart.read_bytes().replace(GOOD.encode(), BUG.encode()))
    git(destination, "commit", "--quiet", "-am", "Simplify subtotal")
    return destination


if __name__ == "__main__":
    target = Path(sys.argv[1] if len(sys.argv) > 1 else "runs/demo-repo")
    print(f"Demo repo with a failing test: {create(target)}")
