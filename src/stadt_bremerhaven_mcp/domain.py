"""Domain logic: shape stadt-bremerhaven.de's official RSS feeds
and article pages into compact dicts (stdlib only).

Data source: the official WordPress RSS feeds (no key, no
login) — main feed https://stadt-bremerhaven.de/feed/
(20 items, newest first, channel title "Caschys Blog")
and the sixteen topic feeds
https://stadt-bremerhaven.de/category/<slug>/feed/
(20 items each) — plus article pages, whose full text
comes from the server-rendered <article> paragraphs
(verified live 2026-12-05: a YouTube article yields
5 body paragraphs / 271 words, an OpenLeaf article
6 body paragraphs / 285 words).

The sixteen topics, label -> slug (verified live
2026-12-05 — slugs are NOT always the label lowercased):
Android -> android, Apple -> apfelmus, Backup & Security
-> backup-security, Firefox & Thunderbird -> firefox,
Games -> games, Google -> google, Hardware -> hardware,
Internet -> internet, iOS -> ipad, Linux -> linux,
Mobile -> mobile, Mobility -> e-mobility, Smart Home
-> smart-home, Software & Co -> software-co,
Streaming -> streaming, Windows -> windows.

Honest limitations (verified live 2026-12-05):
- Feed items carry a title, a link (no .html suffix),
  a dc:creator author (on all 20 main-feed items), several
  <category> names (the topics), an RFC822 pubDate and a
  description that is HTML: a <div> with the featured
  <img>, then the lede text, then a tail starting
  "Zum Beitrag: <title> Dir gefällt, was wir machen? ..."
  The teaser is the stripped text BEFORE "Zum Beitrag:".
  The feeds carry NO content:encoded and NO enclosure —
  the image URL is the first <img> src in the description.
- The wp-json API is HTTP 403 — it is never used.
- Traps: /category/apple/feed/, /category/ios/feed/,
  /category/mobility/feed/ and
  /category/firefox-thunderbird/feed/ all return HTTP 200
  with 0 items — the wrong slugs. They are never exposed
  as topics; validate_topic rejects them.
- Article pages carry a JSON-LD NewsArticle block but NO
  articleBody key (keys: headline, datePublished ISO with
  +01:00, author {Person, name}, description,
  articleSection list, image, url) — the body is read
  from the <article> paragraphs. The chrome paragraphs
  are dropped: the first <p> is the byline blob
  "von Carsten Knobloch 5. Dez. 2026 | 0" (kept as the
  author when JSON-LD is missing), empty <p>s, and the
  last <p> is the affiliate note ("Hinweis: Dieser Artikel
  enthält Affiliate-Links. ...", 183 chars). Identical
  paragraphs are de-duplicated. No <h2> appeared in the
  sampled articles. The date prefers the JSON-LD
  datePublished; the fallback is the <time
  datetime="2026-12-05 11:30"> tag (Europe/Berlin local,
  no timezone). The teaser is the JSON-LD description,
  else the meta description, else the first body paragraph.
- NO PAYWALL on this site: it is a free blog ("Free to
  read"). The word "Abo" appearing in body text is just
  the word "Musik-Abo" — NOT a paywall marker. There is
  no paywall branch: a page with no usable body raises
  ValueError, never a fabricated paywall claim.
"""
from __future__ import annotations

import html
import json
import re
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from urllib.parse import urlparse
from zoneinfo import ZoneInfo

