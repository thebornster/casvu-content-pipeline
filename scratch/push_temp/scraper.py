"""
scraper.py — Stage 1: AI agent scraper

Uses SerpAPI to search for brand signal across the web, fetches each result,
then uses GPT-4o-mini to filter pages by signal quality before passing to builder.

Usage:
    from scraper import scrape_brand

    result = scrape_brand("https://linear.app")
    vc = build_voice_card(
        brand_text=result.brand_text,
        domain=result.domain,
        past_posts=result.past_posts,
    )

Requires:
    pip install requests beautifulsoup4 openai
    SERPAPI_KEY and OPENAI_API_KEY in environment
"""

import os
import re
import time
import json
from dataclasses import dataclass, field
from typing import Optional
from urllib.parse import urlparse, urljoin

import requests
from bs4 import BeautifulSoup
from openai import OpenAI

# ─── CONFIG ──────────────────────────────────────────────────────────────────

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/120.0.0.0 Safari/537.36"
    )
}

REQUEST_TIMEOUT = 8
MAX_CHARS_PER_PAGE = 6000
MAX_BRAND_TEXT_CHARS = 14000
MAX_PAST_POSTS_CHARS = 4000
MAX_RESULTS_PER_QUERY = 5
MAX_PAGES_TO_FETCH = 12
FILTER_MODEL = "gpt-4o-mini"
CRAWL_DELAY = 0.4

SERPAPI_URL = "https://serpapi.com/search"

# ─── SEARCH PASSES ───────────────────────────────────────────────────────────
# Each pass targets a different type of brand signal.
# {brand} and {domain} are replaced at runtime.

SEARCH_PASSES = [
    {
        "label": "brand_core",
        "query": '"{brand}" about mission values OR "{domain}" about',
        "goal": "Find the brand's own words about who they are and what they stand for.",
        "content_type": "brand_text",
    },
    {
        "label": "blog_content",
        "query": 'site:{domain} blog OR site:{domain} articles OR "{brand}" blog post',
        "goal": "Find blog posts or articles written by the brand — strong voice signal.",
        "content_type": "past_posts",
    },
    {
        "label": "social_content",
        "query": '"{brand}" linkedin post OR "{brand}" twitter OR "{brand}" social media',
        "goal": "Find social media posts or embedded content from the brand.",
        "content_type": "past_posts",
    },
    {
        "label": "press_editorial",
        "query": '"{brand}" interview OR "{brand}" founder story OR "{brand}" press',
        "goal": "Find interviews or press coverage where the brand speaks in their own voice.",
        "content_type": "brand_text",
    },
]

# ─── OUTPUT DATACLASS ────────────────────────────────────────────────────────

@dataclass
class ScrapeResult:
    domain: str
    brand_name: str
    brand_text: str
    past_posts: str
    sources: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    pages_fetched: int = 0
    pages_kept: int = 0


# ─── MAIN FUNCTION ───────────────────────────────────────────────────────────

