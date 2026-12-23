"""One-off page diagnosis. Prints what the crawler actually sees."""
import json
from urllib.parse import urldefrag, urljoin, urlparse

from playwright.sync_api import sync_playwright

from app.config import HOME_CHAR_LIMIT, TIMEOUT_MS
from app.crawler import BRAND_JS, HEADERS, KEYWORDS, TEXT_JS, pick_links

URL = "https://www.anthropic.com"

DIAG_JS = """
() => {
  const nodes = [...document.querySelectorAll('main, article, [role=main]')];
  const blocks = nodes.slice(0, 12).map((el, i) => ({
    i,
    tag: el.tagName,
    id: el.id || null,
    cls: (el.className && String(el.className).slice(0, 120)) || null,
    chars: (el.innerText || '').trim().length,
    preview: (el.innerText || '').trim().slice(0, 180),
  }));
  const bodyText = (document.body && document.body.innerText || '').trim();
  const textLower = bodyText.toLowerCase();
  const flags = ['captcha', 'cloudflare', 'just a moment', 'verify you are human',
    'access denied', 'bot', 'cookie', 'consent', 'accept all', 'privacy']
    .filter(w => textLower.includes(w));
  const imgs = [...document.querySelectorAll('img, svg, header a, a[aria-label]')].slice(0, 40).map(el => ({
    tag: el.tagName,
    alt: el.getAttribute('alt'),
    src: (el.getAttribute('src') || el.getAttribute('href') || '').slice(0, 180),
    aria: el.getAttribute('aria-label'),
    cls: (el.getAttribute('class') || '').slice(0, 80),
    inHeader: !!el.closest('header'),
    w: Math.round(el.getBoundingClientRect().width),
    h: Math.round(el.getBoundingClientRect().height),
  }));
  const headerHtml = (document.querySelector('header') || {}).outerHTML || null;
  return {
    ready: document.readyState,
    mains: blocks,
    mainCount: nodes.length,
    bodyChars: bodyText.length,
    flags,
    title: document.title,
    imgs,
    headerHtml: headerHtml ? headerHtml.slice(0, 2500) : null,
    h1: [...document.querySelectorAll('h1')].slice(0, 5).map(h => h.innerText.trim().slice(0, 120)),
  };
}
"""


def main() -> None:
    with sync_playwright() as p:
        browser = p.chromium.launch()
        tab = browser.new_page(user_agent=HEADERS["User-Agent"], viewport={"width": 1366, "height": 900})
        tab.goto(URL, wait_until="domcontentloaded", timeout=TIMEOUT_MS)
        early_len = len((tab.evaluate("() => document.body ? document.body.innerText : ''") or "").strip())
        idle = "idle"
        try:
            tab.wait_for_load_state("networkidle", timeout=8_000)
        except Exception as e:
            idle = f"{type(e).__name__}: {e}"
        after_idle = len((tab.evaluate("() => document.body ? document.body.innerText : ''") or "").strip())
        tab.wait_for_timeout(2500)
        late_len = len((tab.evaluate("() => document.body ? document.body.innerText : ''") or "").strip())

        final_url = tab.url
        title = tab.title()
        extracted = tab.evaluate(TEXT_JS)
        brand = tab.evaluate(BRAND_JS)
        hrefs = tab.eval_on_selector_all("a[href]", "els => els.map(e => e.getAttribute('href'))")
        diag = tab.evaluate(DIAG_JS)
        tab.screenshot(path="diag_anthropic.png", full_page=False)
        browser.close()

    picked = pick_links(final_url, hrefs, 4)
    host = urlparse(final_url).netloc.removeprefix("www.")
    same = []
    rejected = []
    for href in hrefs:
        url = urldefrag(urljoin(final_url, href or ""))[0]
        parts = urlparse(url)
        if parts.scheme not in ("http", "https") or parts.netloc.removeprefix("www.") != host:
            rejected.append((href, "offsite_or_bad_scheme", url))
            continue
        if not any(k in parts.path.lower() for k in KEYWORDS):
            rejected.append((href, "no_keyword", url))
        else:
            same.append(url)

    report = {
        "final_url": final_url,
        "title": title,
        "idle": idle,
        "body_chars_domcontentloaded": early_len,
        "body_chars_after_idle": after_idle,
        "body_chars_after_extra_2_5s": late_len,
        "text_js_chars": len(extracted or ""),
        "text_js_capped": len((extracted or "")[:HOME_CHAR_LIMIT]),
        "brand": brand,
        "diag": diag,
        "href_count": len(hrefs),
        "hrefs": hrefs,
        "keyword_matches_before_dedupe": same,
        "picked": picked,
        "reject_reasons": {},
    }
    reasons = {}
    for href, reason, url in rejected:
        reasons.setdefault(reason, []).append({"href": href, "url": url})
    report["reject_reasons"] = {k: v[:40] for k, v in reasons.items()}
    report["reject_counts"] = {k: len(v) for k, v in reasons.items()}
    report["extracted_text"] = extracted

    open("diag_anthropic.json", "w", encoding="utf-8").write(json.dumps(report, indent=2))
    print("WROTE diag_anthropic.json")
    print("final_url:", final_url)
    print("title:", title)
    print("idle:", idle)
    print("chars early/idle/late/text_js:", early_len, after_idle, late_len, len(extracted or ""))
    print("logo:", brand.get("logo"))
    print("hrefs:", len(hrefs), "picked:", picked)
    print("flags:", diag.get("flags"))
    print("mains:", diag.get("mains"))


if __name__ == "__main__":
    main()
