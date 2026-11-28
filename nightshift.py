"""Entry point: python nightshift.py <command>. No installation needed."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "src"))

from nightshift.cli import main  # noqa: E402

if __name__ == "__main__":
    sys.exit(main())
