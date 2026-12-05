"""Offline tests — parse the recorded stadt-bremerhaven.de
fixtures only, no network.

Run:  pytest tests/test_domain.py -v
"""
import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "src"))

from stadt_bremerhaven_mcp import domain as dom

FIX = pathlib.Path(__file__).resolve().parent / "fixtures"


def _read(name: str) -> str:
    return (FIX / name).read_text(encoding="utf-8")


class TestParseRss(unittest.TestCase):
    def setUp(self):
        self.feed = dom.parse_rss(_read("feed.xml"))
        self.items = self.feed["items"]

    def test_feed_shape(self):
        # 20 items in the XML; the channel <link> is not an item.
        self.assertEqual(self.feed["count"], 20)
        self.assertEqual(len(self.items), 20)
        self.assertEqual(self.feed["feed_title"], "Caschys Blog")

    def test_first_item_fields(self):
        first = self.items[0]
        self.assertEqual(
            first["title"],
            "YouTube: Schlechte Nachrichten für reine KI-Musik",
        )
        self.assertEqual(
            first["link"],
            "https://stadt-bremerhaven.de/"
            "youtube-schlechte-nachrichten-fuer-reine-ki-musik/",
        )
        # The teaser is the description text BEFORE
        # "Zum Beitrag:" (the lede, ending in "...").
        self.assertEqual(
            first["description"],
            "YouTube zieht bei KI-generierter Musik die "
            "Daumenschrauben an und hat gleich drei Änderungen "
            "angekündigt. Echte Musiker sollen besser vor "
            "Stimmklonen geschützt werden, gleichzeitig will "
            "man verhindern,...",
        )
        self.assertNotIn("Zum Beitrag:", first["description"])
        self.assertEqual(first["published"], "2026-12-05T10:30:16+00:00")
        self.assertEqual(first["topics"], ["Google", "Streaming"])
        self.assertEqual(first["author"], "Carsten Knobloch")
        self.assertEqual(
            first["image_url"],
            "https://stadt-bremerhaven.de/wp-content/uploads/"
            "2025/02/youtube-720x405.jpg",
        )

    def test_second_item_fields(self):
        second = self.items[1]
        self.assertEqual(
            second["title"],
            "Das Unternehmen hinter Thunderbird benennt sich um",
        )
        self.assertEqual(
            second["link"],
            "https://stadt-bremerhaven.de/"
            "das-unternehmen-hinter-thunderbird-benennt-sich-um/",
        )
        self.assertEqual(
            second["description"],
            "Aus Raider wird Twix, sonst ändert sich nix. Die "
            "MZLA Technologies Corporation ist der bisherige "
            "Name der Firma hinter dem Mailclient Thunderbird. "
            "Sie ist eine Tochter...",
        )
        self.assertEqual(second["author"], "Benjamin Mamerow")
        self.assertEqual(
            second["image_url"],
            "https://stadt-bremerhaven.de/wp-content/uploads/"
            "2023/05/thunderbird_-720x376.jpg",
        )

    def test_authors_and_images(self):
        # All 20 items carry a dc:creator author and a
        # featured image in the description.
        self.assertEqual(
            sum(1 for i in self.items if i["author"]), 20
        )
        self.assertEqual(
            sum(1 for i in self.items if i["image_url"]), 20
        )
        # Four authors in this feed: Carsten Knobloch 14,
        # André Westphal 3, Felix Frank 2, Benjamin Mamerow 1.
        authors = {i["author"] for i in self.items}
        self.assertEqual(
            authors,
            {"Carsten Knobloch", "André Westphal",
             "Felix Frank", "Benjamin Mamerow"},
        )

    def test_descriptions_never_empty(self):
        self.assertTrue(all(i["description"] for i in self.items))
        # No teaser ever leaks the "Zum Beitrag:" tail.
        self.assertTrue(all(
            "Zum Beitrag:" not in i["description"]
            for i in self.items
        ))

    def test_topics_from_categories(self):
        counts = {}
        for i in self.items:
            for t in i["topics"]:
                counts[t] = counts.get(t, 0) + 1
        self.assertEqual(counts.get("Software & Co"), 9)
        self.assertEqual(counts.get("Streaming"), 3)
        self.assertEqual(counts.get("Apple"), 3)
        self.assertEqual(counts.get("Backup & Security"), 3)
        self.assertEqual(counts.get("Internet"), 3)
        self.assertEqual(counts.get("Google"), 2)
        self.assertEqual(counts.get("iOS"), 2)
        self.assertEqual(counts.get("Smart Home"), 2)
        self.assertEqual(counts.get("Android"), 2)
        self.assertEqual(counts.get("Hardware"), 2)
        self.assertEqual(counts.get("Mobility"), 2)
        self.assertEqual(counts.get("Firefox & Thunderbird"), 1)
        self.assertEqual(counts.get("Linux"), 1)
        self.assertEqual(counts.get("Windows"), 1)
        self.assertEqual(counts.get("Mobile"), 1)
        self.assertEqual(counts.get("Games"), 1)

    def test_no_offsite_links(self):
        self.assertTrue(all(
            i["link"].startswith("https://stadt-bremerhaven.de/")
            for i in self.items
        ))

    def test_no_query_params_in_links(self):
        self.assertTrue(all("?" not in i["link"] for i in self.items))

    def test_no_html_suffix_in_links(self):
        self.assertTrue(all(
            i["link"].endswith("/") for i in self.items
        ))

    def test_dedupe_sort_newest_first(self):
        merged = dom.dedupe_sort(self.items * 2)
        self.assertEqual(len(merged), 20)
        pubs = [i["published"] for i in merged]
        self.assertEqual(pubs, sorted(pubs, reverse=True))

    def test_invalid_xml(self):
        with self.assertRaises(ValueError):
            dom.parse_rss("<not xml")


