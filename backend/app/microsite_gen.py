import re
from html import escape
from typing import Literal
from urllib.parse import unquote, urlparse

from pydantic import BaseModel

from .llm_router import Router
from .schemas import BrandKit, BrochureData

FONTS = [
    "Inter",
    "Plus Jakarta Sans",
    "Space Grotesk",
    "Playfair Display",
    "Source Serif 4",
    "DM Sans",
    "Sora",
    "Lora",
    "Manrope",
    "JetBrains Mono",
    "Cormorant Garamond",
]

LAYOUTS = ("editorial", "bold", "minimal", "bento", "terminal", "split")


class DesignTheme(BaseModel):
    layout: Literal["editorial", "bold", "minimal", "bento", "terminal", "split"] = "minimal"
    heading_font: str = "Space Grotesk"
    body_font: str = "Inter"
    background: str = "#ffffff"
    accent: str = "#2547d0"


def _lum(color: str) -> float:
    if not re.fullmatch(r"#[0-9a-fA-F]{6}", color):
        return 1.0
    r, g, b = (int(color[i : i + 2], 16) / 255 for i in (1, 3, 5))
    r, g, b = (c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in (r, g, b))
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def _contrast(c1: str, c2: str) -> float:
    l1, l2 = _lum(c1), _lum(c2)
    hi, lo = max(l1, l2), min(l1, l2)
    return (hi + 0.05) / (lo + 0.05)


def _on(color: str) -> str:
    return "#111111" if _lum(color) > 0.179 else "#ffffff"


def _readable_accent(accent: str, bg: str) -> str:
    """Use accent for text/eyebrows on bg only if contrast >= 3.0; otherwise use foreground."""
    return accent if _contrast(accent, bg) >= 3.0 else _on(bg)


def _mix(hex_color: str, target_hex: str, weight: float) -> str:
    r1, g1, b1 = (int(hex_color[i : i + 2], 16) for i in (1, 3, 5))
    r2, g2, b2 = (int(target_hex[i : i + 2], 16) for i in (1, 3, 5))
    r = round(r1 * (1 - weight) + r2 * weight)
    g = round(g1 * (1 - weight) + g2 * weight)
    b = round(b1 * (1 - weight) + b2 * weight)
    return f"#{r:02x}{g:02x}{b:02x}"


def _label(url: str) -> str:
    slug = urlparse(url).path.strip("/").split("/")[-1]
    return slug.replace("-", " ").replace("_", " ").title() if slug else "Home"


def choose_theme(brand: BrandKit, data: BrochureData, router: Router | None = None, avoid: str = "") -> DesignTheme:
    system = (
        "You are an art director designing a bespoke digital brochure webpage. "
        "Pick a layout that fits the company's personality: "
        "'editorial' (warm magazine spread for research/publishing/consulting), "
        "'bento' (modern SaaS product grid), "
        "'terminal' (dark technical grid for AI/dev tools/infra), "
        "'bold' (high-impact color-blocked hero for consumer/creative startups), "
        "'split' (asymmetric agency/enterprise showcase), or "
        "'minimal' (clean Swiss typography). "
        f"Fonts must be from: {', '.join(FONTS)}. "
        "Colors must be 6-digit hex with strong background/text contrast, grounded in the brand colors. "
        + (f"Do not use the layout {avoid}." if avoid else "")
    )
    try:
        return (router or Router()).ask(
            system,
            lambda _: (
                f"Company: {data.company}\nHeadline: {data.headline}\n"
                f"Brand colors: {brand.colors}\nBrand fonts: {brand.fonts}"
            ),
            DesignTheme,
        )
    except RuntimeError:
        accent = next((c for c in brand.colors if _lum(c) < 0.4), "#2547d0")
        fallback_layouts = [l for l in LAYOUTS if l != avoid]
        chosen = fallback_layouts[0] if avoid else "minimal"
        bg = "#0b1020" if chosen == "terminal" else ("#faf7f2" if chosen == "editorial" else "#ffffff")
        return DesignTheme(layout=chosen, accent=accent, background=bg)


