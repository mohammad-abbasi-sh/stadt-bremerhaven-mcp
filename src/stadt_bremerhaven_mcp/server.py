"""MCP server: unofficial read-only access to
stadt-bremerhaven.de, Caschys Blog — the German tech blog
by Carsten Knobloch, running since 2005 — via its official
RSS feeds (no key, no login) and article pages (full text
from the server-rendered <article> paragraphs)."""
from __future__ import annotations

import json
import sys
from datetime import datetime, timezone

from mcp.server.fastmcp import FastMCP

from . import domain as _dom
from . import http as _http

INSTRUCTIONS = """\
Unofficial read-only MCP server for stadt-bremerhaven.de,
Caschys Blog — the German tech blog by Carsten Knobloch,
running since 2005, daily German tech news (Smart Home,
Apple, Android, Streaming, Software, Hardware) — via its
official RSS feeds (no key, no login) and article pages.
The latest news (the main feed, 20 items, newest first),
news by topic (Android, Apple, Backup & Security, Firefox
& Thunderbird, Games, Google, Hardware, Internet, iOS,
Linux, Mobile, Mobility, Smart Home, Software & Co,
Streaming, Windows — the sixteen topic feeds, 20 items
each), keyword search across the main + topic feeds
(title + teaser + topics + author), news by author (the
feeds' dc:creator field), the topics directory, and full
article text (the server-rendered <article> paragraphs —
a YouTube article sampled 5 paragraphs / 271 words, an
OpenLeaf article 6 paragraphs / 285 words — with the
byline blob, empty paragraphs and the affiliate note
filtered out; the teaser comes from the JSON-LD
description). Feed items carry an author (dc:creator, on
all 20 main-feed items), several category names (the
topics) and an image (the first <img> in the description);
they carry no content:encoded and no enclosure. The
teaser is the description text before "Zum Beitrag:".
No JSON-LD articleBody exists on stadt-bremerhaven.de
pages; the date comes from the JSON-LD datePublished
(fallback: the <time datetime> tag). The wp-json API is
HTTP 403 and is never used. No paywall on this site —
it is a free blog ("Free to read"); the word "Abo" in
body text is just the word "Musik-Abo", not a paywall
marker. Built by Mohammad Abbasi \
(mohammad-abbasi-sh) — https://almanibama.ir · https://mabbasi.ir \
— Germany MCP factory.\
"""


_SOURCE = "stadt-bremerhaven.de"
_DISCLAIMER = "Unofficial read-only data from stadt-bremerhaven.de's public RSS feeds and article pages; verify on the site before acting on it."


def _envelope() -> dict:
    return {
        "fetched_at": datetime.now(timezone.utc).isoformat(),
        "source": _SOURCE,
        "disclaimer": _DISCLAIMER,
    }


def _ok(payload: dict) -> str:
    return json.dumps({**_envelope(), **payload}, ensure_ascii=False)


def _err(e: Exception) -> str:
    return _ok({"error": str(e)})


mcp = FastMCP("stadt-bremerhaven-mcp", instructions=INSTRUCTIONS)


def _feed_items(url: str) -> dict:
    parsed = _dom.parse_rss(_http.fetch_feed(url))
    merged = _dom.dedupe_sort(parsed["items"])
    return {
        "feed_title": parsed["feed_title"],
        "total_results": len(merged),
        "items": merged,
    }


def _feed_page(url: str, limit: int) -> dict:
    data = _feed_items(url)
    return {
        "feed_title": data["feed_title"],
        "total_results": data["total_results"],
        "count": min(limit, data["total_results"]),
        "items": data["items"][:limit],
    }


def _search_all_feeds() -> list:
    all_items: list = []
    for url in _dom.SEARCH_FEEDS:
        all_items.extend(_feed_items(url)["items"])
    return _dom.dedupe_sort(all_items)


@mcp.tool()
def caschys_latest(limit: int = 10) -> str:
    """Top Caschys Blog news (the official main RSS feed, 20
    items), newest first. limit: 1..20 (default 10). Every
    item carries a title, a per-article link for
    caschys_get_article, a teaser (the description text
    before "Zum Beitrag:"), the topics (the <category>
    names: Android, Apple, Backup & Security, Firefox &
    Thunderbird, Games, Google, Hardware, Internet, iOS,
    Linux, Mobile, Mobility, Smart Home, Software & Co,
    Streaming, Windows), the author (dc:creator — on all
    20 main-feed items), an image URL (the first <img> in
    the description) and publish time. The feed carries no
    content:encoded and no enclosure."""
    try:
        lim = _dom.validate_limit(limit)
        out = _feed_page(_dom.MAIN_FEED, lim)
    except (_http.CaschysError, ValueError) as e:
        return _err(e)
    return _ok(out)