class TestTopicFeeds(unittest.TestCase):
    def test_google_feed(self):
        feed = dom.parse_rss(_read("feed-google.xml"))
        self.assertEqual(feed["count"], 20)
        self.assertEqual(feed["feed_title"], "Google – Caschys Blog")
        self.assertTrue(all(
            "Google" in i["topics"] for i in feed["items"]
        ))


class TestValidation(unittest.TestCase):
    def test_validate_limit(self):
        self.assertEqual(dom.validate_limit(10), 10)
        self.assertEqual(dom.validate_limit(20), 20)
        with self.assertRaises(ValueError):
            dom.validate_limit(0)
        with self.assertRaises(ValueError):
            dom.validate_limit(21)

    def test_validate_topic_label_or_slug(self):
        # Label (case-insensitive) -> slug.
        self.assertEqual(dom.validate_topic("Apple"), "apfelmus")
        self.assertEqual(dom.validate_topic("APPLE"), "apfelmus")
        self.assertEqual(dom.validate_topic("iOS"), "ipad")
        self.assertEqual(dom.validate_topic("Mobility"), "e-mobility")
        self.assertEqual(
            dom.validate_topic("Firefox & Thunderbird"), "firefox"
        )
        self.assertEqual(
            dom.validate_topic("Backup & Security"), "backup-security"
        )
        self.assertEqual(
            dom.validate_topic("Software & Co"), "software-co"
        )
        # Slug directly.
        self.assertEqual(dom.validate_topic("apfelmus"), "apfelmus")
        self.assertEqual(dom.validate_topic("GOOGLE"), "google")
        self.assertEqual(dom.validate_topic("e-mobility"), "e-mobility")
        self.assertEqual(dom.validate_topic("windows"), "windows")

    def test_validate_topic_rejects_traps(self):
        # "firefox-thunderbird" is neither a label nor a
        # real slug — its feed returns HTTP 200 with 0 items
        # (verified live 2026-12-05). "apple", "ios" and
        # "mobility" are NOT traps as input: they are labels
        # and resolve to apfelmus / ipad / e-mobility via
        # the label match in test_validate_topic_label_or_slug.
        with self.assertRaises(ValueError):
            dom.validate_topic("firefox-thunderbird")
        with self.assertRaises(ValueError):
            dom.validate_topic("hamburg")
        with self.assertRaises(ValueError):
            dom.validate_topic("wetter")


