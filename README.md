# SiteBat – Chat With Any Website

Paste website URLs, then chat with them (Tamil / English / Tanglish) using RAG: BeautifulSoup → chunks → multilingual embeddings (fastembed) → FAISS → Groq LLM.

## Setup
```bash
cd SiteBat
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r backend/requirements.txt
```
Python 3.10–3.12 recommended.

## Groq API key
1. Sign up at https://console.groq.com and open **API Keys** → **Create API Key**.
2. Edit `.env` and set `GROQ_API_KEY=gsk_...` (never commit this file).
3. Optional: change `GROQ_MODEL` (default `llama-3.3-70b-versatile`).

## Run
```bash
cd backend
uvicorn main:app --reload --port 8000
```
Open http://localhost:8000. The first website you add downloads the embedding model (~220 MB, one time).

## Troubleshooting
- **"GROQ_API_KEY is not set"** – edit `.env` in the project root, restart uvicorn.
- **Groq error 401** – key is invalid; **429** – rate limit, wait a bit; **400/404 model** – set a valid `GROQ_MODEL`.
- **"robots.txt does not allow"** – the site disallows bots; SiteBat respects this.
- **"No readable content"** – the site is JavaScript-rendered or needs login; not supported.
- **faiss install fails** – use Python 3.10–3.12 and upgrade pip (`pip install -U pip`).
- **Model download fails** – check your internet connection and retry.
- Delete `data/` contents to reset all stored websites.
