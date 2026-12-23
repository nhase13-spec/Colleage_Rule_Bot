"""Streamlit UI: index rulebook PDF → ask questions with page citations."""

from __future__ import annotations

import os
from pathlib import Path

import streamlit as st

try:
    from dotenv import load_dotenv

    load_dotenv(Path(__file__).resolve().parent / ".env")
except ImportError:
    pass

from csv_export import write_qa_csv
from ground_truth import load_manifest
from ingest import load_pdf_chunks
from paths import PROJECT_ROOT
from pipeline import process_question
from retrieval import build_chroma_index, save_chunks_json

st.set_page_config(page_title="College Rule Bot", layout="wide")

st.title("College Rule Bot")
st.caption(
    "RAG on your college rulebook PDF — answers include **page numbers** and a quote, "
    "or **I don't know** when the handbook has no support."
)

has_key = bool(os.environ.get("OPENAI_API_KEY"))
persist = PROJECT_ROOT / "storage" / "chroma"
pdf_default = PROJECT_ROOT / "data" / "handbook" / "sample_rulebook.pdf"
pdf_path = Path(
    st.sidebar.text_input("Rulebook PDF", value=str(pdf_default.relative_to(PROJECT_ROOT)))
)
if not pdf_path.is_absolute():
    pdf_path = PROJECT_ROOT / pdf_path

demo_mode = st.sidebar.checkbox(
    "Demo mode (fixture answers / no API)",
    value=not has_key,
    help="Uses QA label fixtures when running sample questions; keyword retrieval without embeddings.",
)
keyword_retrieval = st.sidebar.checkbox(
    "Keyword retrieval (no Chroma download)",
    value=demo_mode,
    help="Fast offline search over data/handbook/chunks.json",
)
if not has_key and not demo_mode:
    st.sidebar.warning("Set `OPENAI_API_KEY` or enable demo mode.")

if st.sidebar.button("Build / rebuild index"):
    if not pdf_path.is_file():
        st.sidebar.error("PDF not found. Run: python scripts/generate_handbook.py")
    else:
        with st.spinner("Indexing…"):
            try:
                if keyword_retrieval:
                    chunks = load_pdf_chunks(pdf_path)
                    save_chunks_json(chunks)
                    n = len(chunks)
                else:
                    n = build_chroma_index(pdf_path, persist)
            except Exception as ex:
                st.sidebar.error(str(ex))
                n = 0
        if n:
            st.sidebar.success(f"Indexed {n} chunks.")

manifest = load_manifest()
sample_questions = {row["id"]: row["question"] for row in manifest}

if sample_questions and st.sidebar.button("Run blueprint sample Q&A"):
    st.session_state.qa_results = []
    for qid, qtext in sample_questions.items():
        answer, status, notes = process_question(
            qtext,
            question_id=qid,
            persist_dir=persist,
            use_mock=demo_mode,
            use_keyword=keyword_retrieval,
        )
        st.session_state.qa_results.append(
            {"id": qid, "question": qtext, "answer": answer, "status": status, "notes": notes}
        )

if "qa_results" not in st.session_state:
    st.session_state.qa_results = []

question = st.text_input(
    "Your question",
    placeholder="What is the minimum attendance requirement?",
)
if question and st.button("Ask", type="primary"):
    with st.spinner("Searching handbook…"):
        answer, status, notes = process_question(
            question,
            persist_dir=persist,
            use_mock=demo_mode,
            use_keyword=keyword_retrieval,
        )
    st.session_state.last = {
        "question": question,
        "answer": answer,
        "status": status,
        "notes": notes,
    }

if st.session_state.get("last"):
    row = st.session_state.last
    st.markdown("### Answer")
    st.write(row["answer"].answer)
    col1, col2 = st.columns(2)
    with col1:
        st.metric("Status", row["status"])
    with col2:
        pages = row["answer"].pages
        st.markdown(f"**Pages cited:** {', '.join(str(p) for p in pages) or '—'}")
    if row["notes"]:
        st.caption(row["notes"])
    if row["answer"].quote:
        st.markdown("**Supporting line**")
        st.code(row["answer"].quote)
    with st.expander("Retrieved chunks"):
        st.json([c.model_dump() for c in row["answer"].chunks])

if st.session_state.qa_results:
    ok = sum(1 for r in st.session_state.qa_results if r["status"] == "ok")
    st.markdown("### Sample batch")
    st.caption(f"{ok}/{len(st.session_state.qa_results)} classified ok (citation checks).")
    for r in st.session_state.qa_results:
        with st.expander(f"{r['id']} — {r['status']}"):
            st.write(r["question"])
            st.write(r["answer"].answer)
            st.write("Pages:", r["answer"].pages)
    out_csv = Path("output/qa_results.csv")
    if st.button("Export batch CSV"):
        rows = [(r["question"], r["answer"], r["status"], r["notes"]) for r in st.session_state.qa_results]
        write_qa_csv(out_csv, rows)
        st.success(f"Saved {out_csv.resolve()}")

with st.expander("How grounding works"):
    st.markdown(
        """
        - Retrieval keeps **page metadata** on every chunk (Chroma or keyword demo index).
        - The LLM must answer **only** from retrieved excerpts; otherwise say **I don't know**.
        - **needs_review** flags missing citations or page numbers not present in retrieved context.

        Blueprint eval: run `python cli.py eval` after `python scripts/generate_handbook.py`.
        Resume line: *Built a RAG rulebook assistant with page citations; [X] of [50] QA cases passed.*
        """
    )