"""Build Chroma index from a handbook PDF (full install)."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from retrieval import build_chroma_index


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "pdf",
        type=Path,
        nargs="?",
        default=ROOT / "data" / "handbook" / "sample_rulebook.pdf",
    )
    parser.add_argument(
        "--persist",
        type=Path,
        default=ROOT / "storage" / "chroma",
    )
    args = parser.parse_args()
    if not args.pdf.is_file():
        print("PDF missing. Run: python scripts/generate_handbook.py")
        sys.exit(1)
    n = build_chroma_index(args.pdf, args.persist)
    print(f"Indexed {n} chunks → {args.persist}")


if __name__ == "__main__":
    main()