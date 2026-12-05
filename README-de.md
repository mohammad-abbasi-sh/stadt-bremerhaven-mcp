# stadt-bremerhaven-mcp 📰

mcp-name: io.github.mohammad-abbasi-sh/stadt-bremerhaven-mcp

Inoffizieller **schreibgeschützter** MCP-Server für **[stadt-bremerhaven.de](https://stadt-bremerhaven.de)** (Caschys Blog) — das deutsche Tech-Blog von Carsten Knobloch, seit 2005, tägliche deutsche Tech-News (Smart Home, Apple, Android, Streaming, Software, Hardware), eines der bekanntesten Tech-Blogs Deutschlands — über die offiziellen RSS-Feeds (kein Schlüssel, kein Login) und Artikelseiten, deren Volltext aus den serverseitig gerenderten `<article>`-Absätzen stammt. Neueste Meldungen, Nachrichten nach Thema, Stichwortsuche, Nachrichten nach Autor, das Themenverzeichnis und Artikeltexte. Kein Schlüssel, kein Login.

> Gebaut von Mohammad Abbasi im Rahmen der „Germany MCP factory". Nicht mit stadt-bremerhaven.de verbunden.

## Für KI-Agenten

In die MCP-Client-Konfiguration eintragen (stdio):

```json
{
  "mcpServers": {
    "stadt-bremerhaven": {
      "command": "uvx",
      "args": ["stadt-bremerhaven-mcp==0.1.0"]
    }
  }
}
```

Oder lokal starten: `python -m stadt_bremerhaven_mcp.server` (benötigt `mcp<2`, `httpx`).

## Tools

| Tool | Beschreibung |
|------|-------------|
| `caschys_latest` | Neueste Caschys-Blog-Meldungen (der offizielle Haupt-RSS-Feed, 20 Einträge), neueste zuerst — `limit` 1..20. Jeder Eintrag hat Titel, Link zum Artikel, Teaser (der Beschreibungstext vor „Zum Beitrag:"), die Themen (die `<category>`-Namen), den Autor (dc:creator — bei allen 20 Haupt-Feed-Einträgen) eine Bild-URL (das erste `<img>` in der Beschreibung) und Veröffentlichungszeit |
| `caschys_by_topic` | Neueste Caschys-Blog-Meldungen zu einem Thema (der offizielle Themen-RSS-Feed, 20 Einträge) — `topic`: ein Label oder Slug: `Android`, `Apple` (`apfelmus`), `Backup & Security` (`backup-security`), `Firefox & Thunderbird` (`firefox`), `Games`, `Google`, `Hardware`, `Internet`, `iOS` (`ipad`), `Linux`, `Mobile`, `Mobility` (`e-mobility`), `Smart Home` (`smart-home`), `Software & Co` (`software-co`), `Streaming`, `Windows` — Groß-/Kleinschreibung egal, Label oder Slug; `limit` 1..20. Die Slugs sind NICHT immer das Label in Kleinschreibung: „apple" ist das Label, der Slug ist „apfelmus"; „ios" ist das Label, der Slug ist „ipad"; „mobility" ist das Label, der Slug ist „e-mobility". Die falschen Slugs „apple", „ios", „mobility" und „firefox-thunderbird" liefern HTTP 200 mit 0 Einträgen und werden abgelehnt |
| `caschys_search_news` | Caschys-Blog-Meldungen nach Stichwort suchen (Titel + Teaser + Themen + Autor) im Haupt-Feed und den sechzehn Themen-Feeds — `query` (z. B. „YouTube" oder „iPad"), `limit` 1..20. Neueste zuerst, nach Link dedupliziert |
| `caschys_by_author` | Neueste Caschys-Blog-Meldungen eines Autors (das dc:creator-Feld der Feeds) im Haupt- und Themen-Feed — `author` (z. B. „Carsten Knobloch", Teilstring, Groß-/Kleinschreibung egal), `limit` 1..20. Alle 20 Haupt-Feed-Einträge haben einen Autor (vier Autoren im geprüften Feed: Carsten Knobloch 14, André Westphal 3, Felix Frank 2, Benjamin Mamerow 1) |
| `caschys_topics` | Die Caschys-Blog-Themen mit ihren offiziellen RSS-Feed-URLs — Android, Apple, Backup & Security, Firefox & Thunderbird, Games, Google, Hardware, Internet, iOS, Linux, Mobile, Mobility, Smart Home, Software & Co, Streaming, Windows |
| `caschys_get_article` | Volltext einer stadt-bremerhaven.de-Artikelseite (die serverseitig gerenderten `<article>`-Absätze) — `url`: eine stadt-bremerhaven.de-Artikel-URL (/<slug>/). Liefert Titel, Veröffentlichungszeit, Autor (JSON-LD author.name, z. B. „Carsten Knobloch"), Themen (die JSON-LD-articleSection-Liste), Text und Wortzahl. Keine Paywall auf dieser Seite — es ist ein kostenloses Blog. Feed-URLs, Startseite und externe Links werden abgelehnt |
| `caschys_health` | Erreichbarkeitsprüfung (ok / blocked / error) — eine höfliche Anfrage |

Beispielausgabe (`caschys_latest`, `limit` 1):

```json
{"feed_title": "Caschys Blog", "total_results": 20, "count": 1,
 "items": [
  {"title": "YouTube: Schlechte Nachrichten für reine KI-Musik",
   "link": "https://stadt-bremerhaven.de/youtube-schlechte-nachrichten-fuer-reine-ki-musik/",
   "description": "YouTube zieht bei KI-generierter Musik die Daumenschrauben an und hat gleich drei Änderungen angekündigt. Echte Musiker sollen besser vor Stimmklonen geschützt werden, gleichzeitig will man verhindern,...",
   "published": "2026-12-05T10:30:16+00:00",
   "topics": ["Google", "Streaming"], "author": "Carsten Knobloch",
   "image_url": "https://stadt-bremerhaven.de/wp-content/uploads/2025/02/youtube-720x405.jpg"},
  ...]}
```

Hinweise:
- Der Server liest die offiziellen **RSS-Feeds** — Haupt-Feed `https://stadt-bremerhaven.de/feed/` (20 Einträge, Kanal-Titel „Caschys Blog", live geprüft am 2026-12-05) und die sechzehn Themen-Feeds `https://stadt-bremerhaven.de/category/<slug>/feed/` (je 20 Einträge: android, apfelmus, backup-security, firefox, games, google, hardware, internet, ipad, linux, mobile, e-mobility, smart-home, software-co, streaming, windows — alle live geprüft am 2026-12-05).
- **Feed-Einträge haben Autor, Themen und Bild, aber kein content:encoded und kein Enclosure** — der Teaser ist der Beschreibungstext vor „Zum Beitrag:" (der Lead, meist mit „..." endend), das Bild ist die erste `<img>`-src im Beschreibungs-HTML. Alle 20 Haupt-Feed-Einträge haben einen `dc:creator`-Autor und ein Bild. Alle 20 geprüften Feed-Links liegen auf stadt-bremerhaven.de — keine externen Links gesehen, die Prüfung bleibt trotzdem. Artikel-Links enden auf `/` und haben kein `.html`-Suffix.
- **Die Themen-Slugs sind NICHT die Labels in Kleinschreibung** — Apple → `apfelmus`, iOS → `ipad`, Mobility → `e-mobility`, Firefox & Thunderbird → `firefox`, Software & Co → `software-co`, Backup & Security → `backup-security`. Die falschen Slugs `/category/apple/feed/`, `/category/ios/feed/`, `/category/mobility/feed/` und `/category/firefox-thunderbird/feed/` liefern alle HTTP 200 mit 0 Einträgen (live geprüft am 2026-12-05) und werden von `caschys_by_topic` abgelehnt.
- **Artikeltext, ehrlich:** stadt-bremerhaven.de-Seiten haben einen JSON-LD-NewsArticle-Block, aber **kein articleBody** — der Text stammt aus den `<article>`-Absätzen. Herausgefiltert werden: der erste `<p>`, die Byline „von Carsten Knobloch 5. Dez. 2026 | 0" (als Fallback-Autor behalten), leere `<p>`s sowie der letzte `<p>`, der Affiliate-Hinweis („Hinweis: Dieser Artikel enthält Affiliate-Links. ..."). Der Teaser stammt aus der JSON-LD-Description (die Meta-Description ist eine gekürzte Version desselben Texts); das Datum kommt aus dem JSON-LD-datePublished (Fallback: der `<time datetime="2026-12-05 11:30">`-Tag, Europe/Berlin, Ortszeit). Geprüft: ein YouTube-Artikel 5 Absätze / 271 Wörter, ein OpenLeaf-Artikel 6 Absätze / 285 Wörter.
- **Keine Paywall:** Das ist ein kostenloses Blog („Free to read"). Das Wort „Abo" im Text ist nur das Wort „Musik-Abo" — kein Paywall-Marker. Es gibt keinen Paywall-Zweig: Eine Seite ohne verwertbaren Text wirft einen Fehler, nie eine erfundene Paywall-Behauptung.
- **wp-json liefert HTTP 403** — es wird nie verwendet.
- **Namenshinweis:** `stadt-bremerhaven-mcp` und `caschys-mcp` sind auf PyPI und npm frei, und kein Server für diese Seite existiert auf GitHub, Glama oder in der offiziellen MCP-Registry (geprüft am 2026-12-05) — eine leere Spur. Dieser Server ist `io.github.mohammad-abbasi-sh/stadt-bremerhaven-mcp`, nur für stadt-bremerhaven.de-Nachrichten.
- Daten: die öffentlichen RSS-Feeds und Artikelseiten von stadt-bremerhaven.de — kein Schlüssel, kein Login, schreibgeschützt.

## Entwicklung

```bash
python3 -m venv .venv && .venv/bin/pip install "mcp<2" httpx pytest
.venv/bin/pip install -e .
.venv/bin/python -m pytest tests/ -q
```

- `tests/test_domain.py` — offline, parst die echten aufgezeichneten Feeds (Haupt 20 Einträge, Google 20) plus zwei echte Artikelseiten (YouTube, OpenLeaf) und synthetische Byline-/Kein-Text-Fixtures
- `tests/test_live.py` — vorsichtige Live-Anfragen an stadt-bremerhaven.de

Tests: 38/38 grün (30 offline + 8 live, 2026-12-05).

## Lizenz

[PolyForm Noncommercial 1.0.0](https://polyformproject.org/licenses/noncommercial/1.0.0/) — kostenlos für persönliche und nicht-kommerzielle Nutzung; kommerzielle Nutzung braucht eine separate Lizenz (siehe LICENSE).

---

Built by [Mohammad Abbasi](https://github.com/mohammad-abbasi-sh) — [Almanibama](https://almanibama.ir) · [mabbasi.ir](https://mabbasi.ir)