class TestSearch(unittest.TestCase):
    def setUp(self):
        self.items = dom.parse_rss(_read("feed.xml"))["items"]

    def test_search_title(self):
        found = dom.search_items(self.items, "YouTube")
        self.assertEqual(len(found), 1)
        self.assertTrue(all(
            "youtube" in (i["title"] + i["description"]).casefold()
            for i in found
        ))

    def test_search_topic(self):
        # 3 items carry the "Streaming" topic; none mention
        # it in title/description/author.
        found = dom.search_items(self.items, "Streaming")
        self.assertEqual(len(found), 3)

    def test_search_topic_google(self):
        # 2 items carry the "Google" topic; 1 more mentions
        # "Google" in the title/description.
        found = dom.search_items(self.items, "Google")
        self.assertEqual(len(found), 3)

    def test_search_author(self):
        # 14 items are by Carsten Knobloch.
        found = dom.search_items(self.items, "Carsten Knobloch")
        self.assertEqual(len(found), 14)

    def test_search_empty_query(self):
        with self.assertRaises(ValueError):
            dom.search_items(self.items, "  ")


class TestFilterByAuthor(unittest.TestCase):
    def setUp(self):
        self.items = dom.parse_rss(_read("feed.xml"))["items"]

    def test_by_author(self):
        found = dom.filter_by_author(self.items, "Carsten Knobloch")
        self.assertEqual(len(found), 14)
        self.assertTrue(all(
            "Carsten Knobloch" in i["author"] for i in found
        ))

    def test_by_author_case_insensitive(self):
        found = dom.filter_by_author(self.items, "knobloch")
        self.assertEqual(len(found), 14)

    def test_by_author_other(self):
        found = dom.filter_by_author(self.items, "André Westphal")
        self.assertEqual(len(found), 3)

    def test_by_author_no_match(self):
        self.assertEqual(dom.filter_by_author(self.items, "Niemand"), [])

    def test_by_author_empty(self):
        with self.assertRaises(ValueError):
            dom.filter_by_author(self.items, "  ")


class TestTopicsDirectory(unittest.TestCase):
    def test_directory(self):
        entries = dom.topics_directory()
        self.assertEqual(len(entries), 16)
        slugs = [e["slug"] for e in entries]
        self.assertEqual(
            slugs,
            ["android", "apfelmus", "backup-security",
             "firefox", "games", "google", "hardware",
             "internet", "ipad", "linux", "mobile",
             "e-mobility", "smart-home", "software-co",
             "streaming", "windows"],
        )
        labels = [e["label"] for e in entries]
        self.assertEqual(
            labels,
            ["Android", "Apple", "Backup & Security",
             "Firefox & Thunderbird", "Games", "Google",
             "Hardware", "Internet", "iOS", "Linux", "Mobile",
             "Mobility", "Smart Home", "Software & Co",
             "Streaming", "Windows"],
        )
        self.assertTrue(all(
            e["feed"].startswith("https://stadt-bremerhaven.de/category/")
            and e["feed"].endswith("/feed/")
            for e in entries
        ))


