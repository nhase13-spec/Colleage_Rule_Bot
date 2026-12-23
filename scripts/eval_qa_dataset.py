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

    parser = argparse.ArgumentParser()
    parser.add_argument("--mock", action="store_true", default=True)
    parser.add_argument("--keyword", action="store_true", default=True)
    args = parser.parse_args()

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
            use_mock=args.mock,
            use_keyword=args.keyword,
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