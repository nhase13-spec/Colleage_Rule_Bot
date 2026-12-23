"""
College Rule Bot CLI (no Streamlit).

  python cli.py batch --mock
  python cli.py ask "What is the attendance rule?" --mock
  python cli.py eval
  python cli.py build-index
"""

from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent

try:
    from dotenv import load_dotenv

    load_dotenv(ROOT / ".env")
except ImportError:
    pass


def main():
    parser = argparse.ArgumentParser(description="College Rule Bot CLI")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_batch = sub.add_parser("batch", help="Run eval_manifest.csv → CSV")
    p_batch.add_argument("--mock", action="store_true")
    p_batch.add_argument("--keyword", action="store_true")
    p_batch.add_argument("--out", type=Path, default=ROOT / "output" / "qa_results.csv")

    p_ask = sub.add_parser("ask", help="Single question")
    p_ask.add_argument("question")
    p_ask.add_argument("--mock", action="store_true")
    p_ask.add_argument("--keyword", action="store_true")

    p_eval = sub.add_parser("eval", help="Score manifest expectations")
    p_eval.add_argument("--mock", dest="mock", action="store_true")
    p_eval.add_argument("--no-mock", dest="mock", action="store_false")
    p_eval.add_argument("--keyword", dest="keyword", action="store_true")
    p_eval.add_argument("--no-keyword", dest="keyword", action="store_false")
    p_eval.set_defaults(mock=None, keyword=None)
    sub.add_parser("build-index", help="Chroma index from sample PDF")
    sub.add_parser("generate-handbook", help="Dummy PDF + chunks + QA labels")

    args = parser.parse_args()

    if args.cmd == "batch":
        cmd = [sys.executable, str(ROOT / "scripts" / "run_batch_qa.py"), "--out", str(args.out)]
        if args.mock:
            cmd.append("--mock")
        if args.keyword:
            cmd.append("--keyword")
        sys.exit(subprocess.call(cmd))

    if args.cmd == "ask":
        sys.path.insert(0, str(ROOT))
        from pipeline import process_question

        answer, status, notes = process_question(
            args.question,
            use_mock=args.mock or None,
            use_keyword=args.keyword or args.mock or None,
        )
        print("status:", status)
        print("notes:", notes)
        print(answer.model_dump_json(indent=2))

    if args.cmd == "eval":
        cmd = [sys.executable, str(ROOT / "scripts" / "eval_qa_dataset.py")]
        if args.mock is True:
            cmd.append("--mock")
        elif args.mock is False:
            cmd.append("--no-mock")
        if args.keyword is True:
            cmd.append("--keyword")
        elif args.keyword is False:
            cmd.append("--no-keyword")
        sys.exit(subprocess.call(cmd))

    if args.cmd == "build-index":
        sys.exit(subprocess.call([sys.executable, str(ROOT / "scripts" / "build_index.py")]))

    if args.cmd == "generate-handbook":
        sys.exit(subprocess.call([sys.executable, str(ROOT / "scripts" / "generate_handbook.py")]))


if __name__ == "__main__":
    main()