def scrape_brand(
    website_url: str,
    linkedin_url: Optional[str] = None,
    past_posts_manual: Optional[str] = None,
    serpapi_key: Optional[str] = None,
    verbose: bool = True,
) -> ScrapeResult:
    """
    Agent scraper: runs multi-pass web research to extract brand signal.

    Args:
        website_url:        Brand homepage URL.
        linkedin_url:       Optional LinkedIn company page (attempted, may be blocked).
        past_posts_manual:  Optional manually pasted posts, appended to past_posts.
        serpapi_key:        SerpAPI key. Falls back to SERPAPI_KEY env var.
        verbose:            Print progress to stdout.

    Returns:
        ScrapeResult with brand_text and past_posts ready for build_voice_card().
    """
    serpapi_key = serpapi_key or os.environ.get("SERPAPI_KEY")
    if not serpapi_key:
        raise ValueError("SERPAPI_KEY not set. Pass serpapi_key= or set the env var.")

    openai_client = OpenAI(api_key=os.environ["OPENAI_API_KEY"])

    website_url = _normalise_url(website_url)
    domain = _extract_domain(website_url)
    brand_name = _infer_brand_name(domain)

    _log(verbose, f"\n[scraper] Starting agent research for '{brand_name}' ({domain})")
    _log(verbose, f"[scraper] {len(SEARCH_PASSES)} search passes + direct homepage crawl\n")

    brand_text_chunks = []
    past_posts_chunks = []
    sources = []
    warnings = []
    pages_fetched = 0
    pages_kept = 0
    seen_urls = set()

    # ── Step 1: Direct homepage crawl ────────────────────────────────────────
    _log(verbose, "Step 1: Direct homepage crawl")
    hp_chunks, hp_sources, hp_fetched, hp_warnings = _crawl_homepage(
        website_url, domain, verbose
    )
    brand_text_chunks.extend(hp_chunks)
    sources.extend(hp_sources)
    seen_urls.update(hp_sources)
    pages_fetched += hp_fetched
    warnings.extend(hp_warnings)

    # ── Step 1b: LinkedIn ─────────────────────────────────────────────────────
    if linkedin_url:
        linkedin_url = _normalise_url(linkedin_url)
        _log(verbose, f"\nStep 1b: LinkedIn ({linkedin_url})")
        html, err = _fetch(linkedin_url)
        if err:
            msg = f"LinkedIn blocked ({err}) — normal, continuing without it."
            warnings.append(msg)
            _log(verbose, f"  ⚠  {msg}")
        else:
            text = _extract_text(html)
            if text and len(text) > 100:
                brand_text_chunks.append(f"=== LINKEDIN ===\n{text}")
                sources.append(linkedin_url)
                seen_urls.add(linkedin_url)
                pages_fetched += 1
                pages_kept += 1
                _log(verbose, f"  ✓ {len(text.split())} words extracted")
            else:
                warnings.append("LinkedIn returned no readable text — likely a login wall.")
                _log(verbose, "  ⚠  No readable text — login wall likely")

    # ── Step 2: Multi-pass SerpAPI research ──────────────────────────────────
    _log(verbose, f"\nStep 2: Agent research loop")

    for i, search_pass in enumerate(SEARCH_PASSES):
        if pages_fetched >= MAX_PAGES_TO_FETCH:
            _log(verbose, f"\n  Hit fetch limit ({MAX_PAGES_TO_FETCH}), stopping.")
            break

        query = search_pass["query"].format(brand=brand_name, domain=domain)
        label = search_pass["label"]
        goal = search_pass["goal"]
        content_type = search_pass["content_type"]

        _log(verbose, f"\n  Pass {i+1}/{len(SEARCH_PASSES)}: {label}")
        _log(verbose, f"  Query: {query}")

        results = _serpapi_search(query, serpapi_key, num=MAX_RESULTS_PER_QUERY)
        if not results:
            _log(verbose, "  No results.")
            continue

        _log(verbose, f"  {len(results)} results returned — fetching...")

        for result in results:
            if pages_fetched >= MAX_PAGES_TO_FETCH:
                break

            url = result.get("link", "")
            title = result.get("title", "")
            snippet = result.get("snippet", "")

            if not url or url in seen_urls:
                continue
            if _is_blocked_domain(url):
                _log(verbose, f"    skip {_short_url(url)} (blocked domain)")
                continue

            seen_urls.add(url)
            html, err = _fetch(url)
            pages_fetched += 1

            if err:
                _log(verbose, f"    ✗ {_short_url(url)} ({err})")
                continue

            text = _extract_text(html)
            if not text or len(text) < 150:
                _log(verbose, f"    ✗ {_short_url(url)} (no readable text)")
                continue

            # AI filter
            verdict = _filter_page(
                openai_client,
                page_text=text,
                brand_name=brand_name,
                domain=domain,
                goal=goal,
                title=title,
                snippet=snippet,
            )

            if not verdict["keep"]:
                _log(verbose, f"    ✗ {_short_url(url)} — {verdict['reason']}")
                continue

            _log(verbose, f"    ✓ {_short_url(url)} — {verdict['reason']}")

            chunk = f"=== {label.upper()} | {title} | {url} ===\n{text}"
            if content_type == "past_posts" or verdict.get("is_example"):
                past_posts_chunks.append(chunk)
            else:
                brand_text_chunks.append(chunk)

            sources.append(url)
            pages_kept += 1
            time.sleep(CRAWL_DELAY)

    # ── Step 3: Manual past posts ─────────────────────────────────────────────
    if past_posts_manual and past_posts_manual.strip():
        past_posts_chunks.insert(
            0, f"=== MANUAL POSTS (provided by SME) ===\n{past_posts_manual.strip()}"
        )
        _log(verbose, f"\nManual past posts appended: {len(past_posts_manual.split())} words")

    # ── Assemble ──────────────────────────────────────────────────────────────
    if not brand_text_chunks and not past_posts_chunks:
        raise ValueError(
            f"Could not extract any usable brand signal for {domain}. "
            "Check the URL is correct and publicly accessible."
        )

    brand_text = "\n\n".join(brand_text_chunks)
    past_posts = "\n\n".join(past_posts_chunks)

    if len(brand_text) > MAX_BRAND_TEXT_CHARS:
        brand_text = brand_text[:MAX_BRAND_TEXT_CHARS] + "\n[truncated]"
        warnings.append("brand_text truncated to fit LLM context limit.")

    if len(past_posts) > MAX_PAST_POSTS_CHARS:
        past_posts = past_posts[:MAX_PAST_POSTS_CHARS] + "\n[truncated]"
        warnings.append("past_posts truncated to fit LLM context limit.")

    _log(verbose, f"\n[scraper] Complete.")
    _log(verbose, f"  Pages fetched:  {pages_fetched}")
    _log(verbose, f"  Pages kept:     {pages_kept}")
    _log(verbose, f"  brand_text:     {len(brand_text.split())} words")
    _log(verbose, f"  past_posts:     {len(past_posts.split())} words")
    _log(verbose, f"  Sources:        {len(sources)}")
    for w in warnings:
        _log(verbose, f"  ⚠  {w}")

    return ScrapeResult(
        domain=domain,
        brand_name=brand_name,
        brand_text=brand_text,
        past_posts=past_posts,
        sources=sources,
        warnings=warnings,
        pages_fetched=pages_fetched,
        pages_kept=pages_kept,
    )


