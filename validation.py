"""Classify answers for review queues and offline eval."""

from __future__ import annotations

import re

from models import RuleAnswer, RetrievedChunk

Status = str  # ok | needs_review | refused


def normalize_unknown(text: str) -> bool:
    t = (text or "").strip().lower()
    if not t:
        return True
    if t == "i don't know":
        return True
    if t.startswith("i don't know"):
        return True
    if re.match(r"^i do not know", t):
        return True
    return False


def classify_answer(answer: RuleAnswer, retrieved: list[RetrievedChunk]) -> tuple[Status, str]:
    if normalize_unknown(answer.answer):
        if answer.pages:
            return "needs_review", "said unknown but cited page numbers"
        return "ok", ""

    ret_pages = {c.page for c in retrieved}
    if not answer.pages:
        return "needs_review", "no page citation"

    cited = set(answer.pages)
    if ret_pages and not cited.issubset(ret_pages):
        bad = sorted(cited - ret_pages)
        return "needs_review", f"cited page(s) {bad} not in retrieved context"

    if not (answer.quote or "").strip() and not normalize_unknown(answer.answer):
        return "needs_review", "missing supporting quote"

    return "ok", ""


def score_against_expectations(
    answer: RuleAnswer,
    *,
    expected_status: str,
    expected_pages: list[int] | None = None,
    answer_must_contain: str | None = None,
) -> tuple[bool, str]:
    """Used by eval scripts / pytest (manifest-driven)."""
    status, notes = classify_answer(answer, answer.chunks)
    exp = expected_status.strip().lower()

    if exp == "unknown":
        if not answer.is_unknown():
            return False, f"expected I don't know, got: {answer.answer[:80]}"
        return True, ""

    if answer.is_unknown():
        return False, "expected an answer but got I don't know"

    if exp == "needs_review" and status != "needs_review":
        return False, f"expected needs_review classification, got {status}"

    if answer_must_contain:
        needle = answer_must_contain.lower()
        hay = f"{answer.answer} {answer.quote}".lower()
        if needle not in hay:
            return False, f"missing expected phrase: {answer_must_contain}"

    if expected_pages is not None:
        if sorted(answer.pages) != sorted(expected_pages):
            return False, f"pages {answer.pages} != expected {expected_pages}"

    if exp == "ok" and status != "ok":
        return False, notes or status

    return True, ""