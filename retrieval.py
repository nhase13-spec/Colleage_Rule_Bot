"""Retrieve rulebook chunks (keyword demo index or Chroma embeddings)."""

from __future__ import annotations

import json
import math
import re
from pathlib import Path

from ingest import Chunk, load_pdf_chunks
from models import RetrievedChunk
from paths import PROJECT_ROOT

COLLECTION_NAME = "rulebook"
CHUNKS_JSON = PROJECT_ROOT / "data" / "handbook" / "chunks.json"
TOKEN_RE = re.compile(r"[a-z0-9]+", re.IGNORECASE)


def _tokenize(text: str) -> set[str]:
    return {t.lower() for t in TOKEN_RE.findall(text) if len(t) > 1}


def load_chunks_json(path: Path = CHUNKS_JSON) -> list[Chunk]:
    if not path.is_file():
        return []
    raw = json.loads(path.read_text(encoding="utf-8"))
    return [Chunk(page=int(row["page"]), text=str(row["text"])) for row in raw]


def save_chunks_json(chunks: list[Chunk], path: Path = CHUNKS_JSON) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = [{"page": c.page, "text": c.text} for c in chunks]
    path.write_text(json.dumps(payload, indent=2), encoding="utf-8")


def keyword_retrieve(chunks: list[Chunk], question: str, k: int = 5) -> list[RetrievedChunk]:
    q_tokens = _tokenize(question)
    if not q_tokens or not chunks:
        return []

    scored: list[tuple[float, Chunk]] = []
    for c in chunks:
        doc_tokens = _tokenize(c.text)
        if not doc_tokens:
            continue
        overlap = len(q_tokens & doc_tokens)
        if overlap == 0:
            continue
        score = overlap / math.sqrt(len(q_tokens) * len(doc_tokens))
        scored.append((score, c))

    scored.sort(key=lambda x: x[0], reverse=True)
    out: list[RetrievedChunk] = []
    for score, c in scored[:k]:
        out.append(RetrievedChunk(page=c.page, text=c.text, score=round(score, 4)))
    return out


def build_chroma_index(pdf_path: Path, persist_dir: Path) -> int:
    import chromadb
    from chromadb.utils.embedding_functions import SentenceTransformerEmbeddingFunction

    chunks = load_pdf_chunks(pdf_path)
    if not chunks:
        raise ValueError("No text extracted from PDF. Try a text-based PDF.")

    persist_dir.mkdir(parents=True, exist_ok=True)
    client = chromadb.PersistentClient(path=str(persist_dir))
    ef = SentenceTransformerEmbeddingFunction(model_name="all-MiniLM-L6-v2")

    try:
        client.delete_collection(COLLECTION_NAME)
    except Exception:
        pass

    col = client.get_or_create_collection(name=COLLECTION_NAME, embedding_function=ef)
    ids = [f"p{c.page}-{i}" for i, c in enumerate(chunks)]
    documents = [c.text for c in chunks]
    metadatas = [{"page": c.page} for c in chunks]
    col.add(ids=ids, documents=documents, metadatas=metadatas)
    save_chunks_json(chunks)
    return len(chunks)


def chroma_retrieve(persist_dir: Path, question: str, k: int = 5) -> list[RetrievedChunk]:
    import chromadb
    from chromadb.utils.embedding_functions import SentenceTransformerEmbeddingFunction

    client = chromadb.PersistentClient(path=str(persist_dir))
    ef = SentenceTransformerEmbeddingFunction(model_name="all-MiniLM-L6-v2")
    col = client.get_or_create_collection(name=COLLECTION_NAME, embedding_function=ef)
    if col.count() == 0:
        return []

    result = col.query(query_texts=[question], n_results=min(k, col.count()))
    out: list[RetrievedChunk] = []
    for doc, meta, dist in zip(
        result["documents"][0],
        result["metadatas"][0],
        result["distances"][0],
    ):
        out.append(
            RetrievedChunk(page=int(meta["page"]), text=doc, distance=float(dist))
        )
    return out


def retrieve(
    question: str,
    *,
    persist_dir: Path,
    k: int = 5,
    use_keyword: bool = False,
) -> list[RetrievedChunk]:
    if use_keyword:
        chunks = load_chunks_json()
        if not chunks and persist_dir.is_dir():
            chunks = load_chunks_json()
        return keyword_retrieve(chunks, question, k=k)

    try:
        hits = chroma_retrieve(persist_dir, question, k=k)
        if hits:
            return hits
    except Exception:
        pass

    chunks = load_chunks_json()
    return keyword_retrieve(chunks, question, k=k)