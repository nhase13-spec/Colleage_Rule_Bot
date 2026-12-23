from __future__ import annotations

import csv
from pathlib import Path
from typing import Iterable

from models import RuleAnswer

Status = str


def write_qa_csv(
    path: Path,
    rows: Iterable[tuple[str, RuleAnswer, Status, str]],
) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(
            [
                "question",
                "answer",
                "pages",
                "quote",
                "status",
                "notes",
            ]
        )
        for question, answer, status, notes in rows:
            w.writerow(
                [
                    question,
                    answer.answer,
                    ";".join(str(p) for p in answer.pages),
                    answer.quote,
                    status,
                    notes,
                ]
            )
    return path