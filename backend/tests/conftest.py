import socket
import pytest
from fastapi.testclient import TestClient

from app import db, main
from app.schemas import BrandKit, BrochureData, CrawlResult, Page, Section


@pytest.fixture()
def temp_db(tmp_path, monkeypatch):
    db_file = tmp_path / "test_brandpilot.db"
    monkeypatch.setattr(db, "DB_PATH", db_file)
    return db_file


@pytest.fixture()
def client(temp_db):
    with TestClient(main.app) as c:
        yield c


@pytest.fixture()
def sample_brand() -> BrandKit:
    return BrandKit(
        logo="https://example.com/logo.png",
        favicon="https://example.com/favicon.ico",
        colors=["#ffffff", "#1e3a8a", "#0f172a"],
        fonts=["Space Grotesk", "Inter"],
    )


@pytest.fixture()
def sample_brochure() -> BrochureData:
    return BrochureData(
        company="Acme Robotics",
        headline="Autonomous warehouse sorting",
        subheadline="Built for high-throughput fulfillment centers.",
        sections=[
            Section(heading="Speed", body="Sorts 4,000 parcels per hour with computer vision."),
            Section(heading="Safety", body="Stops automatically when workers enter the zone."),
        ],
        call_to_action="Book a warehouse demo",
    )


@pytest.fixture()
def sample_crawl(sample_brand) -> CrawlResult:
    return CrawlResult(
        method="playwright",
        brand=sample_brand,
        pages=[
            Page(
                url="https://example.com",
                title="Acme Robotics",
                text="Autonomous warehouse sorting. Sorts 4,000 parcels per hour.",
            ),
            Page(
                url="https://example.com/about",
                title="About Acme",
                text="Stops automatically when workers enter the zone.",
            ),
        ],
        warnings=[],
    )


@pytest.fixture()
def mock_public_dns(monkeypatch):
    def fake_getaddrinfo(host, port, *args, **kwargs):
        return [(socket.AF_INET, socket.SOCK_STREAM, 6, "", ("93.184.216.34", 0))]

    monkeypatch.setattr(main.socket, "getaddrinfo", fake_getaddrinfo)