def build_html(data: BrochureData, brand: BrandKit, theme: DesignTheme, sources: list[str] | None = None) -> str:
    layout = theme.layout if theme.layout in LAYOUTS else "minimal"
    bg = theme.background if re.fullmatch(r"#[0-9a-fA-F]{6}", theme.background) else "#ffffff"
    accent = theme.accent if re.fullmatch(r"#[0-9a-fA-F]{6}", theme.accent) else "#2547d0"
    head = theme.heading_font if theme.heading_font in FONTS else "Space Grotesk"
    body = theme.body_font if theme.body_font in FONTS else "Inter"
    families = "&".join(f"family={f.replace(' ', '+')}:wght@400;600;700" for f in dict.fromkeys([head, body]))

    is_dark = _lum(bg) <= 0.179
    fg = _on(bg)
    muted = _mix(fg, bg, 0.35)
    surface = _mix(bg, "#ffffff", 0.06) if is_dark else _mix(bg, accent, 0.035)
    border = _mix(bg, "#ffffff", 0.16) if is_dark else _mix(bg, "#0f172a", 0.12)
    accent_fg = _readable_accent(accent, bg)
    cta_fg = _on(accent)

    src = brand.logo or brand.favicon or ""
    logo = f'<img class="logo" src="{escape(src)}" alt="">' if src.startswith(("https://", "data:image/")) else ""
    box = re.search(r'viewBox="[\d.-]+ [\d.-]+ ([\d.]+) ([\d.]+)"', unquote(src))
    wordmark = bool(logo and box and float(box[1]) > 2.5 * float(box[2]))
    name = "" if wordmark else f"<span>{escape(data.company)}</span>"

    links = list(dict.fromkeys(u for u in (sources or []) if u.startswith(("https://", "http://"))))
    cta_text = escape(data.call_to_action)
    cta_html = f'<a href="{escape(links[0])}">{cta_text} &rarr;</a>' if links else cta_text
    refs = "".join(f'<a href="{escape(u)}">{escape(_label(u))} &#8599;</a>' for u in links)
    footer = f'<footer><p>Explore sources</p><nav>{refs}</nav></footer>' if refs else ""

    cards = "".join(
        f'<section data-idx="{i:02d}">'
        f'<span class="eyebrow">0{i}</span>'
        f'<h2>{escape(s.heading)}</h2>'
        f'<p>{escape(s.body)}</p>'
        f'</section>'
        for i, s in enumerate(data.sections, start=1)
    )

    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><base target="_blank">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{escape(data.company)}</title>
<link href="https://fonts.googleapis.com/css2?{families}&display=swap" rel="stylesheet">
<style>
*{{box-sizing:border-box;margin:0}}
:root{{--bg:{bg};--fg:{fg};--muted:{muted};--surface:{surface};--border:{border};--accent:{accent};--accent-fg:{accent_fg};--cta-fg:{cta_fg}}}
body{{background:var(--bg);color:var(--fg);font:17px/1.68 '{body}',sans-serif}}
h1,h2{{font-family:'{head}',serif;line-height:1.12;overflow-wrap:break-word}}
.wrap{{max-width:1040px;margin:auto;padding:36px 24px 56px}}
.topbar{{display:flex;justify-content:space-between;align-items:center;gap:12px;padding-bottom:20px;border-bottom:1px solid var(--border)}}
.brand{{display:flex;gap:12px;align-items:center;font-weight:700;font-size:17px}}
.logo{{height:34px;max-width:150px;object-fit:contain}}
.pill{{font-size:12px;font-weight:600;letter-spacing:.08em;text-transform:uppercase;color:var(--accent-fg);border:1px solid var(--border);padding:5px 12px;border-radius:999px}}
header{{padding:64px 0 48px}}
h1{{font-size:clamp(34px,5.6vw,66px);letter-spacing:-0.025em;margin-bottom:20px}}
.sub{{font-size:20px;max-width:660px;color:var(--muted)}}
main{{display:grid;gap:24px}}
section{{break-inside:avoid;padding:24px;border-radius:16px;background:var(--surface);border:1px solid var(--border)}}
section .eyebrow{{display:inline-block;font-size:12px;font-weight:700;letter-spacing:.1em;color:var(--accent-fg);margin-bottom:8px}}
h2{{font-size:24px;margin-bottom:10px}}
section p{{color:var(--muted)}}
.cta{{margin-top:44px;padding:32px 36px;border-radius:18px;background:var(--accent);color:var(--cta-fg);font-size:21px;font-weight:700;display:flex;justify-content:space-between;align-items:center;break-inside:avoid}}
.cta a{{color:inherit;text-decoration:none}}
footer{{margin-top:36px;padding-top:24px;border-top:1px solid var(--border);break-inside:avoid}}
footer p{{font-size:13px;text-transform:uppercase;letter-spacing:.08em;color:var(--muted);font-weight:700;margin-bottom:12px}}
footer nav{{display:flex;flex-wrap:wrap;gap:10px}}
footer a{{text-decoration:none;font-size:14px;font-weight:600;padding:10px 18px;border:1px solid var(--border);background:var(--surface);color:var(--fg);border-radius:10px}}
footer a:hover{{border-color:var(--accent)}}

