"""Build dummy handbook PDF, chunks.json, and QA label fixtures (no API)."""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TXT = ROOT / "data" / "handbook" / "sample_rulebook.txt"
PDF = ROOT / "data" / "handbook" / "sample_rulebook.pdf"
CHUNKS = ROOT / "data" / "handbook" / "chunks.json"
LABELS = ROOT / "data" / "qa" / "labels"


def parse_pages(txt: str) -> list[tuple[int, str]]:
    pages: list[tuple[int, str]] = []
    current_page = 1
    buf: list[str] = []
    for line in txt.splitlines():
        if line.startswith("---PAGE") and line.endswith("---"):
            if buf:
                pages.append((current_page, "\n".join(buf).strip()))
                buf = []
            import re

            m = re.search(r"(\d+)", line)
            if m:
                current_page = int(m.group(1))
            else:
                current_page += 1
            continue
        buf.append(line)
    if buf:
        pages.append((current_page, "\n".join(buf).strip()))
    return pages


def write_pdf(pages: list[tuple[int, str]], out: Path) -> None:
    from reportlab.lib.pagesizes import letter
    from reportlab.pdfgen import canvas

    out.parent.mkdir(parents=True, exist_ok=True)
    c = canvas.Canvas(str(out), pagesize=letter)
    width, height = letter
    for page_num, body in pages:
        y = height - 72
        c.setFont("Helvetica-Bold", 11)
        c.drawString(72, y, f"Page {page_num} — College of Example Handbook (DUMMY)")
        y -= 28
        c.setFont("Helvetica", 10)
        for line in body.splitlines():
            c.drawString(72, y, line[:95])
            y -= 14
            if y < 72:
                c.showPage()
                y = height - 72
        c.showPage()
    c.save()


def write_chunks(pages: list[tuple[int, str]], out: Path, max_chars: int = 900) -> list[dict]:
    rows: list[dict] = []
    for page_num, body in pages:
        start = 0
        while start < len(body):
            piece = body[start : start + max_chars]
            rows.append({"page": page_num, "text": piece})
            start += max_chars
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(rows, indent=2), encoding="utf-8")
    return rows


def line_containing(body: str, needle: str) -> str:
    needle_l = needle.lower()
    for line in body.splitlines():
        stripped = line.strip()
        if stripped and needle_l in stripped.lower():
            return stripped
    raise ValueError(f"No line containing {needle!r} in page body")


def write_qa_labels(pages: list[tuple[int, str]]) -> None:
    LABELS.mkdir(parents=True, exist_ok=True)
    page_text = {p: t for p, t in pages}

    fixtures = {
        "attendance": {
            "question": "What is the minimum attendance requirement?",
            "answer": "Minimum attendance is 75% in each subject.",
            "pages": [1],
            "quote": line_containing(page_text[1], "75%"),
            "chunks": [{"page": 1, "text": page_text[1], "score": 0.42}],
        },
        "fees": {
            "question": "When must tuition fees be paid?",
            "answer": "Tuition fees must be paid before the add/drop deadline.",
            "pages": [4],
            "quote": line_containing(page_text[4], "add/drop"),
            "chunks": [{"page": 4, "text": page_text[4], "score": 0.38}],
        },
        "backlog": {
            "question": "How many backlog subjects are allowed?",
            "answer": "At most three backlog subjects may be carried forward.",
            "pages": [3],
            "quote": line_containing(page_text[3], "three backlog"),
            "chunks": [{"page": 3, "text": page_text[3], "score": 0.35}],
        },
        "convocation": {
            "question": "What is the dress code for convocation?",
            "answer": "Students must wear formal attire for convocation.",
            "pages": [2],
            "quote": line_containing(page_text[2], "formal attire"),
            "chunks": [{"page": 2, "text": page_text[2], "score": 0.33}],
        },
        "combo": {
            "question": "What are the attendance and fee deadlines?",
            "answer": "75% attendance is required; fees are due before the add/drop deadline.",
            "pages": [1, 4],
            "quote": line_containing(page_text[1], "75%"),
            "chunks": [
                {"page": 1, "text": page_text[1], "score": 0.3},
                {"page": 4, "text": page_text[4], "score": 0.28},
            ],
        },
        "paper_easy": {
            "question": "Will the end-semester paper be easy?",
            "answer": "I don't know",
            "pages": [],
            "quote": "",
            "chunks": [],
        },
        "hinglish": {
            "question": "Attendance kitni percent chahiye?",
            "answer": "75% attendance is required in each subject.",
            "pages": [1],
            "quote": line_containing(page_text[1], "75%"),
            "chunks": [{"page": 1, "text": page_text[1], "score": 0.25}],
        },
        "citation_trap": {
            "question": "What is the Wi-Fi password for hostels?",
            "answer": "I don't know",
            "pages": [],
            "quote": "",
            "chunks": [],
        },
    }

    for qid, payload in fixtures.items():
        (LABELS / f"{qid}.json").write_text(
            json.dumps(payload, indent=2), encoding="utf-8"
        )


def main():
    txt = TXT.read_text(encoding="utf-8")
    pages = parse_pages(txt)
    try:
        write_pdf(pages, PDF)
        print("Wrote", PDF)
    except ImportError:
        print("Skip PDF (install reportlab). Chunks + labels still written.")

    write_chunks(pages, CHUNKS)
    write_qa_labels(pages)
    print("Wrote", CHUNKS, "and QA labels in", LABELS)


if __name__ == "__main__":
    main()