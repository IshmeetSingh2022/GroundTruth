import os

import httpx
from bs4 import BeautifulSoup
from langchain_core.tools import tool
from tavily import TavilyClient

_tavily = TavilyClient(api_key=os.getenv("TAVILY_API_KEY"))



@tool
def web_search(query: str) -> str:
    """Search the web. Use short, focused queries (2-6 words).
    Returns titles, URLs and snippets of the top results.
    Call fetch_page on the most promising URLs to read full content."""
    resp = _tavily.search(query=query, max_results=5)
    lines = []
    for r in resp.get("results", []):
        lines.append(f"- {r['title']}\n  URL: {r['url']}\n  {r['content'][:200]}")
    return "\n".join(lines) or "No results found."


@tool
def fetch_page(url: str) -> str:
    """Fetch and read the full text content of a web page.
    Use this after web_search to read pages whose snippets looked relevant.
    Returns up to ~4000 characters of the page's main text."""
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
        
        if any(x in lower_start for x in ["sign in", "log in", "sign up",
                                           "agree & join", "enable javascript",
                                           "please wait for verification",
                                           "active subscription"]):
            return "Page requires login or JavaScript - content not accessible. Try a different URL."
        return text[:4000] or "Page had no readable text."
    except Exception as e:
        return f"Could not fetch page: {e}. Try a different URL."


RESEARCH_TOOLS = [web_search, fetch_page]

