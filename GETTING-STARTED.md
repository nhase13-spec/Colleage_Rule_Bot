# Getting started (external users)

Anyone can run **College Rule Bot** on Windows, macOS, or Linux. You need **Python 3.11+**.

## What you get

- **Demo mode** — eight blueprint Q&A cases with page citations using built-in labels (no OpenAI, no Chroma download).
- **Live mode** — your rulebook PDF + embeddings + LLM (`OPENAI_API_KEY` or compatible).
- **Outputs** — `output/qa_results.csv`, `batch_report.json`, optional `report.html`.

## 1. Get the code

Copy or clone the `college-rule-bot` folder.

## 2. Virtual environment

**Windows (PowerShell):**

```powershell
cd path\to\college-rule-bot
python -m venv .venv
.\.venv\Scripts\activate
```

**macOS / Linux:**

```bash
cd path/to/college-rule-bot
python3 -m venv .venv
source .venv/bin/activate
```

## 3. Install dependencies

**Minimal (recommended first try):**

```bash
pip install -r requirements-minimal.txt
```

**Full (Streamlit + Chroma + live LLM):**

```bash
pip install -r requirements.txt
```

If `pip` fails, see [INSTALL-NETWORK.md](INSTALL-NETWORK.md).

## 4. Generate dummy handbook

```bash
python scripts/generate_handbook.py
```

Creates `data/handbook/sample_rulebook.pdf`, `chunks.json`, and QA labels.

## 5. Run without paying for AI

**Eval (should pass 8/8):**

```bash
python cli.py eval
```

**Batch + HTML report:**

```bash
python cli.py batch --mock --keyword
python scripts/open_report.py
```

**Single question:**

```bash
python cli.py ask "What is the minimum attendance requirement?" --mock --keyword
```

## 6. Web UI

```bash
pip install streamlit
streamlit run app.py
```

Sidebar: enable demo + keyword retrieval → **Run blueprint sample Q&A**.

## 7. Your college PDF

1. Add `data/handbook/your_rulebook.pdf` (public handbook only; do not commit private docs unless intended).
2. `pip install -r requirements.txt`
3. `python cli.py build-index` (or point UI **Build index** at your file).
4. Set `.env` with `OPENAI_API_KEY`, disable demo mode.

## 8. Verify install

```bash
pytest tests/ -v
python cli.py eval
```

## Quick reference

| I want to… | Command |
|------------|---------|
| Try demo, no API | `python cli.py eval` |
| Web UI | `streamlit run app.py` |
| Live answers | Set `OPENAI_API_KEY`, build Chroma index |
| Regenerate dummy handbook | `python scripts/generate_handbook.py` |
| Network / pip issues | [INSTALL-NETWORK.md](INSTALL-NETWORK.md) |