/* 1. MINIMAL: Swiss grid, hairline top borders */
.minimal main{{grid-template-columns:repeat(auto-fit,minmax(280px,1fr))}}
.minimal section{{background:transparent;border:none;border-top:3px solid var(--accent);border-radius:0;padding:18px 0 8px}}

/* 2. EDITORIAL: Magazine spread */
.editorial header{{border-bottom:1px solid var(--border);padding-bottom:44px;margin-bottom:32px}}
.editorial main{{gap:0}}
.editorial section{{background:transparent;border:none;border-bottom:1px solid var(--border);border-radius:0;padding:28px 0;display:grid;grid-template-columns:70px 1fr 2fr;gap:20px;align-items:start}}

/* 3. BOLD: Color-blocked hero + thick framed cards */
.bold header{{background:var(--accent);color:var(--cta-fg);padding:56px 40px;border-radius:24px;margin:28px 0}}
.bold .sub{{color:var(--cta-fg);opacity:.88}}
.bold main{{grid-template-columns:repeat(auto-fit,minmax(280px,1fr))}}
.bold section{{border:2px solid var(--accent);background:var(--bg)}}

/* 4. BENTO: SaaS asymmetric grid with featured lead card */
.bento header{{text-align:center;padding:68px 24px 52px;border-radius:28px;margin-top:24px;background:radial-gradient(circle at top,{_mix(bg, accent, 0.16)},transparent 70%)}}
.bento .sub{{margin:0 auto}}
.bento main{{grid-template-columns:repeat(2,minmax(0,1fr))}}
.bento section[data-idx="01"]{{grid-column:1 / -1;border-top:4px solid var(--accent)}}

/* 5. TERMINAL: Blueprint grid + monospace labels */
.terminal body,.terminal{{background-image:radial-gradient(var(--border) 1px,transparent 1px);background-size:22px 22px}}
.terminal main{{grid-template-columns:repeat(auto-fit,minmax(280px,1fr))}}
.terminal section{{border-radius:10px;border-top:3px solid var(--accent)}}
.terminal .eyebrow{{font-family:'JetBrains Mono',monospace}}
.terminal .eyebrow::before{{content:"// "}}

/* 6. SPLIT: Asymmetric header + left-accented feature bands */
.split header{{display:grid;grid-template-columns:1.3fr 1fr;gap:32px;align-items:end;border-bottom:2px solid var(--fg);margin-bottom:32px}}
.split h1{{margin-bottom:0}}
.split section{{border-radius:12px;border-left:5px solid var(--accent)}}

@media(max-width:720px){{
  .editorial section,.split header,.bento main{{display:block;grid-template-columns:1fr}}
  .split h1{{margin-bottom:16px}}
}}
@page{{margin:0}}
@media print{{
  .wrap{{-webkit-box-decoration-break:clone;box-decoration-break:clone}}
  header{{padding:28px 0}}
  h1{{font-size:40px}}
  body{{font-size:14px}}
}}
</style></head>
<body class="{layout}"><div class="wrap">
<div class="topbar">
  <div class="brand">{logo}{name}</div>
  <span class="pill">{escape(layout)}</span>
</div>
<header><h1>{escape(data.headline)}</h1><p class="sub">{escape(data.subheadline)}</p></header>
<main>{cards}</main>
<div class="cta">{cta_html}</div>
{footer}
</div></body></html>"""
