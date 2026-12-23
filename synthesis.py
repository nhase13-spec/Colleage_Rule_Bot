"""Turn retrieved chunks into a grounded RuleAnswer (LLM or demo template)."""

from __future__ import annotations

import json
import os

from models import RetrievedChunk, RuleAnswer
from validation import normalize_unknown


class SynthesisError(Exception):
    """LLM returned unusable JSON for a rulebook answer."""


SYSTEM = """You answer questions about a college rulebook using ONLY the provided excerpts.
Rules:
- Quote the page number(s) you used in the pages array.
- Include a short exact quote from the excerpt in quote.
- If the answer is not in the excerpts, set answer exactly to: I don't know
- Do not guess or use outside knowledge.
Return JSON: {"answer": string, "pages": [int], "quote": string}"""

MIN_KEYWORD_SCORE = 0.08


def _pick_quote(text: str, question: str, max_len: int = 220) -> str:
    lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
    if not lines:
        snippet = text.strip()
        return snippet[:max_len]

    q_tokens = set(question.lower().split())
    best = lines[0]
    best_score = -1
    for ln in lines:
        score = sum(1 for w in q_tokens if w in ln.lower())
        if score > best_score:
            best_score = score
            best = ln
    return best[:max_len]


def mock_synthesize(question: str, retrieved: list[RetrievedChunk]) -> RuleAnswer:
    if not retrieved:
        return RuleAnswer(answer="I don't know", question=question, chunks=retrieved)

    top = retrieved[0]
    score = top.score if top.score is not None else 0.25
    if top.distance is not None:
        score = max(score, 1.0 / (1.0 + top.distance))

    if score < MIN_KEYWORD_SCORE:
        return RuleAnswer(answer="I don't know", question=question, chunks=retrieved)

    quote = _pick_quote(top.text, question)
    pages = sorted({c.page for c in retrieved[:2]})
    answer = f"(demo mode) {quote}"
    return RuleAnswer(
        answer=answer,
        pages=pages,
        quote=quote,
        chunks=retrieved,
        question=question,
    )


def _coerce_pages(raw) -> list[int]:
    if not isinstance(raw, list):
        return []
    pages: list[int] = []
    for item in raw:
        if isinstance(item, bool):
            continue
        try:
            pages.append(int(float(item)))
        except (TypeError, ValueError):
            continue
    return pages


def parse_llm_answer_content(content: str) -> tuple[str, list[int], str]:
    try:
        data = json.loads(content or "{}")
    except json.JSONDecodeError as exc:
        raise SynthesisError(f"model reply was not valid JSON ({exc.msg})") from exc

    if not isinstance(data, dict):
        raise SynthesisError("model JSON was not an object")

    answer_text = str(data.get("answer", "")).strip()
    pages = _coerce_pages(data.get("pages"))
    quote = str(data.get("quote") or "").strip()
    if normalize_unknown(answer_text):
        return "I don't know", [], ""
    return answer_text, pages, quote


def llm_synthesize(question: str, retrieved: list[RetrievedChunk]) -> RuleAnswer:
    if not retrieved:
        return RuleAnswer(answer="I don't know", question=question, chunks=retrieved)

    api_key = os.environ.get("OPENAI_API_KEY")
    if not api_key:
        return mock_synthesize(question, retrieved)

    try:
        from openai import OpenAI
    except ImportError as exc:
        raise ImportError("openai package required for live answers") from exc

    base_url = os.environ.get("OPENAI_BASE_URL")
    client = (
        OpenAI(api_key=api_key, base_url=base_url)
        if base_url
        else OpenAI(api_key=api_key)
    )
    model = os.environ.get("RULEBOT_MODEL", "gpt-4o-mini")

    context_block = "\n\n".join(
        f"[Page {c.page}]\n{c.text}" for c in retrieved
    )
    user = f"Question: {question}\n\nExcerpts:\n{context_block}"

    resp = client.chat.completions.create(
        model=model,
        messages=[
            {"role": "system", "content": SYSTEM},
            {"role": "user", "content": user},
        ],
        response_format={"type": "json_object"},
        temperature=0,
    )
    answer_text, pages, quote = parse_llm_answer_content(
        resp.choices[0].message.content or "{}"
    )

    return RuleAnswer(
        answer=answer_text,
        pages=pages,
        quote=quote,
        chunks=retrieved,
        question=question,
    )