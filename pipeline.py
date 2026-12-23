"""Single entry: question → retrieval → answer → status."""

from __future__ import annotations

import os
from pathlib import Path

from ground_truth import mock_answer_for_id
from models import RuleAnswer, RetrievedChunk
from paths import PROJECT_ROOT
from retrieval import retrieve
from synthesis import SynthesisError, llm_synthesize, mock_synthesize
from validation import classify_answer

Status = str


def process_question(
    question: str,
    *,
    question_id: str | None = None,
    persist_dir: Path | None = None,
    use_mock: bool | None = None,
    use_keyword: bool | None = None,
    k: int = 5,
) -> tuple[RuleAnswer, Status, str]:
    persist = persist_dir or (PROJECT_ROOT / "storage" / "chroma")
    if use_mock is None:
        use_mock = not bool(os.environ.get("OPENAI_API_KEY"))
    if use_keyword is None:
        use_keyword = use_mock

    contexts: list[RetrievedChunk] = retrieve(
        question,
        persist_dir=persist,
        k=k,
        use_keyword=use_keyword,
    )

    if use_mock and question_id:
        labeled = mock_answer_for_id(question_id, question)
        if labeled is not None:
            answer = labeled
            status, notes = classify_answer(answer, answer.chunks or contexts)
            return answer, status, notes

    try:
        if use_mock:
            answer = mock_synthesize(question, contexts)
        else:
            answer = llm_synthesize(question, contexts)
    except SynthesisError as exc:
        fallback = RuleAnswer(answer="", question=question, chunks=contexts)
        return fallback, "needs_review", f"synthesis failed: {exc}"

    status, notes = classify_answer(answer, contexts)
    return answer, status, notes