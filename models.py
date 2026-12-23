"""Pydantic models for grounded rulebook answers."""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field, field_validator


class RetrievedChunk(BaseModel):
    page: int
    text: str
    distance: float | None = None
    score: float | None = None

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "RetrievedChunk":
        return cls(
            page=int(data["page"]),
            text=str(data["text"]),
            distance=data.get("distance"),
            score=data.get("score"),
        )


class RuleAnswer(BaseModel):
    answer: str = ""
    pages: list[int] = Field(default_factory=list)
    quote: str = ""
    chunks: list[RetrievedChunk] = Field(default_factory=list)
    question: str | None = None

    @field_validator("pages", mode="before")
    @classmethod
    def coerce_pages(cls, v):
        if v is None:
            return []
        return v

    def is_unknown(self) -> bool:
        text = (self.answer or "").strip().lower()
        if not text:
            return True
        return text == "i don't know" or text.startswith("i don't know")