@mcp.tool()
def caschys_by_topic(topic: str, limit: int = 10) -> str:
    """Latest Caschys Blog news from one topic (the official
    topic RSS feed, 20 items).
    topic: a topic label or slug — "Android", "Apple"
    ("apfelmus"), "Backup & Security" ("backup-security"),
    "Firefox & Thunderbird" ("firefox"), "Games", "Google",
    "Hardware", "Internet", "iOS" ("ipad"), "Linux",
    "Mobile", "Mobility" ("e-mobility"), "Smart Home"
    ("smart-home"), "Software & Co" ("software-co"),
    "Streaming", "Windows" — case-insensitive, label or
    slug. The slugs are NOT always the label lowercased:
    "apple" is the label, the slug is "apfelmus"; "ios"
    is the label, the slug is "ipad"; "mobility" is the
    label, the slug is "e-mobility". The wrong slugs
    "apple", "ios", "mobility" and "firefox-thunderbird"
    return HTTP 200 with 0 items and are rejected.
    limit: 1..20 (default 10). Same item shape as
    caschys_latest."""
    try:
        if not (topic or "").strip():
            return _ok({"error": "topic must not be empty"})
        key = _dom.validate_topic(topic)
        lim = _dom.validate_limit(limit)
        out = _feed_page(_dom.TOPIC_FEEDS[key], lim)
        out["topic"] = _dom.TOPIC_LABELS[key]
    except (_http.CaschysError, ValueError) as e:
        return _err(e)
    return _ok(out)


@mcp.tool()
def caschys_search_news(query: str, limit: int = 10) -> str:
    """Search Caschys Blog news by keyword (title + teaser +
    topics + author) across the official main RSS feed and
    the sixteen topic feeds. query: free text, e.g.
    "YouTube" or "iPad". limit: 1..20 (default 10).
    Newest first, de-duplicated by link."""
    try:
        if not (query or "").strip():
            return _ok({"error": "query must not be empty"})
        lim = _dom.validate_limit(limit)
        merged = _search_all_feeds()
        found = _dom.search_items(merged, query.strip())
        out = {
            "query": query.strip(),
            "total_results": len(found),
            "count": min(lim, len(found)),
            "items": found[:lim],
        }
    except (_http.CaschysError, ValueError) as e:
        return _err(e)
    return _ok(out)


@mcp.tool()
def caschys_by_author(author: str, limit: int = 10) -> str:
    """Latest Caschys Blog news by one author (the feeds'
    dc:creator field) across the official main RSS feed and
    the sixteen topic feeds. author: free text, e.g.
    "Carsten Knobloch" (substring match, case-insensitive).
    limit: 1..20 (default 10). Newest first, de-duplicated
    by link. All 20 main-feed items carry an author."""
    try:
        if not (author or "").strip():
            return _ok({"error": "author must not be empty"})
        lim = _dom.validate_limit(limit)
        merged = _search_all_feeds()
        found = _dom.filter_by_author(merged, author.strip())
        out = {
            "author": author.strip(),
            "total_results": len(found),
            "count": min(lim, len(found)),
            "items": found[:lim],
        }
    except (_http.CaschysError, ValueError) as e:
        return _err(e)
    return _ok(out)


@mcp.tool()
def caschys_topics() -> str:
    """The Caschys Blog topics with their official RSS feed
    URLs — Android, Apple, Backup & Security, Firefox &
    Thunderbird, Games, Google, Hardware, Internet, iOS,
    Linux, Mobile, Mobility, Smart Home, Software & Co,
    Streaming, Windows. Use caschys_by_topic to read one
    topic's stories. (Static directory: the feeds carry
    category names but no canonical label->slug mapping
    to derive this from live.)"""
    out = {
        "total_results": len(_dom.topics_directory()),
        "count": len(_dom.topics_directory()),
        "topics": _dom.topics_directory(),
    }
    return _ok(out)


@mcp.tool()
def caschys_get_article(url: str) -> str:
    """Full text of one stadt-bremerhaven.de article page
    (the server-rendered <article> paragraphs — the byline
    blob, empty paragraphs and the affiliate note are
    filtered out; the teaser comes from the JSON-LD
    description). url: a stadt-bremerhaven.de article URL,
    e.g. from caschys_latest
    (/youtube-schlechte-nachrichten-fuer-reine-ki-musik/).
    Returns title, publish time, author (JSON-LD
    author.name, e.g. "Carsten Knobloch"), topics (the
    JSON-LD articleSection list), body text and its word
    count. stadt-bremerhaven.de pages carry no JSON-LD
    articleBody. No paywall on this site — it is a free
    blog. Feed URLs, the home page and off-site links are
    refused. Nothing is ever fabricated."""
    try:
        if not (url or "").strip():
            return _ok({"error": "url must not be empty"})
        url = url.strip()
        article = _dom.parse_article(_http.fetch_article(url), url)
        out = {
            "url": url,
            "title": article["title"],
            "author": article["author"],
            "published": article["published"],
            "topics": article["topics"],
            "kind": article["kind"],
            "teaser_only": article["teaser_only"],
            "paywalled": article["paywalled"],
            "word_count": article["word_count"],
            "body": article["body"],
            "description": article["description"],
            "note": "",
        }
    except (_http.CaschysError, ValueError) as e:
        return _err(e)
    return _ok(out)


@mcp.tool()
def caschys_health() -> str:
    """Check whether the stadt-bremerhaven.de RSS feed is
    reachable right now.

    Returns status ok (HTTP 200), blocked (HTTP 403/429 — bot wall
    or rate limit) or error, plus the HTTP status and the probed
    URL. One polite request; it does not fetch any listings."""
    return _ok(_http.health_check())


def main() -> None:
    mcp.run()


if __name__ == "__main__":
    sys.exit(main())
