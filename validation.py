"""Classify answers for review queues and offline eval."""

from __future__ import annotations

import re

from models import RuleAnswer, RetrievedChunk

Status = str  # ok | needs_review | refused

UNKNOWN_RE = re.compile(r"^(sorry[,.!]?\s*)?i\s+(don'?t|do\s+not)\s+know\b")


def _normalize_apostrophes(text: str) -> str:
    return text.replace("\u2019", "'").replace("\u2018", "'")


def normalize_unknown(text: str) -> bool:
    """True only when the answer itself opens with a refusal phrase."""
    t = _normalize_apostrophes((text or "").strip().lower())
    if not t:
        return True
    return bool(UNKNOWN_RE.match(t))


def _collapse_whitespace(text: str) -> str:
    return " ".join((text or "").split()).lower()


def quote_supported_by_context(quote: str, retrieved: list[RetrievedChunk]) -> bool:
    q = _collapse_whitespace(quote)
    if not q:
        return False
    for chunk in retrieved:
        if q in _collapse_whitespace(chunk.text):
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

    if not (answer.quote or "").strip():
        return "needs_review", "missing supporting quote"

    if not quote_supported_by_context(answer.quote, retrieved):
        return "needs_review", "quote not found in retrieved excerpts"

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