class TestParseArticle(unittest.TestCase):
    def test_youtube_article(self):
        # 5 body paragraphs / 271 words. The byline blob
        # ("von Carsten Knobloch 5. Dez. 2026 | 0") and the
        # affiliate note are filtered out; the teaser comes
        # from the JSON-LD description.
        art = dom.parse_article(
            _read("article-youtube.html"),
            "https://stadt-bremerhaven.de/"
            "youtube-schlechte-nachrichten-fuer-reine-ki-musik/",
        )
        self.assertEqual(
            art["title"],
            "YouTube: Schlechte Nachrichten für reine KI-Musik",
        )
        self.assertEqual(art["word_count"], 271)
        self.assertEqual(art["body"].count("\n\n") + 1, 5)
        self.assertTrue(art["body"].startswith(
            "YouTube zieht bei KI-generierter Musik die "
            "Daumenschrauben an und hat gleich drei Änderungen "
            "angekündigt. Echte Musiker sollen besser vor "
            "Stimmklonen geschützt werden"
        ))
        self.assertTrue(art["body"].endswith(
            "Ganz sinnvoll, gerade wenn man sich anschaut, wie "
            "schnell die Streaming-Dienste derzeit mit "
            "generischem KI-Kram geflutet werden."
        ))
        self.assertNotIn("von Carsten Knobloch 5. Dez.", art["body"])
        self.assertNotIn("Affiliate-Links", art["body"])
        # "Musik-Abo" is real body text — NOT a paywall marker.
        self.assertIn("Musik-Abo", art["body"])
        self.assertEqual(
            art["description"],
            "YouTube zieht bei KI-generierter Musik die "
            "Daumenschrauben an und hat gleich drei Änderungen "
            "angekündigt. Echte Musiker sollen besser vor "
            "Stimmklonen geschützt werden, gleichzeitig will "
            "man verhindern,...",
        )
        self.assertEqual(art["author"], "Carsten Knobloch")
        self.assertEqual(art["kind"], "article")
        self.assertFalse(art["teaser_only"])
        self.assertFalse(art["paywalled"])
        self.assertEqual(art["published"], "2026-12-05T10:30:16+00:00")
        self.assertEqual(art["topics"], ["Google", "Streaming"])

    def test_openleaf_article(self):
        # 6 body paragraphs / 285 words; three empty <p>s
        # are dropped; the byline blob and the affiliate
        # note are filtered out.
        art = dom.parse_article(
            _read("article-openleaf.html"),
            "https://stadt-bremerhaven.de/"
            "openleaf-kostenlose-ipad-notiz-app-ist-einen-blick-wert/",
        )
        self.assertEqual(
            art["title"],
            "OpenLeaf: Kostenlose iPad-Notiz-App ist einen Blick wert",
        )
        self.assertEqual(art["word_count"], 285)
        self.assertEqual(art["body"].count("\n\n") + 1, 6)
        self.assertTrue(art["body"].startswith(
            "Für die kostenlose und quelloffene iPad-Notiz-App "
            "OpenLeaf steht mittlerweile Version 1.1.3 im App "
            "Store bereit."
        ))
        self.assertNotIn("von Carsten Knobloch 5. Dez.", art["body"])
        self.assertNotIn("Affiliate-Links", art["body"])
        self.assertEqual(art["author"], "Carsten Knobloch")
        self.assertEqual(art["kind"], "article")
        self.assertFalse(art["teaser_only"])
        self.assertFalse(art["paywalled"])
        self.assertEqual(art["published"], "2026-12-05T08:30:18+00:00")
        self.assertEqual(art["topics"], ["Apple", "iOS", "Software & Co"])

    def test_byline_fallback_no_jsonld(self):
        # No JSON-LD: author from the byline blob, date from
        # the <time datetime> tag (Europe/Berlin local),
        # teaser from the meta description.
        html_doc = (
            "<html><head><title>Test | Caschys Blog</title>"
            '<meta name="description" content="Teaser text here.">'
            "</head><body><article>"
            "<h1>Test headline</h1>"
            '<p>von Carsten Knobloch 5. Dez. 2026 | 3</p>'
            "<p>First real paragraph of the article.</p>"
            "<p>Second real paragraph.</p>"
            "</article>"
            '<time datetime="2026-12-05 11:30"></time>'
            "</body></html>"
        )
        art = dom.parse_article(
            html_doc,
            "https://stadt-bremerhaven.de/test-artikel/",
        )
        self.assertEqual(art["title"], "Test headline")
        self.assertEqual(art["author"], "Carsten Knobloch")
        self.assertEqual(art["published"], "2026-12-05T10:30:00+00:00")
        self.assertEqual(art["description"], "Teaser text here.")
        self.assertEqual(art["word_count"], 9)
        self.assertEqual(art["topics"], [])
        self.assertFalse(art["paywalled"])

    def test_no_body_raises(self):
        with self.assertRaises(ValueError):
            dom.parse_article("<html><body>nothing here</body></html>")
        # An <article> with only the byline and the
        # affiliate note also has no usable body.
        with self.assertRaises(ValueError):
            dom.parse_article(
                "<html><body><article>"
                "<p>von Carsten Knobloch 5. Dez. 2026 | 0</p>"
                "<p>Hinweis: Dieser Artikel enthält "
                "Affiliate-Links. Kauft ihr darüber ein, "
                "erhalten wir eine kleine Provision.</p>"
                "</article></body></html>"
            )


if __name__ == "__main__":
    unittest.main()
