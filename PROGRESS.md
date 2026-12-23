# BrandPilot AI — progress

## Phase 1 — setup and crawler test — done

- Extracted `brandpilot-phase1.zip` into `D:\brandpilot-agent\backend` (zip prefix `brandpilot-agent/` stripped; no nested copy).
- Copied `.env` from `D:\Brochure Generator` to `backend\.env`. Not printed. Not committed.
- Read `D:\Brochure Generator\scraper.py` and `5_day.ipynb`. Neither file was modified.
- `backend\.venv` created with Python 3.13.0. Packages from `requirements.txt` installed with `PIP_CACHE_DIR=D:\pip-cache`.
- Playwright Chromium installed at `PLAYWRIGHT_BROWSERS_PATH=D:\pw-browsers` (`chromium-1260`).
- `python test_crawl.py https://www.anthropic.com` exited 0 and printed `Method: playwright`.

Crawl of https://www.anthropic.com (Playwright):

- Favicon `https://www.anthropic.com/favicon.ico`
- Colors `#f5f4ed`, `#e8e6dc`, `#faf9f5`, `#141413`, `#f0eee6`, `#30302e`
- Fonts `anthropicSans`, `anthropicSerif`
- Homepage text 1,705 chars at `https://www.anthropic.com/`
- No subpages matched the keyword link filter; no warnings

### Key signatures

```python
HOME_CHAR_LIMIT = 12_000
PAGE_CHAR_LIMIT = 8_000
TIMEOUT_MS = 30_000

class BrandKit(BaseModel):
    logo: str | None
    favicon: str | None
    colors: list[str]
    fonts: list[str]

class Page(BaseModel):
    url: str
    title: str
    text: str

class CrawlResult(BaseModel):
    method: str  # "playwright" | "httpx"
    brand: BrandKit
    pages: list[Page]
    warnings: list[str]

def pick_links(base: str, hrefs: list[str], limit: int) -> list[str]: ...
def crawl_sync(url: str, max_pages: int = 4) -> CrawlResult: ...
async def crawl(url: str, max_pages: int = 4) -> CrawlResult:
    return await asyncio.to_thread(crawl_sync, url, max_pages)
```

Playwright is the primary path. On failure, `crawl_sync` falls back to httpx and records the Playwright error in `warnings`.

## Pending

- Phase 2: `llm_router.py` + `agent.py` (notebook link-selection prompt, fact-check, token tracking)
- Phase 3: `microsite_gen.py` + `pdf_export.py` with a URL → HTML → PDF test
- Phase 4: `db.py` + `main.py` (REST, SSE, preview, PDF)
- Phase 5: Frontend (history, command bar, agent trace, telemetry, brochure studio)
- Phase 6: Tests, README with Mermaid diagram, `docker-compose.yml`, `start.ps1`
