"""Score manifest expectations (demo labels or live answers)."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from ground_truth import load_manifest
from pipeline import process_question
from validation import score_against_expectations


def parse_pages(cell: str) -> list[int] | None:
    cell = (cell or "").strip()
    if not cell:
        return None
    return [int(p.strip()) for p in cell.split(",") if p.strip().isdigit()]


def main():
    import argparse
    import os

    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--mock",
        dest="mock",
        action="store_true",
        help="Use demo / label fixtures (default: on when OPENAI_API_KEY unset)",
    )
    parser.add_argument("--no-mock", dest="mock", action="store_false")
    parser.add_argument(
        "--keyword",
        dest="keyword",
        action="store_true",
        help="Keyword retrieval over chunks.json (default: follows --mock)",
    )
    parser.add_argument("--no-keyword", dest="keyword", action="store_false")
    parser.set_defaults(mock=None, keyword=None)
    args = parser.parse_args()

    use_mock = args.mock
    if use_mock is None:
        use_mock = not bool(os.environ.get("OPENAI_API_KEY"))
    use_keyword = args.keyword
    if use_keyword is None:
        use_keyword = use_mock

    if use_mock is False and not os.environ.get("OPENAI_API_KEY"):
        print(
            "WARNING: Live mode (--no-mock) but OPENAI_API_KEY is not set; "
            "answers fall back to the demo template, not an LLM.",
            file=sys.stderr,
        )

    rows = load_manifest()
    if not rows:
        print("Run: python scripts/generate_handbook.py")
        sys.exit(1)

    passed = 0
    for row in rows:
        qid = row["id"]
        answer, status, notes = process_question(
            row["question"],
            question_id=qid,
            use_mock=use_mock,
            use_keyword=use_keyword,
        )
        expected_pages = parse_pages(row.get("expected_pages", ""))
        must = (row.get("answer_must_contain") or "").strip() or None
        ok, reason = score_against_expectations(
            answer,
            expected_status=row["expected_status"],
            expected_pages=expected_pages,
            answer_must_contain=must,
        )
        passed += int(ok)
        mark = "OK" if ok else "FAIL"
        detail = reason or notes or status
        print(f"{mark}  {qid}: {detail}")

    print(f"\n{passed}/{len(rows)} manifest rows passed.")
    if passed < len(rows):
        sys.exit(1)


if __name__ == "__main__":
    main()