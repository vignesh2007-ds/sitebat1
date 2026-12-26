from pathlib import Path
from typing import List, Optional
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
load_dotenv(ROOT / ".env")

from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
import rag
from embeddings import embed
from processor import chunk_text, clean_text
from scraper import ScrapeError, scrape, validate_url
from vector_store import store

app = FastAPI(title="SiteBat")


class AddReq(BaseModel):
    url: str


class ChatReq(BaseModel):
    question: str
    history: List[dict] = []
    website_ids: Optional[List[str]] = None


class SumReq(BaseModel):
    website_ids: Optional[List[str]] = None


@app.get("/health")
def health():
    return {"status": "ok", "websites": len(store.sites)}


@app.get("/websites")
def websites():
    return store.list()


@app.post("/add-website")
def add_website(req: AddReq):
    try:
        url = validate_url(req.url)
        if store.find_url(url):
            raise HTTPException(409, "This website has already been added.")
        url, title, text = scrape(url)
        text = clean_text(text)
        chunks = chunk_text(text)
        vecs = embed(chunks)
    except ScrapeError as e:
        raise HTTPException(400, str(e))
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, f"Processing failed: {e}")
    return store.add(url, title, text, chunks, vecs)


@app.post("/chat")
def chat(req: ChatReq):
    if not req.question.strip():
        raise HTTPException(400, "Question is empty.")
    try:
        return rag.answer(req.question.strip(), req.history, req.website_ids)
    except RuntimeError as e:
        raise HTTPException(502, str(e))


@app.post("/summarize")
def summarize(req: SumReq):
    try:
        return rag.summarize(req.website_ids)
    except ValueError as e:
        raise HTTPException(400, str(e))
    except RuntimeError as e:
        raise HTTPException(502, str(e))


@app.delete("/website/{website_id}")
def delete_website(website_id: str):
    if not store.remove(website_id):
        raise HTTPException(404, "Website not found.")
    return {"deleted": website_id}


app.mount("/", StaticFiles(directory=Path(__file__).resolve().parent / "frontend", html=True), name="frontend")
