"""
Random Quote API — FastAPI app designed for Vercel serverless hosting.

GET  /quote   -> returns a random quote (requires `api-key` header)
GET  /        -> API info / health check

Quotes are fetched once from the hosted JSON file and cached in memory,
then refreshed periodically.
"""

import json
import os
import random
import threading
import time

import requests
from fastapi import FastAPI, Header, HTTPException

app = FastAPI(
    title="Random Quote API",
    description="Returns a random quote with its author on every call.",
    version="1.0.0",
)

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------
QUOTES_URL = os.environ.get(
    "QUOTES_URL",
    "https://cdn.hackclub.com/01a275a0-76ac-74bf-ae57-40da01fba0d7/quotes_filtered.json",
)
API_KEY = os.environ.get("API_KEY", "changeme")
CACHE_TTL_SECONDS = int(os.environ.get("CACHE_TTL_SECONDS", "3600"))

# ---------------------------------------------------------------------------
# In-memory quote cache (per serverless instance)
# ---------------------------------------------------------------------------
_cache_lock = threading.Lock()
_quotes: list[dict] = []
_fetched_at: float = 0.0


def _normalise(item: dict) -> dict | None:
    """Accept both {'quote','author'} and {'quoteText','author'} shapes."""
    quote = (item.get("quote") or item.get("quoteText") or "").strip()
    author = (item.get("author") or item.get("quoteAuthor") or "").strip()
    if not quote:
        return None
    return {"quote": quote, "author": author}


def _load_quotes(force: bool = False) -> list[dict]:
    """Fetch and cache the quotes file. Raises on failure when cache is empty."""
    global _quotes, _fetched_at

    with _cache_lock:
        fresh = (time.time() - _fetched_at) < CACHE_TTL_SECONDS
        if _quotes and fresh and not force:
            return _quotes

        try:
            resp = requests.get(QUOTES_URL, timeout=15)
            resp.raise_for_status()
            # The file is UTF-8, but fall back to cp1252 just in case.
            try:
                text = resp.content.decode("utf-8")
            except UnicodeDecodeError:
                text = resp.content.decode("cp1252", errors="replace")

            data = json.loads(text)
            quotes = [q for q in (_normalise(i) for i in data if isinstance(i, dict)) if q]
            if not quotes:
                raise ValueError("quotes file contained no usable entries")

            _quotes = quotes
            _fetched_at = time.time()
            return _quotes
        except Exception as exc:
            if _quotes:  # stale cache is better than a hard failure
                return _quotes
            raise HTTPException(
                status_code=503,
                detail=f"Could not load quotes right now: {exc.__class__.__name__}",
            )


# ---------------------------------------------------------------------------
# Routes
# ---------------------------------------------------------------------------
@app.get("/")
def root():
    return {
        "service": "Random Quote API",
        "endpoints": {"random quote": "GET /quote"},
        "auth": "Send header: api-key: <your key>",
    }


@app.get("/quote")
def random_quote(
    api_key: str | None = Header(default=None, alias="api-key"),
    x_api_key: str | None = Header(default=None, alias="x-api-key"),
):
    """Return one random quote. Requires the `api-key` header."""
    provided = api_key or x_api_key
    if not provided:
        raise HTTPException(
            status_code=401,
            detail="Missing api-key header. Pass your key in the 'api-key' header.",
        )
    if provided != API_KEY:
        raise HTTPException(status_code=401, detail="Invalid API key.")

    quotes = _load_quotes()
    return random.choice(quotes)


@app.get("/health")
def health():
    """Liveness check (no auth needed)."""
    return {"status": "ok"}
