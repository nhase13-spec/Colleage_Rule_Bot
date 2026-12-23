"""Split a rulebook PDF into page-tagged chunks for RAG."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path


@dataclass
class Chunk:
    page: int
    text: str


def load_pdf_chunks(pdf_path: Path, max_chars: int = 1200) -> list[Chunk]:
    try:
        from pypdf import PdfReader
    except ImportError as exc:
        raise ImportError(
            "pypdf is required to read PDFs. Install requirements-minimal.txt"
        ) from exc

    reader = PdfReader(str(pdf_path))
    chunks: list[Chunk] = []
    for page_num, page in enumerate(reader.pages, start=1):
        text = (page.extract_text() or "").strip()
        if not text:
            continue
        start = 0
        while start < len(text):
            piece = text[start : start + max_chars]
            chunks.append(Chunk(page=page_num, text=piece))
            start += max_chars
    return chunks