import asyncio

from . import config  # noqa: F401  (sets the browser path)
from playwright.sync_api import sync_playwright


def html_to_pdf_sync(html: str) -> bytes:
    with sync_playwright() as p:
        browser = p.chromium.launch()
        try:
            page = browser.new_page(java_script_enabled=False)
            page.set_content(html, wait_until="load", timeout=config.TIMEOUT_MS)
            page.evaluate("() => document.fonts.ready")
            return page.pdf(format="A4", print_background=True,
                            margin={"top": "0", "bottom": "0", "left": "0", "right": "0"})
        finally:
            browser.close()


async def html_to_pdf(html: str) -> bytes:
    return await asyncio.to_thread(html_to_pdf_sync, html)
