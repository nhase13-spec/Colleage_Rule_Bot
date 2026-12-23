"""
Run all questions in data/qa/eval_manifest.csv → CSV + JSON report.

  python scripts/run_batch_qa.py --mock
  python scripts/run_batch_qa.py --keyword
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

try:
    from dotenv import load_dotenv

    load_dotenv(ROOT / ".env")
except ImportError:
    pass

from csv_export import write_qa_csv
from ground_truth import load_manifest
from pipeline import process_question


def parse_pages(cell: str) -> list[int] | None:
    cell = (cell or "").strip()
    if not cell:
        return None
    return [int(p.strip()) for p in cell.split(",") if p.strip().isdigit()]


def main():
    parser = argparse.ArgumentParser(description="Batch Q&A over rulebook manifest")
    parser.add_argument(
        "--out",
        type=Path,
        default=ROOT / "output" / "qa_results.csv",
    )
    parser.add_argument(
        "--report",
        type=Path,
        default=ROOT / "output" / "batch_report.json",
    )
    parser.add_argument("--mock", action="store_true", help="Use demo LLM + label fixtures")
    parser.add_argument(
        "--keyword",
        action="store_true",
        help="Keyword retrieval (no Chroma embed download)",
    )
    parser.add_argument(
        "--persist",
        type=Path,
        default=ROOT / "storage" / "chroma",
    )
    args = parser.parse_args()

    rows_manifest = load_manifest()
    if not rows_manifest:
        print("Missing data/qa/eval_manifest.csv — run scripts/generate_handbook.py")
        sys.exit(1)

    out_rows = []
    report = []
    for row in rows_manifest:
        qid = row["id"]
        question = row["question"]
        answer, status, notes = process_question(
            question,
            question_id=qid,
            persist_dir=args.persist,
            use_mock=args.mock or None,
            use_keyword=args.keyword or args.mock or None,
        )
        out_rows.append((question, answer, status, notes))
        report.append(
            {
                "id": qid,
                "question": question,
                "status": status,
                "notes": notes,
                "answer": answer.answer,
                "pages": answer.pages,
                "expected_status": row.get("expected_status"),
                "expected_pages": parse_pages(row.get("expected_pages", "")),
            }
        )
        print(f"{qid}: {status} — {answer.answer[:70]}")

    write_qa_csv(args.out, out_rows)
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(json.dumps(report, indent=2), encoding="utf-8")

    ok = sum(1 for r in report if r["status"] == "ok")
    print(f"\nClassification: {ok}/{len(report)} ok → {args.out}")


if __name__ == "__main__":
    main()