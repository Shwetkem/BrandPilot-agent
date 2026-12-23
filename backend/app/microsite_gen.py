import re
from html import escape
from urllib.parse import unquote, urlparse
from typing import Literal

from pydantic import BaseModel

from .llm_router import Router
from .schemas import BrandKit, BrochureData

FONTS = ["Inter", "Playfair Display", "Space Grotesk", "Source Serif 4", "DM Sans", "Sora", "Lora", "Manrope"]


class DesignTheme(BaseModel):
    layout: Literal["editorial", "bold", "minimal"] = "minimal"
    heading_font: str = "Space Grotesk"
    body_font: str = "Inter"
    background: str = "#ffffff"
    accent: str = "#2547d0"


def choose_theme(brand: BrandKit, data: BrochureData, router: Router | None = None, avoid: str = "") -> DesignTheme:
    system = (f"You are an art director. Pick a brochure theme that fits this brand. Fonts must be from: {', '.join(FONTS)}. "
              "Colors are 6-digit hex, based on the brand colors. " + (f"Do not use the layout {avoid}." if avoid else ""))
    try:
        return (router or Router()).ask(
            system, lambda _: f"Company: {data.company}\nHeadline: {data.headline}\nBrand colors: {brand.colors}\nBrand fonts: {brand.fonts}", DesignTheme)
    except RuntimeError:
        return DesignTheme(accent=next((c for c in brand.colors if _lum(c) < 0.4), "#2547d0"))


def _lum(color: str) -> float:
    if not re.fullmatch(r"#[0-9a-fA-F]{6}", color):
        return 1.0
    r, g, b = (int(color[i:i + 2], 16) / 255 for i in (1, 3, 5))
    r, g, b = (c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in (r, g, b))
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def _on(color: str) -> str:
    return "#111111" if _lum(color) > 0.179 else "#ffffff"


def _label(url: str) -> str:
    slug = urlparse(url).path.strip("/").split("/")[-1]
    return slug.replace("-", " ").replace("_", " ").title() if slug else "Home"


def build_html(data: BrochureData, brand: BrandKit, theme: DesignTheme, sources: list[str] | None = None) -> str:
    bg = theme.background if re.fullmatch(r"#[0-9a-fA-F]{6}", theme.background) else "#ffffff"
    accent = theme.accent if re.fullmatch(r"#[0-9a-fA-F]{6}", theme.accent) else "#2547d0"
    head = theme.heading_font if theme.heading_font in FONTS else "Space Grotesk"
    body = theme.body_font if theme.body_font in FONTS else "Inter"
    families = "&".join(f"family={f.replace(' ', '+')}:wght@400;700" for f in dict.fromkeys([head, body]))
    src = brand.logo or brand.favicon or ""
    logo = f'<img class="logo" src="{escape(src)}" alt="">' if src.startswith(("https://", "data:image/")) else ""
    box = re.search(r'viewBox="[\d.-]+ [\d.-]+ ([\d.]+) ([\d.]+)"', unquote(src))
    wordmark = bool(logo and box and float(box[1]) > 2.5 * float(box[2]))
    name = "" if wordmark else f"<span>{escape(data.company)}</span>"
    links = [u for u in (sources or []) if u.startswith(("https://", "http://"))]
    links = list(dict.fromkeys(links))
    cta = escape(data.call_to_action)
    if links:
        cta = f'<a href="{escape(links[0])}">{cta} &rarr;</a>'
    refs = "".join(f'<a href="{escape(u)}">{escape(_label(u))} &#8599;</a>' for u in links)
    footer = f'<footer><p>Explore more</p><nav>{refs}</nav></footer>' if refs else ""
    cards = "".join(f"<section><h2>{escape(s.heading)}</h2><p>{escape(s.body)}</p></section>" for s in data.sections)
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><base target="_blank">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{escape(data.company)}</title>
<link href="https://fonts.googleapis.com/css2?{families}&display=swap" rel="stylesheet">
<style>
*{{box-sizing:border-box;margin:0}}
body{{background:{bg};color:{_on(bg)};font:17px/1.65 '{body}',sans-serif}}
h1,h2{{font-family:'{head}',serif;line-height:1.15;overflow-wrap:break-word}}
.wrap{{max-width:1000px;margin:auto;padding:32px 24px}}
.brand{{display:flex;gap:12px;align-items:center;font-weight:700}}
.logo{{height:36px;max-width:160px}}
header{{padding:72px 0 56px}}
h1{{font-size:clamp(34px,6vw,68px);margin-bottom:20px}}
.sub{{font-size:21px;max-width:640px;opacity:.85}}
main{{display:grid;gap:28px}}
section{{break-inside:avoid;border-top:3px solid {accent};padding-top:18px}}
h2{{font-size:25px;margin-bottom:10px}}
.cta{{margin-top:48px;padding:36px;border-radius:16px;background:{accent};color:{_on(accent)};font-size:22px;font-weight:700;break-inside:avoid}}
.cta a{{color:inherit;text-decoration:none}}
footer{{margin-top:36px;break-inside:avoid}}
footer p{{font-weight:700;margin-bottom:12px}}
footer nav{{display:flex;flex-wrap:wrap;gap:10px}}
footer a{{text-decoration:none;font-size:16px;font-weight:700;padding:13px 24px;background:{accent};color:{_on(accent)};border-radius:10px}}
footer a:hover{{opacity:.85}}
.minimal main{{grid-template-columns:repeat(auto-fit,minmax(280px,1fr))}}
.editorial section{{display:grid;grid-template-columns:1fr 2fr;gap:24px}}
.bold header{{background:{accent};color:{_on(accent)};padding:56px 40px;border-radius:24px;margin:32px 0}}
.bold section{{border:2px solid {accent};border-radius:16px;padding:24px}}
@media(max-width:640px){{.editorial section{{display:block}}}}
@page{{margin:0}}
@media print{{.wrap{{-webkit-box-decoration-break:clone;box-decoration-break:clone}}header{{padding:32px 0}}h1{{font-size:42px}}body{{font-size:14px}}}}
</style></head>
<body class="{theme.layout}"><div class="wrap">
<div class="brand">{logo}{name}</div>
<header><h1>{escape(data.headline)}</h1><p class="sub">{escape(data.subheadline)}</p></header>
<main>{cards}</main>
<div class="cta">{cta}</div>
{footer}
</div></body></html>"""
