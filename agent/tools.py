import os
from urllib.parse import urlparse
import re
import httpx
from bs4 import BeautifulSoup
from langchain_core.tools import tool
from tavily import TavilyClient

_tavily = TavilyClient(api_key=os.getenv("TAVILY_API_KEY"))

_blocked_domains: set = set()
_domain_fail_counts: dict = {}

NO_CONTENT = "[NO-CONTENT] "

def _clean_markdown(md: str) -> str:
    md = re.sub(r'!\[[^\]]*\]\([^)]*\)', '', md)        
    md = re.sub(r'\[([^\]]*)\]\([^)]*\)', r'\1', md)    
    return " ".join(md.split())

def _record_failure(domain: str) -> None:
    """Domain ki failure gino; 2 pe block kar do (session ke liye)."""
    _domain_fail_counts[domain] = _domain_fail_counts.get(domain, 0) + 1
    if _domain_fail_counts[domain] >= 2:
        _blocked_domains.add(domain)


@tool
def web_search(query: str) -> str:
    """Search the web. Use short, focused queries (2-6 words).
    Returns titles, URLs and snippets of the top results.
    Call fetch_page on the most promising URLs to read full content."""
    resp = _tavily.search(query=query, max_results=5)
    lines = []
    for r in resp.get("results", []):
        lines.append(f"- {r['title']}\n  URL: {r['url']}\n  {r['content'][:200]}")
    return "\n".join(lines) or NO_CONTENT + "No results found. Try a different query."


@tool
def fetch_page(url: str) -> str:
    """Fetch and read the full text content of a web page.
    Use this after web_search to read pages whose snippets looked relevant.
    Returns up to ~4000 characters of the page's main text."""
    if not url.startswith(("http://", "https://")):
        return NO_CONTENT + ("Invalid URL - not a full http(s) address. "
                             "Use a complete URL from search results.")

    domain = urlparse(url).netloc.lower().removeprefix("www.")
    if domain in _blocked_domains:
        return NO_CONTENT + (f"Domain {domain} is blocked for this session "
                             f"(repeated failures). Do not try this domain again "
                             f"- use a different source.")

    try:
        r = httpx.get(url, timeout=15, follow_redirects=True,
                      headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                                             "AppleWebKit/537.36 (KHTML, like Gecko) "
                                             "Chrome/120.0.0.0 Safari/537.36"})
        r.raise_for_status()

        soup = BeautifulSoup(r.text, "html.parser")
        for tag in soup(["script", "style", "nav", "footer", "header"]):
            tag.decompose()
        text = " ".join(soup.get_text(separator=" ").split())

        lower_start = text[:300].lower()
        
        if text.startswith("%PDF") or "endobj" in text[:500]:
            _record_failure(domain)
            return NO_CONTENT + "This is a PDF file - cannot read directly. Try an HTML page instead."
        
        if any(x in lower_start for x in ["sign in", "log in", "sign up",
                                          "agree & join", "enable javascript",
                                          "please wait for verification",
                                          "active subscription"]):
            _record_failure(domain)
            return NO_CONTENT + ("Page requires login or JavaScript - content "
                                 "not accessible. Try a different URL.")

        if not text:
            _record_failure(domain)
            return NO_CONTENT + "Page had no readable text. Try a different URL."

        return text[:4000]

    
    except Exception as e:
        try:
            ext = _tavily.extract(urls=[url])
            content = ext["results"][0]["raw_content"]
            if content and len(content) > 200:
                return _clean_markdown(content)[:4000]
        except Exception:
            pass
        _record_failure(domain)
        return NO_CONTENT + f"Could not fetch page: {e}. Try a different URL."

RESEARCH_TOOLS = [web_search, fetch_page]