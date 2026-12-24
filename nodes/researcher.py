
import os
from urllib.parse import urlsplit, urlunsplit

from dotenv import load_dotenv
from tavily import TavilyClient
from state import BlogState

load_dotenv()

api_key = os.getenv("TAVILY_API_KEY")

if not api_key:
    raise ValueError("TAVILY_API_KEY is missing from .env")

tavily = TavilyClient(api_key=api_key)


OFFICIAL_DOMAINS = {
    "openai.com",
    "anthropic.com",
    "google.com",
    "microsoft.com",
    "langchain.com",
    "docs.langchain.com",
    "ai.google.dev",
    "huggingface.co",
    "python.org",
    "pytorch.org",
    "tensorflow.org",
}

RESEARCH_DOMAINS = {
    "arxiv.org",
    "openreview.net",
    "aclanthology.org",
    "doi.org",
    "proceedings.mlr.press",
    "papers.nips.cc",
    "ieeexplore.ieee.org",
    "dl.acm.org",
    "semanticscholar.org",
}


def normalize_url(url):
    """Normalize URLs to help identify duplicate pages."""

    try:
        parsed = urlsplit(url.strip())

        if parsed.scheme.lower() not in ("http", "https"):
            return ""

        if not parsed.hostname:
            return ""

        return urlunsplit((
            parsed.scheme.lower(),
            parsed.netloc.lower(),
            parsed.path.rstrip("/"),
            parsed.query,
            ""
        ))

    except Exception:
        return ""


def domain_matches(host, trusted_domain):
    """Match a domain or its genuine subdomains."""

    return (
        host == trusted_domain
        or host.endswith("." + trusted_domain)
    )



def classify_source(url):
    """
    Classify a source by its domain.

    A domain can suggest source type, but cannot prove
    that a page contains original research.
    """

    host = (urlsplit(url).hostname or "").lower()

    if host.startswith("www."):
        host = host[4:]

    # Research repositories and academic publishers.
    if any(domain_matches(host, d) for d in RESEARCH_DOMAINS):
        return {
            "source_type": "research_repository",
            "source_priority": 3,
            "is_primary_candidate": True
        }

    # Government websites can provide authoritative information,
    # but individual pages are not automatically primary research.
    if (
        host.endswith(".gov")
        or host.endswith(".gov.uk")
        or host.endswith(".gov.in")
        or host.endswith(".gov.au")
    ):
        return {
            "source_type": "government",
            "source_priority": 2,
            "is_primary_candidate": False
        }

    # Universities publish both original research and summaries.
    if host.endswith(".edu") or host.endswith(".edu.au"):
        return {
            "source_type": "academic_institution",
            "source_priority": 2,
            "is_primary_candidate": False
        }

    # Official vendor documentation.
    if any(domain_matches(host, d) for d in OFFICIAL_DOMAINS):
        return {
            "source_type": "official_vendor",
            "source_priority": 2,
            "is_primary_candidate": False
        }

    if domain_matches(host, "github.com"):
        return {
            "source_type": "code_repository",
            "source_priority": 1,
            "is_primary_candidate": False
        }

    return {
        "source_type": "secondary",
        "source_priority": 0,
        "is_primary_candidate": False
    }



def researcher_node(state: BlogState):

    topic = state["topic"]
    strategy = state.get("research_strategy", {})

    search_query = strategy.get("search_query")

    if not search_query:
        raise ValueError(
            "Research strategy is missing its search_query."
        )

    print("\nResearching topic with Tavily...")
    print("Research query:", search_query)

    response = tavily.search(
        query=search_query,
        search_depth="advanced",
        max_results=10,
        include_answer=False
    )

    results = response.get("results", [])

    candidates = []
    seen_urls = set()

    for result in results:

        original_url = result.get("url", "")
        url = normalize_url(original_url)

        title = result.get("title", "").strip()
        content = result.get("content", "").strip()

        try:
            relevance_score = float(result.get("score") or 0)
        except (TypeError, ValueError):
            relevance_score = 0.0

        if not url or not title or len(content) < 120:
            continue

        if url in seen_urls:
            continue

        seen_urls.add(url)

        hostname = urlsplit(url).hostname or ""
        source_info = classify_source(url)

        candidates.append({
            "title": title,
            "url": url,
            "domain": hostname.lower(),
            "content": content,
            "score": relevance_score,
            "source_type": source_info["source_type"],
            "source_priority": source_info["source_priority"],
            "is_primary_candidate": source_info["is_primary_candidate"]
        })

    # Relevance comes first. Domain prestige must not
    # allow an unrelated page to outrank a relevant page.
    candidates.sort(
        key=lambda item: item["score"],
        reverse=True
    )

    search_results = candidates[:6]

    sources = [
        result["url"]
        for result in search_results
    ]

    print(
        f"\nResearch completed: "
        f"{len(search_results)} useful sources found."
    )

    for index, result in enumerate(search_results, start=1):

        print(
            f"\n[{index}] {result['title']}"
            f"\n    Domain: {result['domain']}"
            f"\n    Type: {result['source_type']}"
            f"\n    Primary-source candidate: "
            f"{result['is_primary_candidate']}"
            f"\n    Relevance: {result['score']:.3f}"
        )

    if not search_results:
        print("Warning: No useful research results were found.")

    return {
        "search_results": search_results,
        "sources": sources
    }