BASE = "https://stadt-bremerhaven.de"
MAIN_FEED = f"{BASE}/feed/"
TOPIC_FEEDS = {
    "android": f"{BASE}/category/android/feed/",
    "apfelmus": f"{BASE}/category/apfelmus/feed/",
    "backup-security": f"{BASE}/category/backup-security/feed/",
    "firefox": f"{BASE}/category/firefox/feed/",
    "games": f"{BASE}/category/games/feed/",
    "google": f"{BASE}/category/google/feed/",
    "hardware": f"{BASE}/category/hardware/feed/",
    "internet": f"{BASE}/category/internet/feed/",
    "ipad": f"{BASE}/category/ipad/feed/",
    "linux": f"{BASE}/category/linux/feed/",
    "mobile": f"{BASE}/category/mobile/feed/",
    "e-mobility": f"{BASE}/category/e-mobility/feed/",
    "smart-home": f"{BASE}/category/smart-home/feed/",
    "software-co": f"{BASE}/category/software-co/feed/",
    "streaming": f"{BASE}/category/streaming/feed/",
    "windows": f"{BASE}/category/windows/feed/",
}
TOPIC_LABELS = {
    "android": "Android",
    "apfelmus": "Apple",
    "backup-security": "Backup & Security",
    "firefox": "Firefox & Thunderbird",
    "games": "Games",
    "google": "Google",
    "hardware": "Hardware",
    "internet": "Internet",
    "ipad": "iOS",
    "linux": "Linux",
    "mobile": "Mobile",
    "e-mobility": "Mobility",
    "smart-home": "Smart Home",
    "software-co": "Software & Co",
    "streaming": "Streaming",
    "windows": "Windows",
}
TOPICS = tuple(TOPIC_FEEDS)
# Feeds searched by caschys_search_news / caschys_by_author:
# main + all topic feeds (17 x 20 items; topic feeds carry
# distinct items per topic, the main feed overlaps them).
SEARCH_FEEDS = (MAIN_FEED, *TOPIC_FEEDS.values())
BERLIN_TZ = ZoneInfo("Europe/Berlin")


def validate_limit(limit: int) -> int:
    """Clamp/validate the page size (feeds carry 20 items)."""
    if not 1 <= limit <= 20:
        raise ValueError(f"limit out of range: {limit} (expected 1..20)")
    return limit


def validate_topic(topic: str) -> str:
    """Topic slug, case-insensitively, matched against the
    LABEL first, then the slug: "Apple", "apfelmus" and
    "APPLE" all -> "apfelmus"; "iOS" -> "ipad";
    "Mobility" -> "e-mobility"; "Firefox & Thunderbird"
    -> "firefox". The input is matched against labels
    (casefold) first, then slugs — so a user typing
    "apple" means the Apple topic, even though "apple"
    is NOT a valid slug (the real slug is "apfelmus").
    The traps /category/apple/feed/, /category/ios/feed/,
    /category/mobility/feed/ and
    /category/firefox-thunderbird/feed/ all return HTTP 200
    with 0 items (verified live 2026-12-05) — they are
    never valid topics and are rejected here."""
    key = (topic or "").strip().casefold()
    for slug, label in TOPIC_LABELS.items():
        if key == label.casefold():
            return slug
    if key in TOPIC_FEEDS:
        return key
    raise ValueError(
        "unknown topic: "
        f"{topic!r} (expected one of {', '.join(TOPIC_LABELS.values())} "
        f"or {', '.join(TOPICS)})"
    )


_TAG_RE = re.compile(r"<[^>]+>")
_IMG_TAG_RE = re.compile(r"<img\b[^>]*>", re.I)
_IMG_SRC_RE = re.compile(r'\ssrc="([^"]+)"', re.I)


def _strip_tags(raw: str) -> str:
    text = _TAG_RE.sub("", raw)
    text = html.unescape(text)
    return re.sub(r"\s+", " ", text).strip()


def _rfc822(date_text: str) -> str | None:
    if not date_text:
        return None
    try:
        dt = parsedate_to_datetime(date_text.strip())
        if dt is None:
            return None
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt.astimezone(timezone.utc).isoformat()
    except (ValueError, TypeError):
        return None


def _german_datetime(date_text: str) -> str | None:
    """'2026-12-05T11:30:16+01:00' (the JSON-LD datePublished
    form) or '2026-12-05 11:30' (the <time datetime> form on
    stadt-bremerhaven.de pages, Europe/Berlin local, no
    timezone) or an ISO datetime such as
    '2026-12-04T10:37:49Z' -> UTC ISO string."""
    if not date_text:
        return None
    text = date_text.strip()
    if "T" in text:
        try:
            dt = datetime.fromisoformat(text.replace("Z", "+00:00"))
        except ValueError:
            return None
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=BERLIN_TZ)
        return dt.astimezone(timezone.utc).isoformat()
    for fmt in ("%Y-%m-%d %H:%M", "%d.%m.%Y, %H:%M Uhr"):
        try:
            dt = datetime.strptime(text, fmt)
        except ValueError:
            continue
        return dt.replace(tzinfo=BERLIN_TZ).astimezone(timezone.utc).isoformat()
    return None


def _local(tag: str) -> str:
    return tag.rsplit("}", 1)[-1]


