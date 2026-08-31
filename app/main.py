"""
FastAPI app.

Endpoints:
  GET  /                      - health check / info
  GET  /mock/{profile_id}     - serves a mock profile page (stands in for "a profile URL")
  POST /extract               - fetches a profile URL and returns structured JSON
  GET  /static/index.html     - tiny demo frontend

Scope guardrail: /extract will only ever fetch from this app's own /mock/*
routes (or a host explicitly added to ALLOWED_HOSTS). It will refuse to fetch
arbitrary third-party URLs. This is intentional — see README "Approach &
Known Limitations" for why.
"""
import os
from pathlib import Path
from urllib.parse import urlparse

import httpx
from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware

from app.models import ExtractRequest, ProfileData
from app.scraper import extract_profile

BASE_DIR = Path(__file__).resolve().parent.parent
MOCK_DIR = BASE_DIR / "mock_profiles"

# Hosts /extract is allowed to fetch from, beyond this app's own address.
# Configure via env var, comma-separated, e.g. ALLOWED_HOSTS="myapp.onrender.com"
ALLOWED_HOSTS = {h.strip() for h in os.getenv("ALLOWED_HOSTS", "").split(",") if h.strip()}
ALLOWED_HOSTS.update({"localhost", "127.0.0.1"})

app = FastAPI(
    title="Profile Extractor API (demo)",
    description=(
        "Accepts a profile URL and returns structured JSON: name, headline, "
        "location, about, experience, education, skills, certifications, "
        "languages, and profile image. Operates against this app's own mock "
        "profile pages — see README for why."
    ),
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.mount("/static", StaticFiles(directory=str(BASE_DIR / "app" / "static")), name="static")


def _available_mock_ids():
    return sorted(p.stem for p in MOCK_DIR.glob("*.html"))


@app.get("/")
def root():
    return {
        "status": "ok",
        "docs": "/docs",
        "demo_frontend": "/static/index.html",
        "available_mock_profiles": [f"/mock/{pid}" for pid in _available_mock_ids()],
        "note": "POST /extract with a profile_url pointing at one of the mock profiles above.",
    }


@app.get("/mock/{profile_id}")
def get_mock_profile(profile_id: str):
    """Serves a static mock profile page — this stands in for a real profile URL."""
    safe_id = Path(profile_id).stem  # strip any path traversal attempt
    file_path = MOCK_DIR / f"{safe_id}.html"
    if not file_path.exists():
        raise HTTPException(
            status_code=404,
            detail=f"No mock profile '{profile_id}'. Available: {_available_mock_ids()}",
        )
    return _html_response(file_path.read_text(encoding="utf-8"))


def _html_response(html: str):
    from fastapi.responses import HTMLResponse

    return HTMLResponse(content=html)


@app.post("/extract", response_model=ProfileData)
async def extract(req: ExtractRequest):
    profile_url = req.profile_url.strip()

    # Shorthand: caller can pass just a mock profile id instead of a full URL.
    if not profile_url.startswith("http://") and not profile_url.startswith("https://"):
        safe_id = Path(profile_url).stem
        file_path = MOCK_DIR / f"{safe_id}.html"
        if not file_path.exists():
            raise HTTPException(
                status_code=404,
                detail=f"No mock profile '{profile_url}'. Available: {_available_mock_ids()}",
            )
        html = file_path.read_text(encoding="utf-8")
        return extract_profile(html, source_url=f"mock:{safe_id}")

    # Full URL was given — enforce the allowlist guardrail.
    host = urlparse(profile_url).hostname or ""
    if host not in ALLOWED_HOSTS:
        raise HTTPException(
            status_code=400,
            detail=(
                f"Fetching from host '{host}' is not permitted in this demo. "
                "This API only extracts from its own /mock/* profile pages "
                "(or hosts added to ALLOWED_HOSTS). See README for why."
            ),
        )

    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            resp = await client.get(profile_url)
            resp.raise_for_status()
    except httpx.HTTPError as exc:
        raise HTTPException(status_code=502, detail=f"Could not fetch profile_url: {exc}")

    return extract_profile(resp.text, source_url=profile_url)
