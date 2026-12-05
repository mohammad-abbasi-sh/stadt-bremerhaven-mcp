"""Live tests — hit the real stadt-bremerhaven.de RSS feeds
and article pages. Cautious: few requests.

Run:  pytest tests/test_live.py -v
Skip: pytest -m "not live"  (or set CASCHYS_SKIP_LIVE=1)
"""
import json
import os
import pathlib
import sys
import unittest

import pytest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "src"))

from stadt_bremerhaven_mcp import server as srv

pytestmark = pytest.mark.live
SKIP = os.environ.get("CASCHYS_SKIP_LIVE") == "1"


@pytest.mark.skipif(SKIP, reason="CASCHYS_SKIP_LIVE=1")
class TestLive(unittest.TestCase):
    def test_latest_live(self):
        out = json.loads(srv.caschys_latest(limit=3))
        self.assertNotIn("error", out)
        self.assertGreaterEqual(out["count"], 1)
        self.assertTrue(all(i["title"] and i["link"] for i in out["items"]))
        self.assertTrue(all(
            i["link"].startswith("https://stadt-bremerhaven.de/")
            for i in out["items"]
        ))
        # Every item carries an author, topics and an image;
        # descriptions are never empty.
        self.assertTrue(all(i["author"] for i in out["items"]))
        self.assertTrue(all(i["topics"] for i in out["items"]))
        self.assertTrue(all(i["image_url"] for i in out["items"]))
        self.assertTrue(all(i["description"] for i in out["items"]))
        print(f"\nLIVE latest: {out['count']} items, first: {out['items'][0]['title']}")

    def test_topic_live(self):
        for topic in ("Google", "apfelmus", "iOS", "e-mobility"):
            out = json.loads(srv.caschys_by_topic(topic, limit=3))
            self.assertNotIn("error", out)
            self.assertGreaterEqual(out["count"], 1)
            print(f"\nLIVE topic {topic}: {out['count']} items")

    def test_topic_invalid_live(self):
        out = json.loads(srv.caschys_by_topic("hamburg", limit=3))
        self.assertIn("error", out)
        out = json.loads(srv.caschys_by_topic("firefox-thunderbird", limit=3))
        self.assertIn("error", out)

    def test_search_live(self):
        out = json.loads(srv.caschys_search_news("YouTube", limit=3))
        self.assertNotIn("error", out)
        self.assertGreaterEqual(out["count"], 1)
        print(f"\nLIVE search 'YouTube': {out['total_results']} hits")

    def test_by_author_live(self):
        # Pick an author from the live feed, then filter by them.
        latest = json.loads(srv.caschys_latest(limit=20))
        self.assertNotIn("error", latest)
        authors = [i["author"] for i in latest["items"] if i["author"]]
        self.assertTrue(authors, "no author on any live feed item")
        out = json.loads(srv.caschys_by_author(authors[0], limit=5))
        self.assertNotIn("error", out)
        self.assertGreaterEqual(out["count"], 1)
        self.assertTrue(all(
            authors[0].casefold() in i["author"].casefold()
            for i in out["items"]
        ))
        print(f"\nLIVE by_author '{authors[0]}': {out['count']} items")

    def test_topics_live(self):
        out = json.loads(srv.caschys_topics())
        self.assertNotIn("error", out)
        self.assertEqual(out["count"], 16)

    def test_get_article_live(self):
        latest = json.loads(srv.caschys_latest(limit=1))
        self.assertNotIn("error", latest)
        url = latest["items"][0]["link"]
        out = json.loads(srv.caschys_get_article(url))
        self.assertNotIn("error", out)
        self.assertTrue(out["title"])
        self.assertGreaterEqual(out["word_count"], 1)
        self.assertFalse(out["paywalled"])
        self.assertFalse(out["teaser_only"])
        print(f"\nLIVE article: {out['title'][:80]} ({out['word_count']} words, kind={out['kind']})")

    def test_health_live(self):
        out = json.loads(srv.caschys_health())
        self.assertEqual(out["status"], "ok")
        print(f"\nLIVE health: {out}")
