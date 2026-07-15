import json
import os
from urllib.parse import urlparse

from langchain_core.prompts import ChatPromptTemplate
from pydantic import BaseModel, Field

from agent.llm import get_llm

CACHE_FILE = "domain_cache.json"
_cache: dict = {}

if os.path.exists(CACHE_FILE):
    with open(CACHE_FILE) as f:
        _cache = json.load(f)


class DomainRating(BaseModel):
    domain: str = Field(description="The domain exactly as given, e.g. 'ndtv.com'")
    source_type: str = Field(
        description="One of: official-docs, government, news, tutorial, "
                    "discussion, blog, forum, unknown"
    )
    quality: int = Field(
        ge=1, le=5,
        description="Reliability & editorial standards: 5=official docs/academic/"
                    "government, 4=major reputable outlet (NYT, BBC, ESPN), "
                    "3=established site with editorial process, 2=personal blog/"
                    "content site, 1=anonymous forum/user posts"
    )


class DomainRatings(BaseModel):
    ratings: list[DomainRating] = Field(description="One rating per input domain.")


classifier_prompt = ChatPromptTemplate.from_messages([
    ("system",
     "You classify web domains by source type and reliability for research "
     "purposes. Rate based on what you know about each domain's reputation, "
     "editorial standards, and content type. If you don't recognize a domain, "
     "use source_type 'unknown' and quality 2."),
    ("user", "Classify these domains:\n{domains}"),
])


def _domain_of(url: str) -> str:
    netloc = urlparse(url).netloc.lower()
    return netloc.removeprefix("www.")


def classify_urls(urls: list[str]) -> dict:
    """Batch-classify unique domains via LLM, with persistent cache.
    Returns {domain: {"source_type": ..., "quality": ...}}"""
    domains = {_domain_of(u) for u in urls if u}
    missing = [d for d in domains if d not in _cache]

    if missing:
        try:
            llm = get_llm(temperature=0)
            chain = classifier_prompt | llm.with_structured_output(DomainRatings)
            result = chain.invoke({"domains": "\n".join(missing)})
            for r in result.ratings:
                _cache[r.domain.lower().removeprefix("www.")] = {
                    "source_type": r.source_type, "quality": r.quality}
        except Exception:
            pass  # LLM fail ho toh neeche default lagega

        for d in missing:                      # jo phir bhi na mila → default
            _cache.setdefault(d, {"source_type": "unknown", "quality": 2})

        with open(CACHE_FILE, "w") as f:
            json.dump(_cache, f, indent=2)

    return {d: _cache[d] for d in domains}


def classify_source(url: str) -> tuple[str, int]:
    """Single-URL lookup — cache se; na mile toh default (batch pehle chalao)."""
    d = _domain_of(url)
    entry = _cache.get(d, {"source_type": "unknown", "quality": 2})
    return entry["source_type"], entry["quality"]