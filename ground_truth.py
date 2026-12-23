"""Load labeled mock answers for eval rows (demo mode, no LLM)."""

from __future__ import annotations

import csv
import json
from pathlib import Path

from models import RuleAnswer, RetrievedChunk

ROOT = Path(__file__).resolve().parent
QA_LABELS = ROOT / "data" / "qa" / "labels"
MANIFEST = ROOT / "data" / "qa" / "eval_manifest.csv"


def load_manifest() -> list[dict[str, str]]:
    if not MANIFEST.is_file():
        return []
    with MANIFEST.open(encoding="utf-8") as f:
        return list(csv.DictReader(f))


def label_path(question_id: str) -> Path:
    return QA_LABELS / f"{question_id}.json"


def load_mock_answer(question_id: str) -> RuleAnswer | None:
    path = label_path(question_id)
    if not path.is_file():
        return None
    data = json.loads(path.read_text(encoding="utf-8"))
    chunks = [RetrievedChunk.model_validate(c) for c in data.get("chunks", [])]
    return RuleAnswer(
        answer=data.get("answer", ""),
        pages=[int(p) for p in data.get("pages", [])],
        quote=data.get("quote", ""),
        chunks=chunks,
        question=data.get("question"),
    )


def mock_answer_for_id(question_id: str, question_text: str) -> RuleAnswer | None:
    labeled = load_mock_answer(question_id)
    if labeled is None:
        return None
    labeled.question = question_text
    return labeled