def canonical_link(link: str) -> str:
    """Strip tracking query params from a feed link."""
    parsed = urlparse(link)
    return f"{parsed.scheme}://{parsed.netloc}{parsed.path}"


def _teaser_from_description(raw_html: str) -> str:
    """The feed description is HTML: a <div> with the
    featured <img>, then the lede text, then a tail
    starting "Zum Beitrag: <title> Dir gefällt, was wir
    machen? ..." — the teaser is the stripped text
    BEFORE "Zum Beitrag:" (the lede, usually ending in
    "..."). Falls back to the whole stripped text when
    the marker is absent."""
    text = _strip_tags(raw_html or "")
    marker = "Zum Beitrag:"
    if marker in text:
        text = text.split(marker, 1)[0].strip()
    return text


def _image_from_description(raw_html: str) -> str:
    """The first <img> src in the feed description HTML
    (the featured image). The <img> tag carries an onerror
    attribute whose value contains a single-quoted
    this.src='...404bild.jpg...' — the regex requires a
    whitespace before src= and double quotes, so it picks
    the real src attribute, never the onerror fallback."""
    if not raw_html:
        return ""
    m = _IMG_TAG_RE.search(raw_html)
    if not m:
        return ""
    src = _IMG_SRC_RE.search(m.group(0))
    return (src.group(1).strip() if src else "")


def compact_item(item: ET.Element) -> dict | None:
    """One RSS <item>: title, canonical link, teaser (the
    stripped description text before "Zum Beitrag:"),
    publish time, topics (the <category> names), author
    (dc:creator, "" when absent) and image_url (first
    <img> src in the description, "" when absent).

    Returns None for off-site links (none seen in the
    feeds as of 2026-12-05 — all 20 sampled links are
    stadt-bremerhaven.de — but the guard stays) and for
    the channel's own home-page link.
    """
    link = ""
    for child in item:
        if _local(child.tag) == "link" and (child.text or "").strip():
            link = canonical_link(child.text.strip())
            break
    if not link.startswith("https://stadt-bremerhaven.de/"):
        return None
    if urlparse(link).path.rstrip("/") in ("", "/"):
        return None
    title = ""
    description_raw = ""
    published = None
    author = ""
    topics: list[str] = []
    for child in item:
        name = _local(child.tag)
        if name == "title":
            title = html.unescape((child.text or "").strip())
        elif name == "description":
            description_raw = child.text or ""
        elif name == "pubDate":
            published = _rfc822(child.text or "")
        elif name == "creator":
            author = html.unescape((child.text or "").strip())
        elif name == "category":
            cat = html.unescape((child.text or "").strip())
            if cat:
                topics.append(cat)
    description = _teaser_from_description(description_raw)
    if not title:
        title = description
    return {
        "title": title,
        "link": link,
        "description": description,
        "published": published,
        "topics": topics,
        "author": author,
        "image_url": _image_from_description(description_raw),
    }


def parse_rss(xml_text: str) -> dict:
    """Parse a stadt-bremerhaven.de RSS feed into
    {feed_title, count, items}. Raises ValueError on
    malformed XML or a non-RSS document."""
    try:
        root = ET.fromstring(xml_text)
    except ET.ParseError as e:
        raise ValueError(f"invalid RSS XML: {e}") from e
    if _local(root.tag) != "rss":
        raise ValueError("unexpected feed shape: no <rss> element")
    channel = root.find("channel")
    if channel is None:
        raise ValueError("unexpected feed shape: no <channel> element")
    title_elem = channel.find("title")
    feed_title = (
        html.unescape((title_elem.text or "").strip())
        if title_elem is not None
        else ""
    )
    items = []
    for item in channel.findall("item"):
        compacted = compact_item(item)
        if compacted is not None:
            items.append(compacted)
    return {
        "feed_title": feed_title,
        "count": len(items),
        "items": items,
    }


def topics_directory() -> list:
    """The topics with their official feed URLs — static
    (the feeds carry category names but no canonical
    label->slug mapping to derive this from live)."""
    return [
        {
            "slug": slug,
            "label": TOPIC_LABELS[slug],
            "feed": TOPIC_FEEDS[slug],
        }
        for slug in TOPICS
    ]


