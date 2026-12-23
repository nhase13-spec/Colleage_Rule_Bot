# College Rule Bot

Ask questions about a college rulebook PDF. Answers are **grounded** in retrieved pages with **citations**, or **I don't know** when the handbook does not support an answer.

**New here?** → [GETTING-STARTED.md](GETTING-STARTED.md) (clone, demo vs live API, eval).

Aligned with CS Hack Reel 11 blueprint: page-tagged chunks, top-k RAG, refusal on missing context, and a path to score **X of 50** handbook Q&A cases.

## Architecture

```mermaid
flowchart LR
  subgraph inputs["Inputs"]
    pdf["Rulebook PDF"]
  end

  subgraph entry["Entry points"]
    ui["app.py Streamlit"]
    batch["scripts/run_batch_qa.py"]
    cli["cli.py"]
  end

  subgraph core["Core"]
    pipe["pipeline.py"]
    ret["retrieval.py"]
    syn["synthesis.py"]
    val["validation.py"]
  end

  subgraph modes["Retrieval"]
    kw["Keyword + chunks.json"]
    chroma["Chroma embeddings"]
  end

  subgraph llm["Answer"]
    mock["Demo labels / template"]
    api["OpenAI JSON"]
  end

  pdf --> ui
  pdf --> batch
  ui --> pipe
  batch --> pipe
  pipe --> ret
  ret --> kw
  ret --> chroma
  pipe --> syn
  syn --> mock
  syn --> api
  pipe --> val
```

| Step | Module | Role |
|------|--------|------|
| 1 | `ingest.py` | PDF → page-tagged chunks |
| 2 | `retrieval.py` | Top-k chunks (keyword or Chroma) |
| 3 | `synthesis.py` | Chunks → `RuleAnswer` (API or demo) |
| 4 | `validation.py` | `ok` / `needs_review` citation checks |

Demo mode uses `data/qa/labels/*.json` and `data/handbook/chunks.json` — no API or embedding download.

## Setup

```powershell
cd college-rule-bot
python -m venv .venv
.\.venv\Scripts\activate
pip install -r requirements-minimal.txt
copy .env.example .env
python scripts\generate_handbook.py
```

## Run demo (no API)

```powershell
python cli.py eval
python cli.py batch --mock --keyword
python scripts\open_report.py
```

## Streamlit UI

```powershell
pip install streamlit
streamlit run app.py
```

Enable **Demo mode** and **Keyword retrieval** in the sidebar. Use **Run blueprint sample Q&A** for the eight manifest cases.

## Live mode (your rulebook)

1. Place your public handbook at `data/handbook/your_rulebook.pdf` (replace dummy sample locally).
2. `pip install -r requirements.txt`
3. `python scripts/build_index.py data/handbook/your_rulebook.pdf`
4. Set `OPENAI_API_KEY`, turn off demo mode, disable keyword-only retrieval for embedding search.

## Blueprint test cases

| Case | Manifest id | Expected |
|------|-------------|----------|
| Answer on one page | `attendance` | 75% on page 1 |
| Answer spans two pages | `combo` | pages 1 and 4 |
| Not in PDF | `paper_easy` | I don't know |
| Hinglish / typos | `hinglish` | 75% + page 1 |
| Wrong citation | (manual) | eval flags `needs_review` |

Grow `data/qa/eval_manifest.csv` toward **50 questions** (30 normal, 15 tricky, 5 must-refuse) and track pass rate for your resume.

## Tests

```powershell
python scripts\generate_handbook.py
pytest tests\ -v
python cli.py eval
```

## Environment

| Variable | Purpose |
|----------|---------|
| `OPENAI_API_KEY` | Grounded answer LLM |
| `OPENAI_BASE_URL` | Optional compatible gateway |
| `RULEBOT_MODEL` | Default `gpt-4o-mini` |