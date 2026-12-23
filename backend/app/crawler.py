import asyncio
from urllib.parse import urldefrag, urljoin, urlparse

import httpx
from bs4 import BeautifulSoup

from .config import HOME_CHAR_LIMIT, PAGE_CHAR_LIMIT, TIMEOUT_MS
from .schemas import BrandKit, CrawlResult, Page

from playwright.sync_api import sync_playwright

HEADERS = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0 Safari/537.36"}
KEYWORDS = ("about", "company", "product", "solution", "service", "customer", "career", "pricing", "enterprise")

BRAND_JS = """
() => {
  const colors = {}, fonts = {};
  const hex = c => {
    const m = c.match(/^rgba?\\((\\d+), (\\d+), (\\d+)(?:, ([\\d.]+))?\\)/);
    if (!m || (m[4] !== undefined && +m[4] < 0.5)) return null;
    return '#' + [1,2,3].map(i => (+m[i]).toString(16).padStart(2,'0')).join('');
  };
  const add = (c, w) => { const h = hex(c); if (h) colors[h] = (colors[h] || 0) + w; };
  for (const el of [...document.querySelectorAll('body, body *')].slice(0, 3000)) {
    const r = el.getBoundingClientRect();
    if (!r.width || !r.height) continue;
    const s = getComputedStyle(el);
    add(s.backgroundColor, Math.min(r.width * r.height, 500000));
    add(s.color, 2000);
    if (el.matches('button, a[class*=btn], a[class*=button]')) add(s.backgroundColor, 300000);
    const f = s.fontFamily.split(',')[0].replace(/["']/g, '').trim();
    fonts[f] = (fonts[f] || 0) + (el.matches('h1,h2,h3') ? 20 : 1);
  }
  const top = (o, n) => Object.entries(o).sort((a,b) => b[1]-a[1]).slice(0,n).map(x => x[0]);
  const logo = document.querySelector('header img[src*=logo i], img[alt*=logo i], img[class*=logo i], header a img');
  const icon = document.querySelector('link[rel~=icon], link[rel=apple-touch-icon]');
  let logoSrc = logo?.src || null;
  if (!logoSrc) {
    const svg = document.querySelector('header a[href="/"] svg, nav a[href="/"] svg, a[aria-label*=home i] svg, header a svg');
    if (svg) {
      const copy = svg.cloneNode(true);
      copy.setAttribute('xmlns', 'http://www.w3.org/2000/svg');
      copy.style.color = getComputedStyle(svg).color;
      logoSrc = 'data:image/svg+xml;charset=utf-8,' + encodeURIComponent(copy.outerHTML);
    }
  }
  return {logo: logoSrc, favicon: icon?.href || null, colors: top(colors, 6), fonts: top(fonts, 3)};
}
"""

TEXT_JS = """
() => {
  document.querySelectorAll('nav, header, footer, script, style, noscript').forEach(e => e.remove());
  return document.body.innerText;
}
"""


def pick_links(base: str, hrefs: list[str], limit: int, any_path: bool = False) -> list[str]:
    host = urlparse(base).netloc.removeprefix("www.")
    found: list[str] = []
    for href in hrefs:
        url = urldefrag(urljoin(base, href))[0]
        parts = urlparse(url)
        if parts.scheme not in ("http", "https") or parts.netloc.removeprefix("www.") != host:
            continue
        if (any_path or any(k in parts.path.lower() for k in KEYWORDS)) and url not in found and url.rstrip("/") != base.rstrip("/"):
            found.append(url)
    return sorted(found, key=lambda u: urlparse(u).path.count("/"))[:limit]


def _crawl_browser(url: str, max_pages: int, selector=None) -> CrawlResult:
    warnings: list[str] = []
    with sync_playwright() as p:
        browser = p.chromium.launch()
        try:
            tab = browser.new_page(user_agent=HEADERS["User-Agent"], viewport={"width": 1366, "height": 900})

            def visit(target: str):
                response = tab.goto(target, wait_until="domcontentloaded", timeout=TIMEOUT_MS)
                try:
                    tab.wait_for_load_state("networkidle", timeout=8_000)
                except Exception:
                    pass  # some sites never go idle
                return response

            visit(url)
            base = tab.url
            brand = BrandKit(**tab.evaluate(BRAND_JS))
            hrefs = tab.eval_on_selector_all("a[href]", "els => els.map(e => e.getAttribute('href'))")
            pages = [Page(url=base, title=tab.title(), text=tab.evaluate(TEXT_JS)[:HOME_CHAR_LIMIT])]
            links = (selector(base, hrefs)[:max_pages] if selector else []) or pick_links(base, hrefs, max_pages)
            if not links and max_pages:
                warnings.append(f"No matching links among {len(hrefs)} hrefs (sample: {hrefs[:15]}); tried common paths")
                links = pick_links(base, ["/about", "/company", "/careers", "/pricing"], max_pages)
            for link in links:
                try:
                    response = visit(link)
                    if response and response.status >= 400:
                        warnings.append(f"Skipped {link}: HTTP {response.status}")
                        continue
                    pages.append(Page(url=link, title=tab.title(), text=tab.evaluate(TEXT_JS)[:PAGE_CHAR_LIMIT]))
                except Exception as e:
                    warnings.append(f"Skipped {link}: {type(e).__name__}")
        finally:
            browser.close()
    return CrawlResult(method="playwright", brand=brand, pages=pages, warnings=warnings)


def _crawl_httpx(url: str) -> CrawlResult:
    r = httpx.get(url, headers=HEADERS, timeout=20, follow_redirects=True)
    r.raise_for_status()
    soup = BeautifulSoup(r.text, "html.parser")
    title = soup.title.get_text(strip=True) if soup.title else "No title"
    icon = soup.select_one('link[rel~="icon"]')
    brand = BrandKit(favicon=urljoin(str(r.url), icon["href"]) if icon and icon.get("href") else None)
    for tag in soup(["script", "style", "nav", "header", "footer"]):
        tag.decompose()
    text = (soup.body or soup).get_text("\n", strip=True)[:HOME_CHAR_LIMIT]
    return CrawlResult(method="httpx", brand=brand, pages=[Page(url=str(r.url), title=title, text=text)])


def crawl_sync(url: str, max_pages: int = 4, selector=None) -> CrawlResult:
    if not url.startswith(("http://", "https://")):
        url = "https://" + url
    try:
        return _crawl_browser(url, max_pages, selector)
    except Exception as e:
        result = _crawl_httpx(url)
        result.warnings.append(f"Playwright failed: {type(e).__name__}: {e}")
        return result


async def crawl(url: str, max_pages: int = 4) -> CrawlResult:
    return await asyncio.to_thread(crawl_sync, url, max_pages)
