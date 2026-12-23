import json
import socket

from app import db, main
from app.microsite_gen import DesignTheme


def test_safe_url_blocks_private_and_invalid_urls(monkeypatch):
    monkeypatch.setattr(
        main.socket,
        "getaddrinfo",
        lambda host, port, *a, **k: [(socket.AF_INET, socket.SOCK_STREAM, 6, "", ("127.0.0.1", 0))],
    )
    try:
        main.safe_url("http://localhost:8000")
        assert False, "Expected HTTPException for private address"
    except main.HTTPException as exc:
        assert exc.status_code == 400


def test_generate_sse_saves_run_and_streams_events(client, monkeypatch, mock_public_dns, sample_brand, sample_brochure):
    fake_final = {
        "brochure": sample_brochure.model_dump(),
        "fact_check": {"supported": True, "unsupported_claims": []},
        "brand": sample_brand.model_dump(),
        "sources": [{"url": "https://example.com", "title": "Home", "text": "Hi"}],
        "warnings": [],
    }

    def fake_run_agent(url, goal="Sales"):
        yield {"step": 1, "name": "Crawling website", "data": None, "metrics": {}}
        yield {"step": 6, "name": "Done", "data": fake_final, "metrics": {"calls": 3}}

    monkeypatch.setattr(main, "run_agent", fake_run_agent)
    monkeypatch.setattr(main, "choose_theme", lambda *a, **k: DesignTheme(layout="minimal"))

    res = client.get("/api/generate", params={"url": "example.com", "goal": "Sales"})
    assert res.status_code == 200
    assert "text/event-stream" in res.headers["content-type"]

    data_lines = [ln[6:] for ln in res.text.splitlines() if ln.startswith("data: ")]
    events = [json.loads(line) for line in data_lines]
    assert events[-1]["step"] == 6
    run_id = events[-1]["data"]["run_id"]

    runs_res = client.get("/api/runs")
    assert runs_res.status_code == 200
    assert runs_res.json()[0]["id"] == run_id


def test_generate_sse_emits_failed_event_on_exception(client, monkeypatch, mock_public_dns):
    def broken_agent(url, goal="Sales"):
        raise RuntimeError("boom")
        yield

    monkeypatch.setattr(main, "run_agent", broken_agent)
    res = client.get("/api/generate", params={"url": "example.com", "goal": "Sales"})
    assert "event: failed" in res.text
    assert "RuntimeError" in res.text


def test_runs_detail_site_theme_and_pdf_endpoints(client, monkeypatch, sample_brand, sample_brochure):
    run_id = db.save_run(
        "https://example.com",
        "Sales",
        {
            "brochure": sample_brochure.model_dump(),
            "brand": sample_brand.model_dump(),
            "sources": [{"url": "https://example.com", "title": "Home", "text": "Hi"}],
        },
        {"layout": "minimal", "heading_font": "Space Grotesk", "body_font": "Inter", "background": "#ffffff", "accent": "#2547d0"},
        "<html><body>Brochure</body></html>",
    )

    detail = client.get(f"/api/runs/{run_id}")
    assert detail.status_code == 200
    assert "html" not in detail.json()

    assert client.get("/api/runs/99999").status_code == 404

    site = client.get(f"/api/runs/{run_id}/site")
    assert site.status_code == 200
    assert "sandbox" in site.headers["content-security-policy"]

    site_dl = client.get(f"/api/runs/{run_id}/site", params={"download": "true"})
    assert f"brochure-{run_id}.html" in site_dl.headers["content-disposition"]

    captured_avoid = {}

    def fake_choose(brand, data, avoid=""):
        captured_avoid["avoid"] = avoid
        return DesignTheme(layout="bold")

    monkeypatch.setattr(main, "choose_theme", fake_choose)
    restyle = client.post(f"/api/runs/{run_id}/theme")
    assert restyle.status_code == 200
    assert captured_avoid["avoid"] == "minimal"
    assert restyle.json()["layout"] == "bold"

    async def fake_pdf(html):
        assert "Acme Robotics" in html
        return b"%PDF-1.4\n%fake"

    monkeypatch.setattr(main, "html_to_pdf", fake_pdf)
    pdf_res = client.get(f"/api/runs/{run_id}/pdf")
    assert pdf_res.status_code == 200
    assert pdf_res.headers["content-type"] == "application/pdf"
    assert pdf_res.content.startswith(b"%PDF-1.4")
