import os
from pathlib import Path

from dotenv import load_dotenv

BACKEND_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BACKEND_DIR / ".env")

# Must be set before Playwright starts, so Chromium is found on D:
os.environ.setdefault("PLAYWRIGHT_BROWSERS_PATH", r"D:\pw-browsers")

HOME_CHAR_LIMIT = 12_000
PAGE_CHAR_LIMIT = 8_000
TIMEOUT_MS = 30_000

# Playwright needs subprocess support on Windows, also under uvicorn --reload
import asyncio
import sys

if sys.platform == "win32":
    asyncio.set_event_loop_policy(asyncio.WindowsProactorEventLoopPolicy())
