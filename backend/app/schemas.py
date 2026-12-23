from pydantic import BaseModel, Field


class BrandKit(BaseModel):
    logo: str | None = None
    favicon: str | None = None
    colors: list[str] = Field(default_factory=list)
    fonts: list[str] = Field(default_factory=list)


class Page(BaseModel):
    url: str
    title: str
    text: str


class CrawlResult(BaseModel):
    method: str  # "playwright" or "httpx"
    brand: BrandKit
    pages: list[Page]
    warnings: list[str] = Field(default_factory=list)


class Section(BaseModel):
    heading: str
    body: str


class BrochureData(BaseModel):
    company: str
    headline: str
    subheadline: str
    sections: list[Section]
    call_to_action: str


class FactCheckReport(BaseModel):
    supported: bool
    unsupported_claims: list[str] = Field(default_factory=list)


class RunMetrics(BaseModel):
    provider: str = ""
    model: str = ""
    calls: int = 0
    input_tokens: int = 0
    output_tokens: int = 0