# ─── HOMEPAGE CRAWLER ────────────────────────────────────────────────────────

VALUABLE_SUBPAGES = [
    "/about", "/about-us", "/company", "/product",
    "/features", "/how-it-works", "/mission", "/values", "/blog",
]

CONTENT_TAGS = ["p", "h1", "h2", "h3", "h4", "li", "blockquote"]
SKIP_TAGS = ["script", "style", "noscript", "nav", "footer", "header", "form"]


def _crawl_homepage(
    website_url: str, domain: str, verbose: bool
) -> tuple[list[str], list[str], int, list[str]]:
    chunks, sources, warnings = [], [], []
    fetched = 0

    html, err = _fetch(website_url)
    fetched += 1

    if err:
        warnings.append(f"Homepage failed: {err}")
        _log(verbose, f"  ✗ Homepage failed: {err}")
        return chunks, sources, fetched, warnings

    text = _extract_text(html)
    if text:
        chunks.append(f"=== HOMEPAGE: {website_url} ===\n{text}")
        sources.append(website_url)
        _log(verbose, f"  ✓ Homepage: {len(text.split())} words")

    subpages = _find_subpages(html, website_url, domain)
    for url in subpages[:3]:
        sub_html, err = _fetch(url)
        fetched += 1
        if err:
            continue
        sub_text = _extract_text(sub_html)
        if sub_text:
            label = url.replace(website_url, "").strip("/").upper() or "PAGE"
            chunks.append(f"=== {label}: {url} ===\n{sub_text}")
            sources.append(url)
            _log(verbose, f"  ✓ /{label.lower()}: {len(sub_text.split())} words")
        time.sleep(CRAWL_DELAY)

    return chunks, sources, fetched, warnings


# ─── AI FILTER ───────────────────────────────────────────────────────────────

def _filter_page(
    client: OpenAI,
    page_text: str,
    brand_name: str,
    domain: str,
    goal: str,
    title: str,
    snippet: str,
) -> dict:
    """
    Ask GPT-4o-mini whether this page has useful brand signal.
    Returns {"keep": bool, "reason": str, "is_example": bool}
    is_example=True routes to past_posts instead of brand_text.
    """
    prompt = f"""You are evaluating whether a web page contains useful brand voice signal for '{brand_name}' ({domain}).

SEARCH GOAL: {goal}

PAGE TITLE: {title}
SNIPPET: {snippet}
PAGE TEXT (first 1500 chars):
{page_text[:1500]}

Decide:
1. Does this page contain signal about how '{brand_name}' communicates — tone, vocabulary, personality, values?
2. Is this page actually about '{brand_name}' (not a competitor, not generic advice)?
3. Is this a post/article written BY the brand (is_example=true) or a static page like About/Features (is_example=false)?

Return JSON only:
{{
  "keep": true or false,
  "reason": "one sentence",
  "is_example": true or false
}}"""

    try:
        resp = client.chat.completions.create(
            model=FILTER_MODEL,
            temperature=0,
            response_format={"type": "json_object"},
            messages=[{"role": "user", "content": prompt}],
        )
        return json.loads(resp.choices[0].message.content)
    except Exception as e:
        # Default keep=True on filter failure — better too much than too little
        return {"keep": True, "reason": f"filter error ({e}), kept by default", "is_example": False}