_H1_RE = re.compile(r"<h1[^>]*>(.*?)</h1>", re.S | re.I)
_TIME_RE = re.compile(r'<time[^>]*datetime="([^"]+)"', re.I)
_ARTICLE_OPEN_RE = re.compile(r"<article\b[^>]*>", re.S | re.I)
_JSONLD_RE = re.compile(
    r'<script[^>]*type="application/ld\+json"[^>]*>(.*?)</script>',
    re.S | re.I,
)
_META_DESC_RE = re.compile(
    r'<meta[^>]*name="description"[^>]*content="([^"]*)"',
    re.S | re.I,
)
_META_DESC_RE2 = re.compile(
    r'<meta[^>]*content="([^"]*)"[^>]*name="description"',
    re.S | re.I,
)
# First <p> of an article: the byline blob, e.g.
# "von Carsten Knobloch 5. Dez. 2026 | 0" — dropped from
# the body (kept as the fallback author).
_BYLINE_RE = re.compile(r"^von\s+.+\s\|\s*\d+\s*$")
_BYLINE_NAME_RE = re.compile(
    r"^von\s+(.+?)\s+\d{1,2}\.\s+\w+\.\s+\d{4}\s*\|\s*\d+\s*$"
)
# Last <p> of an article: the affiliate note (183 chars),
# dropped from the body.
_AFFILIATE_PREFIX = "Hinweis: Dieser Artikel enthält Affiliate-Links"


def _article_block(html_text: str) -> str:
    """The <article> block, found by depth-counting <article>
    tags. Returns "" when there is no such block."""
    m = _ARTICLE_OPEN_RE.search(html_text)
    if not m:
        return ""
    start = m.start()
    depth = 0
    for mm in re.finditer(r"</?article\b", html_text[start:]):
        if mm.group(0) == "<article":
            depth += 1
        else:
            depth -= 1
            if depth == 0:
                return html_text[start:start + mm.end()]
    return html_text[start:]


def _json_ld(html_text: str) -> dict:
    """The JSON-LD NewsArticle block (headline,
    datePublished, author {Person, name}, description,
    articleSection list) — {} when absent. Picks the
    block whose @type is NewsArticle when several
    ld+json scripts exist."""
    fallback: dict = {}
    for m in _JSONLD_RE.finditer(html_text):
        try:
            data = json.loads(m.group(1).strip())
        except (ValueError, TypeError):
            continue
        if isinstance(data, list):
            blocks = data
        elif isinstance(data, dict):
            blocks = [data]
        else:
            continue
        for block in blocks:
            if not isinstance(block, dict):
                continue
            if block.get("@type") == "NewsArticle":
                return block
            if not fallback:
                fallback = block
    return fallback


def _ssr_body(html_text: str) -> tuple[str, str]:
    """Body text from the page's <article> paragraphs, in
    document order, plus the byline author.

    Drops the chrome paragraphs: the first <p>, the byline
    blob "von Carsten Knobloch 5. Dez. 2026 | 0" (kept as
    the fallback author), empty <p>s, and the last <p>,
    the affiliate note ("Hinweis: Dieser Artikel enthält
    Affiliate-Links. ..."). De-duplicates identical
    paragraphs. Returns (body, author).

    Raises ValueError when no usable body paragraphs are
    found. There is NO paywall branch on this site — it
    is a free blog — so a page with no usable body raises,
    never a fabricated paywall claim.
    """
    block = _article_block(html_text)
    if not block:
        raise ValueError(
            "no article text found on this page (no <article> block)"
        )
    paras: list[str] = []
    seen: set[str] = set()
    author = ""
    for pm in re.finditer(r"<p[^>]*>(.*?)</p>", block, re.S | re.I):
        text = _strip_tags(pm.group(1))
        if not text:
            continue
        if _BYLINE_RE.match(text):
            if not author:
                name_m = _BYLINE_NAME_RE.match(text)
                author = (
                    name_m.group(1).strip()
                    if name_m
                    else text[len("von "):].strip()
                )
            continue
        if text.startswith(_AFFILIATE_PREFIX):
            continue  # affiliate note, not article text
        if text in seen:
            continue  # repeated paragraph
        seen.add(text)
        paras.append(text)
    body = "\n\n".join(paras).strip()
    if not body:
        raise ValueError(
            "no article text found on this page (the <article> body is "
            "empty after filtering)"
        )
    return body, author


def _meta_description(html_text: str) -> str:
    for rx in (_META_DESC_RE, _META_DESC_RE2):
        m = rx.search(html_text)
        if m:
            return html.unescape(m.group(1)).strip()
    return ""


