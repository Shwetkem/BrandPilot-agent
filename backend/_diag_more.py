"""Check scroll growth and closed nav menus on Anthropic."""
from playwright.sync_api import sync_playwright
from app.crawler import HEADERS
from app.config import TIMEOUT_MS

URL = "https://www.anthropic.com"

with sync_playwright() as p:
    browser = p.chromium.launch()
    tab = browser.new_page(user_agent=HEADERS["User-Agent"], viewport={"width": 1366, "height": 900})
    tab.goto(URL, wait_until="domcontentloaded", timeout=TIMEOUT_MS)
    try:
        tab.wait_for_load_state("networkidle", timeout=8_000)
    except Exception as e:
        print("idle", type(e).__name__)
    before = tab.evaluate("() => ({h: document.body.scrollHeight, n: document.body.innerText.length, links: document.querySelectorAll('a[href]').length})")
    tab.evaluate("async () => { for (let y = 0; y < document.body.scrollHeight; y += 700) { window.scrollTo(0, y); await new Promise(r => setTimeout(r, 200)); } window.scrollTo(0, 0); }")
    tab.wait_for_timeout(1000)
    after = tab.evaluate("() => ({h: document.body.scrollHeight, n: document.body.innerText.length, links: document.querySelectorAll('a[href]').length})")
    print("before", before)
    print("after_scroll", after)
    buttons = tab.eval_on_selector_all(
        "header button[aria-haspopup]",
        "els => els.map(e => e.innerText.trim())",
    )
    print("menus", [b for b in buttons if b])
    seen = set(tab.eval_on_selector_all("a[href]", "els => els.map(e => e.getAttribute('href'))"))
    for name in [b for b in buttons if b]:
        tab.locator("header").get_by_role("button", name=name, exact=True).click(timeout=5000)
        tab.wait_for_timeout(400)
        opened = tab.eval_on_selector_all(
            "a[href]",
            "els => els.map(e => ({href: e.getAttribute('href'), text: (e.innerText||'').trim().replace(/\\s+/g,' ').slice(0,90)}))",
        )
        fresh = [item for item in opened if item["href"] not in seen]
        print(f"MENU {name} new={len(fresh)}")
        for item in fresh:
            print(f"  {item['href']}\t{item['text']}")
        tab.keyboard.press("Escape")
        tab.wait_for_timeout(200)
    browser.close()