# ─── SERPAPI ─────────────────────────────────────────────────────────────────

def _serpapi_search(query: str, api_key: str, num: int = 5) -> list[dict]:
    try:
        resp = requests.get(
            SERPAPI_URL,
            params={"q": query, "api_key": api_key, "num": num, "hl": "en", "gl": "us"},
            timeout=10,
        )
        return resp.json().get("organic_results", [])
    except Exception:
        return []


# ─── UTILITIES ───────────────────────────────────────────────────────────────

BLOCKED_DOMAINS = {
    "twitter.com", "x.com", "facebook.com", "instagram.com",
    "tiktok.com", "reddit.com", "quora.com", "pinterest.com", "youtube.com",
}


def _is_blocked_domain(url: str) -> bool:
    d = _extract_domain(url)
    return any(d == bd or d.endswith("." + bd) for bd in BLOCKED_DOMAINS)


def _normalise_url(url: str) -> str:
    url = url.strip()
    if not url.startswith(("http://", "https://")):
        url = "https://" + url
    return url.rstrip("/")


def _extract_domain(url: str) -> str:
    d = urlparse(url).netloc
    return d[4:] if d.startswith("www.") else d


def _infer_brand_name(domain: str) -> str:
    return domain.split(".")[0].capitalize()


def _fetch(url: str) -> tuple[Optional[str], Optional[str]]:
    try:
        resp = requests.get(url, headers=HEADERS, timeout=REQUEST_TIMEOUT)
        return (resp.text, None) if resp.status_code == 200 else (None, f"HTTP {resp.status_code}")
    except requests.exceptions.Timeout:
        return None, "Timeout"
    except Exception as e:
        return None, str(e)


def _extract_text(html: str) -> str:
    soup = BeautifulSoup(html, "html.parser")
    for tag in soup(SKIP_TAGS):
        tag.decompose()

    lines, seen = [], set()
    for tag in soup.find_all(CONTENT_TAGS):
        text = re.sub(r"\s+", " ", tag.get_text(separator=" ", strip=True)).strip()
        if len(text) < 25 or text.lower() in seen:
            continue
        seen.add(text.lower())
        lines.append(text)

    result = "\n".join(lines)
    return result[:MAX_CHARS_PER_PAGE] + "\n[truncated]" if len(result) > MAX_CHARS_PER_PAGE else result


def _find_subpages(html: str, base_url: str, base_domain: str) -> list[str]:
    soup = BeautifulSoup(html, "html.parser")
    found, seen_paths = [], set()
    all_links = [a.get("href", "") for a in soup.find_all("a", href=True)]

    for preferred in VALUABLE_SUBPAGES:
        for href in all_links:
            abs_url = urljoin(base_url, href)
            if _extract_domain(abs_url) != base_domain:
                continue
            path = urlparse(abs_url).path.rstrip("/")
            if path not in seen_paths and (path == preferred or path.endswith(preferred)):
                found.append(abs_url)
                seen_paths.add(path)
                break
    return found


def _short_url(url: str) -> str:
    return url[:70] + "..." if len(url) > 70 else url


def _log(verbose: bool, msg: str) -> None:
    if verbose:
        print(msg)


# ─── CLI ─────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    import sys

    if len(sys.argv) < 2:
        print("Usage: python scraper.py <website_url> [linkedin_url]")
        print("       SERPAPI_KEY and OPENAI_API_KEY must be set in environment")
        sys.exit(1)

    result = scrape_brand(sys.argv[1], linkedin_url=sys.argv[2] if len(sys.argv) > 2 else None)

    domain_clean = result.domain.replace(".", "_")
    with open(f"{domain_clean}_brand_text.txt", "w") as f:
        f.write(result.brand_text)
    with open(f"{domain_clean}_past_posts.txt", "w") as f:
        f.write(result.past_posts)

    print(f"\nSaved {domain_clean}_brand_text.txt and {domain_clean}_past_posts.txt")
    print(f"Sources scraped: {json.dumps(result.sources, indent=2)}")