"""Backward-compatible helper used by early UI imports."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from pipeline import process_question


def answer_question(persist_dir: Path, question: str, **kwargs: Any) -> dict[str, Any]:
    result, status, notes = process_question(question, persist_dir=persist_dir, **kwargs)
    payload = result.model_dump()
    payload["status"] = status
    payload["notes"] = notes
    payload["chunks"] = [c.model_dump() for c in result.chunks]
    return payload