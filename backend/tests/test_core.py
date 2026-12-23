from types import SimpleNamespace

from app import agent, crawler, db, microsite_gen, pdf_export
from app.schemas import BrochureData, CrawlResult, FactCheckReport, Page, RunMetrics, Section


def test_pick_links_filters_external_fragments_and_sorts():
    hrefs = [
        "https://other.com/about",
        "mailto:hi@example.com",
        "/pricing#enterprise",
        "/company/about/team",
        "/about",
        "/",
        "/random-blog-post",
    ]
    picked = crawler.pick_links("https://www.example.com", hrefs, limit=4)
    assert picked == [
        "https://www.example.com/pricing",
        "https://www.example.com/about",
        "https://www.example.com/company/about/team",
    ]


def test_crawl_sync_falls_back_to_httpx_when_playwright_fails(monkeypatch):
    def boom(*args, **kwargs):
        raise RuntimeError("browser crashed")

    fallback = CrawlResult(
        method="httpx",
        brand=crawler.BrandKit(),
        pages=[Page(url="https://example.com", title="Fallback", text="Static text")],
    )
    monkeypatch.setattr(crawler, "_crawl_browser", boom)
    monkeypatch.setattr(crawler, "_crawl_httpx", lambda url: fallback)

    res = crawler.crawl_sync("example.com")
    assert res.method == "httpx"
    assert any("Playwright failed: RuntimeError" in w for w in res.warnings)


def test_evidence_and_drop_claims(sample_brochure):
    pages = [Page(url="https://a.com", title="A", text="X" * 100), Page(url="https://b.com", title="B", text="Y" * 100)]
    bundled = agent.evidence(pages, budget=80)
    assert "SOURCE: https://a.com" in bundled
    assert len(bundled.split("\n\n")[0]) <= 40

    sample_brochure.sections[0].body = "Sorts parcels fast. Used by 999 Fortune companies."
    left = agent.drop_claims(sample_brochure, ["Used by 999 Fortune companies.", "Not found anywhere"])
    assert sample_brochure.sections[0].body == "Sorts parcels fast."
    assert left == ["Not found anywhere"]


def test_run_agent_pipeline_and_claim_pruning(monkeypatch, sample_crawl):
    class FakeRouter:
        def __init__(self):
            self.metrics = RunMetrics(provider="gemini", model="gemini-test")
            self.calls = 0

        def ask(self, system, user, schema):
            self.calls += 1
            prompt_text = user(1000)
            assert "Acme Robotics" in prompt_text or "SOURCE:" in prompt_text or "BROCHURE:" in prompt_text
            if schema is BrochureData:
                return BrochureData(
                    company="Acme Robotics",
                    headline="Smart Sorting",
                    subheadline="Fast fulfillment",
                    sections=[Section(heading="Speed", body="Sorts 4,000 parcels. Invented claim here.")],
                    call_to_action="Contact us",
                )
            if schema is FactCheckReport:
                return FactCheckReport(supported=False, unsupported_claims=["Invented claim here."])
            raise AssertionError(f"Unexpected schema: {schema}")

    monkeypatch.setattr(agent, "Router", FakeRouter)
    monkeypatch.setattr(agent, "crawl_sync", lambda url, selector=None: sample_crawl)

    events = list(agent.run_agent("https://example.com", goal="Sales"))
    assert [e["step"] for e in events] == [1, 2, 3, 4, 5, 6]
    final = events[-1]["data"]
    assert final["fact_check"]["supported"] is True
    assert final["fact_check"]["unsupported_claims"] == []
    assert "Invented claim here." not in final["brochure"]["sections"][0]["body"]


def test_microsite_escaping_contrast_and_theme_fallback(sample_brand, sample_brochure):
    class FailingRouter:
        def ask(self, *args, **kwargs):
            raise RuntimeError("No LLM configured")

    theme = microsite_gen.choose_theme(sample_brand, sample_brochure, router=FailingRouter())
    assert theme.accent == "#1e3a8a"

    sample_brochure.headline = "<script>alert(1)</script>"
    theme.heading_font = "NonExistentFont"
    html = microsite_gen.build_html(
        sample_brochure,
        sample_brand,
        theme,
        sources=["https://example.com/pricing", "javascript:alert(1)"],
    )
    assert "<script>alert(1)</script>" not in html
    assert "&lt;script&gt;alert(1)&lt;/script&gt;" in html
    assert "Space Grotesk" in html
    assert "javascript:alert(1)" not in html
    assert "Pricing" in html


def test_db_crud_uses_temp_db(temp_db):
    run_id = db.save_run(
        "https://example.com",
        "Sales",
        {"brochure": {"company": "Acme"}},
        {"layout": "minimal"},
        "<html>v1</html>",
    )
    assert len(db.list_runs()) == 1
    loaded = db.get_run(run_id)
    assert loaded["result"]["brochure"]["company"] == "Acme"

    db.update_site(run_id, {"layout": "bold"}, "<html>v2</html>")
    updated = db.get_run(run_id)
    assert updated["theme"]["layout"] == "bold"
    assert updated["html"] == "<html>v2</html>"


def test_html_to_pdf_sync_mocks_playwright(monkeypatch):
    recorded = {}

    class FakePage:
        def set_content(self, html, wait_until, timeout):
            recorded["html"] = html

        def evaluate(self, script):
            recorded["fonts_checked"] = script

        def pdf(self, **kwargs):
            recorded["pdf_opts"] = kwargs
            return b"%PDF-1.4\n%mock"

    class FakeBrowser:
        def new_page(self, **kwargs):
            return FakePage()

        def close(self):
            recorded["closed"] = True

    class FakePlaywrightCtx:
        def __enter__(self):
            return SimpleNamespace(chromium=SimpleNamespace(launch=lambda: FakeBrowser()))

        def __exit__(self, *args):
            pass

    monkeypatch.setattr(pdf_export, "sync_playwright", lambda: FakePlaywrightCtx())
    out = pdf_export.html_to_pdf_sync("<html><body>Hi</body></html>")
    assert out.startswith(b"%PDF-1.4")
    assert recorded["closed"] is True
    assert recorded["pdf_opts"]["print_background"] is True
