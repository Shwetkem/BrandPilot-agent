import json
from pathlib import Path

from app.microsite_gen import build_html, choose_theme
from app.pdf_export import html_to_pdf_sync
from app.schemas import BrandKit, BrochureData

data = json.loads(Path("agent_result.json").read_text(encoding="utf-8"))["data"]
brochure, brand = BrochureData(**data["brochure"]), BrandKit(**data["brand"])
html = build_html(brochure, brand, choose_theme(brand, brochure), [p["url"] for p in data["sources"]])
Path("brochure.html").write_text(html, encoding="utf-8")
Path("brochure.pdf").write_bytes(html_to_pdf_sync(html))
print("Saved brochure.html and brochure.pdf")
for claim in data["fact_check"]["unsupported_claims"]:
    print("UNSUPPORTED:", claim)
for page in data["sources"]:
    print("SOURCE:", len(page["text"]), "chars", page["url"])
for warning in data["warnings"]:
    print("WARNING:", warning)
