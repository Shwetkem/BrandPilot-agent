# BrandPilot AI

**Full-stack AI web-intelligence & brand-matched brochure generator.**
Paste any public company URL and choose a goal (`Sales`, `Investor`, `Recruiting`, or `Ad Campaign`). BrandPilot crawls the live JavaScript-rendered site, extracts its visual identity (logo, colors, fonts), drafts goal-tailored copy, fact-checks every claim against the scraped pages, and builds a downloadable, brand-matched HTML webpage and A4 PDF brochure.

---

## Architecture

```mermaid
flowchart TD
    UI[React + TypeScript + Vite UI] -->|GET /api/generate SSE| API[FastAPI Backend]
    API -->|safe_url DNS/IP check| AGENT[Agent Pipeline]

    subgraph Crawler [Playwright + httpx Fallback]
        AGENT -->|Step 1-3: Render JS DOM & Links| PW[Chromium Headless]
        PW -->|BRAND_JS & TEXT_JS| BK[BrandKit + Page Evidence]
        PW -.->|On browser failure| HTTPX[httpx + BeautifulSoup]
    end

    subgraph LLM [LLM Router + Pydantic Validation]
        AGENT -->|Link Selection| L1[Router.ask -> Links]
        AGENT -->|Step 4: Copywriting| L2[Router.ask -> BrochureData]
        AGENT -->|Step 5: Fact-Check + 2x Rewrite + drop_claims| L3[Router.ask -> FactCheckReport]
        API -->|Art Director| L4[choose_theme -> DesignTheme]
    end

    L4 --> HTML[microsite_gen.build_html]
    HTML --> DB[(SQLite: brandpilot.db)]
    DB -->|GET /api/runs/:id/site| UI
    DB -->|POST /api/runs/:id/theme| HTML
    DB -->|GET /api/runs/:id/pdf| PDF[Playwright A4 PDF Export]
```

---

## Implemented Features (Tested)

- **JS-Rendered Crawling & Visual Brand Extraction (`backend/app/crawler.py`):**
  - Uses headless Chromium via Playwright (`sync_playwright` wrapped for Windows compatibility) to load dynamic websites, falling back to `httpx` + `BeautifulSoup` if browser launch fails.
  - Extracts header logos / inline SVGs / favicons, dominant computed colors, and heading/body font families via `BRAND_JS`.
  - Crawls the homepage (`12,000` char cap) plus up to `4` internal pages (`8,000` char cap each) chosen by the LLM link selector or keyword fallback (`pick_links`).
- **Multi-Step Fact-Checked Agent (`backend/app/agent.py`):**
  - Validates all LLM outputs against strict Pydantic v2 schemas (`BrochureData`, `FactCheckReport`, `Links`).
  - Runs an LLM fact-checking pass against the scraped evidence, attempts up to 2 revision passes if unsupported claims are found, and deterministically strips any remaining flagged sentences (`drop_claims`).
- **Real-Time SSE Streaming (`backend/app/main.py` & `frontend/src/App.tsx`):**
  - Streams live 6-step progress and brand palette discoveries over Server-Sent Events (`GET /api/generate`), dynamically tinting the React UI aura with the target company's vivid brand colors.
- **Brand-Matched Microsite & PDF Export (`backend/app/microsite_gen.py`, `pdf_export.py`):**
  - Selects layout (`editorial`, `bold`, `minimal`), Google Fonts, and WCAG-checked contrast colors (`_lum`, `_on`) to render a standalone HTML brochure.
  - Supports Desktop/Mobile preview inside a sandboxed `<iframe>`, full-screen view, HTML download (`?download=true`), one-click theme regeneration (`POST /api/runs/{id}/theme`), and headless Chromium A4 PDF export (`/api/runs/{id}/pdf`).
- **SQLite Persistence (`backend/app/db.py`):**
  - Stores generated runs, themes, and HTML in `backend/brandpilot.db` (`GET /api/runs`, `GET /api/runs/{id}`).
- **Offline `pytest` Suite (`backend/tests/`):**
  - Unit and FastAPI endpoint tests using mocked LLM, crawler, Playwright, DNS, and temporary SQLite databases (`pytest -v`).

---

## Honest Limitations & Next Improvements

- **Untested LLM Fallbacks:** `backend/app/llm_router.py` includes configuration and fallback loops for OpenAI and local Ollama alongside Gemini, **but only the Google Gemini OpenAI-compatible endpoint has been tested**.
- **SSRF Protection Scope:** `safe_url()` validates that the initial hostname resolves to a public IP, **but does not yet re-check HTTP redirects or subresources** fetched by Chromium.
- **Frontend Coverage:** The backend emits token/call metrics in SSE events and exposes `GET /api/runs`, but the React UI does not yet render a history sidebar or token/cost telemetry panel.
- **Evaluation:** Fact-checking relies on an LLM pass + exact substring pruning (`drop_claims`), without a labeled evaluation benchmark yet.
- **Deployment:** Local development setup only (no Dockerfile or production hosting config yet).

---

## Project Structure

```text
brandpilot-agent/
├── backend/
│   ├── app/
│   │   ├── agent.py          # 6-step SSE agent, evidence budgeting & claim pruning
│   │   ├── config.py         # .env loader, Windows event loop policy, Playwright path
│   │   ├── crawler.py        # Playwright DOM/brand extractor + httpx fallback
│   │   ├── db.py             # SQLite persistence (runs table)
│   │   ├── llm_router.py     # Gemini / OpenAI / Ollama router + tenacity retries
│   │   ├── main.py           # FastAPI REST, SSE, sandboxed HTML & PDF endpoints
│   │   ├── microsite_gen.py  # Theme selector & standalone HTML brochure builder
│   │   ├── pdf_export.py     # Headless Chromium A4 PDF generator
│   │   └── schemas.py        # Pydantic v2 data models
│   ├── tests/                # Offline pytest suite (mocked LLM/browser/temp DB)
│   ├── pytest.ini
│   └── requirements.txt
└── frontend/
    └── src/
        ├── App.tsx           # SSE consumer & dynamic brand aura
        ├── components/       # CommandBar, AgentTrace, BrochureStudio, Showcase
        └── types/agent.ts
```

---

## Setup & Run (Windows / Local)

### 1. Backend
```powershell
cd D:\brandpilot-agent\backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
playwright install chromium
```

Create `D:\brandpilot-agent\backend\.env`:
```env
GOOGLE_API_KEY=your_gemini_api_key
GEMINI_MODEL=gemini-3.1-flash-lite
```

Start the API server:
```powershell
uvicorn app.main:app --reload --port 8000
```

### 2. Frontend
```powershell
cd D:\brandpilot-agent\frontend
npm install
npm run dev
```
Open **`http://localhost:5173`** (Vite proxies `/api` requests to `http://127.0.0.1:8000`).

### 3. Run Offline Tests
```powershell
cd D:\brandpilot-agent\backend
.\.venv\Scripts\Activate.ps1
pytest -v
```