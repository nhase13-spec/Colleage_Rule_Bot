# When `pip install` fails (Error 10054 / PyPI blocked)

## Option A — Minimal install (demo only)

```powershell
cd path\to\college-rule-bot
.\.venv\Scripts\activate
pip install -r requirements-minimal.txt
python scripts\generate_handbook.py
python cli.py eval
```

No Streamlit, Chroma, or OpenAI required.

## Option B — Retry pip with longer timeout

```powershell
python -m pip install --upgrade pip
pip install --default-timeout=120 -r requirements-minimal.txt
```

## Option C — Trusted hosts (corporate SSL inspectors)

```powershell
pip install --trusted-host pypi.org --trusted-host files.pythonhosted.org -r requirements-minimal.txt
```

## Option D — Different network

Phone hotspot or home network, then install `requirements.txt` for the full RAG stack.

## Heavy packages

`chromadb` and `sentence-transformers` download large models. Use **keyword retrieval** (`--keyword` / sidebar checkbox) until you are on a stable connection.