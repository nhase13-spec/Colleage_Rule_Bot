"""Deprecated — use scripts/generate_handbook.py instead."""

from pathlib import Path
import subprocess
import sys


def main():
    root = Path(__file__).resolve().parents[1]
    script = root / "scripts" / "generate_handbook.py"
    subprocess.check_call([sys.executable, str(script)])


if __name__ == "__main__":
    main()