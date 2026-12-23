import csv
from pathlib import Path

from ground_truth import load_manifest, mock_answer_for_id
from models import RetrievedChunk, RuleAnswer
from pipeline import process_question
from validation import classify_answer, score_against_expectations

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "data" / "qa" / "eval_manifest.csv"


def test_unknown_without_pages_ok():
    ans = RuleAnswer(answer="I don't know", chunks=[])
    status, notes = classify_answer(ans, [])
    assert status == "ok"
    assert notes == ""


def test_citation_must_be_in_retrieved():
    chunks = [RetrievedChunk(page=2, text="formal attire required")]
    ans = RuleAnswer(answer="Wear formal clothes", pages=[99], quote="formal", chunks=chunks)
    status, _ = classify_answer(ans, chunks)
    assert status == "needs_review"


def test_fabricated_quote_needs_review():
    chunks = [RetrievedChunk(page=1, text="Minimum attendance is 75 percent in each subject.")]
    ans = RuleAnswer(
        answer="Attendance must be 90 percent",
        pages=[1],
        quote="made up quote",
        chunks=chunks,
    )
    status, notes = classify_answer(ans, chunks)
    assert status == "needs_review"
    assert "quote" in notes


def test_real_answer_containing_dont_know_is_not_a_refusal():
    from validation import normalize_unknown

    assert normalize_unknown("Students who don't know their roll number must ask the office.") is False
    assert normalize_unknown("If you do not know your exam centre, check the notice board.") is False


def test_refusal_openers_still_detected():
    from validation import normalize_unknown

    for text in [
        "I don't know",
        "I don\u2019t know.",
        "Sorry, I don't know",
        "i dont know",
        "I do not know",
        "I don't know based on the excerpts.",
    ]:
        assert normalize_unknown(text) is True, text


def test_quote_spanning_line_break_is_supported():
    chunks = [
        RetrievedChunk(
            page=1,
            text="Minimum attendance is 75% in each subject to sit\nfor end-semester examinations.",
        )
    ]
    ans = RuleAnswer(
        answer="75% attendance is required.",
        pages=[1],
        quote="Minimum attendance is 75% in each subject to sit for end-semester examinations.",
        chunks=chunks,
    )
    status, notes = classify_answer(ans, chunks)
    assert status == "ok", notes


def test_manifest_mock_labels_score():
    if not MANIFEST.is_file():
        return
    with MANIFEST.open(encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    for row in rows:
        answer = mock_answer_for_id(row["id"], row["question"])
        assert answer is not None, row["id"]
        pages = None
        if (row.get("expected_pages") or "").strip():
            pages = [int(p) for p in row["expected_pages"].split(",")]
        must = (row.get("answer_must_contain") or "").strip() or None
        ok, reason = score_against_expectations(
            answer,
            expected_status=row["expected_status"],
            expected_pages=pages,
            answer_must_contain=must,
        )
        assert ok, f"{row['id']}: {reason}"


def test_pipeline_refuses_unknown_fixture():
    ans, status, _ = process_question(
        "What is the Wi-Fi password?",
        question_id="citation_trap",
        use_mock=True,
        use_keyword=True,
    )
    assert ans.is_unknown()
    assert status == "ok"