def parse_article(html_text: str, url: str = "") -> dict:
    """Extract the article from a stadt-bremerhaven.de page.

    The body comes from the <article> paragraphs (the
    byline blob, empty paragraphs and the affiliate note
    are filtered out); the headline is the JSON-LD headline
    (else the <h1>), the date the JSON-LD datePublished
    (else the <time datetime> tag, Europe/Berlin local),
    the author the JSON-LD author.name (else the byline
    name), the teaser the JSON-LD description (else the
    meta description, else the first body paragraph), the
    topics the JSON-LD articleSection list. Returns
    {title, description, body, author, published, topics,
    word_count, teaser_only, kind, paywalled}. Raises
    ValueError when no usable text is found. NO paywall
    branch: this is a free blog — paywalled is always
    False and teaser_only always False.
    """
    ld = _json_ld(html_text)
    article_html = _article_block(html_text) or html_text
    title = ""
    if isinstance(ld, dict):
        title = html.unescape(str(ld.get("headline") or "").strip())
    if not title:
        h1 = _H1_RE.search(article_html)
        title = _strip_tags(h1.group(1)) if h1 else ""
    if not title:
        title_match = re.search(
            r"<title[^>]*>(.*?)</title>", html_text, re.S | re.I
        )
        if title_match:
            title = _strip_tags(title_match.group(1))
    body, byline_author = _ssr_body(html_text)
    author = ""
    if isinstance(ld, dict):
        raw_author = ld.get("author")
        if isinstance(raw_author, dict):
            author = html.unescape(
                str(raw_author.get("name") or "").strip()
            )
        elif isinstance(raw_author, str):
            author = html.unescape(raw_author.strip())
    if not author:
        author = byline_author
    published = None
    if isinstance(ld, dict) and ld.get("datePublished"):
        published = _german_datetime(str(ld["datePublished"]))
    if not published:
        time_m = _TIME_RE.search(article_html) or _TIME_RE.search(html_text)
        if time_m:
            published = _german_datetime(time_m.group(1)) or _rfc822(
                time_m.group(1)
            )
    topics: list[str] = []
    if isinstance(ld, dict):
        raw_topics = ld.get("articleSection")
        if isinstance(raw_topics, list):
            topics = [
                html.unescape(str(t).strip())
                for t in raw_topics
                if str(t).strip()
            ]
        elif isinstance(raw_topics, str) and raw_topics.strip():
            topics = [html.unescape(raw_topics.strip())]
    # The teaser is the JSON-LD description (the full lede,
    # usually ending in "..."); the meta description is a
    # truncated version of the same text; fall back to the
    # first body paragraph.
    description = ""
    if isinstance(ld, dict) and ld.get("description"):
        description = html.unescape(str(ld["description"]).strip())
    if not description:
        description = _meta_description(html_text)
    if not description:
        description = body.split("\n\n", 1)[0] if body else ""
    return {
        "title": title,
        "description": description,
        "body": body,
        "author": author,
        "published": published,
        "topics": topics,
        "word_count": len(body.split()),
        "teaser_only": False,
        "kind": "article",
        "paywalled": False,
    }


def search_items(items: list, query: str) -> list:
    """Case-insensitive substring match over title +
    description + topics + author."""
    q = (query or "").strip().casefold()
    if not q:
        raise ValueError("query must not be empty")
    return [
        it for it in items
        if q in (it.get("title") or "").casefold()
        or q in (it.get("description") or "").casefold()
        or any(q in (t or "").casefold() for t in (it.get("topics") or []))
        or q in (it.get("author") or "").casefold()
    ]


def filter_by_author(items: list, author: str) -> list:
    """Case-insensitive substring match over the dc:creator
    author field."""
    q = (author or "").strip().casefold()
    if not q:
        raise ValueError("author must not be empty")
    return [
        it for it in items
        if q in (it.get("author") or "").casefold()
    ]


def dedupe_sort(items: list) -> list:
    """De-duplicate by canonical link, newest first (empty publish
    time sorts last)."""
    seen: dict[str, dict] = {}
    order: list[dict] = []
    for it in items:
        if it["link"] not in seen:
            seen[it["link"]] = it
            order.append(it)
    order.sort(key=lambda it: it.get("published") or "", reverse=True)
    return order
