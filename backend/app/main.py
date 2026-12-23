import ipaddress
import json
import logging
import socket
from typing import Literal
from urllib.parse import urlparse

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse, Response, StreamingResponse

from . import db
from .agent import run_agent
from .microsite_gen import build_html, choose_theme
from .pdf_export import html_to_pdf
from .schemas import BrandKit, BrochureData

log = logging.getLogger("brandpilot")
app = FastAPI(title="BrandPilot AI")
app.add_middleware(CORSMiddleware, allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
                   allow_methods=["*"], allow_headers=["*"])


def safe_url(url: str) -> str:
    """Reject private and local addresses (checks the first URL only, not redirects)."""
    if "://" not in url:
        url = "https://" + url
    parts = urlparse(url)
    try:
        if parts.scheme not in ("http", "https") or not parts.hostname:
            raise ValueError
        for info in socket.getaddrinfo(parts.hostname, None):
            if not ipaddress.ip_address(info[4][0]).is_global:
                raise ValueError
    except (ValueError, OSError):
        raise HTTPException(400, "Enter a public website URL")
    return url


def render(result: dict, avoid: str = "") -> tuple[dict, str]:
    data, brand = BrochureData(**result["brochure"]), BrandKit(**result["brand"])
    theme = choose_theme(brand, data, avoid=avoid)
    html = build_html(data, brand, theme, [p["url"] for p in result["sources"]])
    return theme.model_dump(), html


def find(run_id: int) -> dict:
    run = db.get_run(run_id)
    if not run:
        raise HTTPException(404, "Run not found")
    return run


@app.get("/api/generate")
def generate(url: str, goal: Literal["Sales", "Investor", "Recruiting", "Ad Campaign"] = "Sales"):
    url = safe_url(url)

    def stream():
        try:
            for event in run_agent(url, goal):
                if event["step"] == 6:
                    theme, html = render(event["data"])
                    event["data"]["run_id"] = db.save_run(url, goal, event["data"], theme, html)
                yield f"data: {json.dumps(event)}\n\n"
        except Exception as e:
            log.exception("Run failed")
            yield f"event: failed\ndata: {json.dumps({'error': type(e).__name__})}\n\n"

    return StreamingResponse(stream(), media_type="text/event-stream", headers={"Cache-Control": "no-cache"})


@app.get("/api/runs")
def runs():
    return db.list_runs()


@app.get("/api/runs/{run_id}")
def run_detail(run_id: int):
    run = find(run_id)
    run.pop("html")
    return run


@app.get("/api/runs/{run_id}/site", response_class=HTMLResponse)
def site(run_id: int, download: bool = False):
    headers = {"Content-Security-Policy": "sandbox allow-popups allow-popups-to-escape-sandbox"}
    if download:
        headers["Content-Disposition"] = f'attachment; filename="brochure-{run_id}.html"'
    return HTMLResponse(find(run_id)["html"], headers=headers)


@app.post("/api/runs/{run_id}/theme")
def new_theme(run_id: int):
    run = find(run_id)
    theme, html = render(run["result"], avoid=run["theme"]["layout"])
    db.update_site(run_id, theme, html)
    return theme


@app.get("/api/runs/{run_id}/pdf")
async def pdf(run_id: int):
    body = await html_to_pdf(find(run_id)["html"])
    return Response(body, media_type="application/pdf",
                    headers={"Content-Disposition": f'attachment; filename="brochure-{run_id}.pdf"'})
