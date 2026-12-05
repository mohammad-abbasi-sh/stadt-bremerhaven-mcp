# stadt-bremerhaven-mcp 📰

mcp-name: io.github.mohammad-abbasi-sh/stadt-bremerhaven-mcp

سرور MCP **فقط‌خواندنی** و غیررسمی برای **[stadt-bremerhaven.de](https://stadt-bremerhaven.de)** (وبلاگ کاشی، Caschys Blog) — وبلاگ فناوری آلمانی کارستن کنوبلوخ، از سال ۲۰۰۵، خبرهای روزانهٔ فناوری آلمان (خانهٔ هوشمند، اپل، اندروید، استریمینگ، نرم‌افزار، سخت‌افزار)، یکی از شناخته‌شده‌ترین وبلاگ‌های فناوری آلمان — از طریق فیدهای رسمی RSS (بدون کلید، بدون ورود) و صفحات مقالات که متن کامل آن‌ها از پاراگراف‌های `<article>` رندرشده در سرور می‌آید. تازه‌ترین خبرها، خبرها بر اساس موضوع، جست‌وجوی کلیدواژه، خبرها بر اساس نویسنده، فهرست موضوع‌ها و متن کامل مقالات. بدون کلید، بدون ورود.

> ساختهٔ محمد عباسی، بخشی از «کارخانهٔ MCP آلمان». وابسته به stadt-bremerhaven.de نیست.

## برای ایجنت‌های هوش مصنوعی

به پیکربندی کلاینت MCP اضافه کنید (stdio):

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

یا به‌صورت محلی اجرا کنید: `python -m stadt_bremerhaven_mcp.server` (نیازمند `mcp<2` و `httpx`).

## ابزارها

| ابزار | توضیح |
|------|-------------|
| `caschys_latest` | تازه‌ترین خبرهای وبلاگ کاشی (فید اصلی RSS، ۲۰ مورد)، جدیدترین اول — `limit` بین ۱ تا ۲۰. هر مورد عنوان، لینک مقاله، خلاصه (متن توضیحات پیش از «Zum Beitrag:»)، موضوع‌ها (نام‌های `<category>`)، نویسنده (dc:creator — در هر ۲۰ مورد فید اصلی)، آدرس تصویر (اولین `<img>` در توضیحات) و زمان انتشار دارد |
| `caschys_by_topic` | تازه‌ترین خبرهای وبلاگ کاشی از یک موضوع (فید RSS همان موضوع، ۲۰ مورد) — `topic`: برچسب یا اسلاگ: `Android`، `Apple` (با اسلاگ `apfelmus`)، `Backup & Security` (با اسلاگ `backup-security`)، `Firefox & Thunderbird` (با اسلاگ `firefox`)، `Games`، `Google`، `Hardware`، `Internet`، `iOS` (با اسلاگ `ipad`)، `Linux`، `Mobile`، `Mobility` (با اسلاگ `e-mobility`)، `Smart Home` (با اسلاگ `smart-home`)، `Software & Co` (با اسلاگ `software-co`)، `Streaming`، `Windows` — بدون حساسیت به بزرگی و کوچکی حروف، برچسب یا اسلاگ؛ `limit` بین ۱ تا ۲۰. اسلاگ‌ها همیشه همان برچسب با حروف کوچک نیستند: «apple» برچسب است و اسلاگ آن `apfelmus` است؛ «ios» برچسب است و اسلاگ آن `ipad` است؛ «mobility» برچسب است و اسلاگ آن `e-mobility` است. اسلاگ‌های اشتباه «apple»، «ios»، «mobility» و «firefox-thunderbird» پاسخ HTTP 200 با ۰ مورد می‌دهند و رد می‌شوند |
| `caschys_search_news` | جست‌وجوی خبرهای وبلاگ کاشی با کلیدواژه (عنوان + خلاصه + موضوع‌ها + نویسنده) در فید اصلی و شانزده فید موضوع — `query` (مثلاً «YouTube» یا «iPad»)، `limit` بین ۱ تا ۲۰. جدیدترین اول، بدون تکرار لینک |
| `caschys_by_author` | تازه‌ترین خبرهای وبلاگ کاشی از یک نویسنده (فیلد dc:creator فیدها) در فید اصلی و موضوع‌ها — `author` (مثلاً «Carsten Knobloch»، تطابق زیررشته‌ای، بدون حساسیت به بزرگی و کوچکی حروف)، `limit` بین ۱ تا ۲۰. هر ۲۰ مورد فید اصلی نویسنده دارند (چهار نویسنده در فید نمونه: Carsten Knobloch با ۱۴ مورد، André Westphal با ۳ مورد، Felix Frank با ۲ مورد، Benjamin Mamerow با ۱ مورد) |
| `caschys_topics` | موضوع‌های وبلاگ کاشی با آدرس فیدهای رسمی RSS آن‌ها — Android, Apple, Backup & Security, Firefox & Thunderbird, Games, Google, Hardware, Internet, iOS, Linux, Mobile, Mobility, Smart Home, Software & Co, Streaming, Windows |
| `caschys_get_article` | متن کامل یک صفحهٔ مقالهٔ stadt-bremerhaven.de (پاراگراف‌های `<article>` رندرشده در سرور) — `url`: آدرس مقالهٔ stadt-bremerhaven.de (‎/<slug>/). عنوان، زمان انتشار، نویسنده (author.name در JSON-LD، مثلاً «Carsten Knobloch»)، موضوع‌ها (فهرست articleSection در JSON-LD)، متن و تعداد واژه‌ها را برمی‌گرداند. در این سایت پی‌وال نیست — وبلاگ رایگان است. آدرس‌های فید، صفحهٔ اصلی و لینک‌های خارجی رد می‌شوند |
| `caschys_health` | بررسی دسترسی (ok / blocked / error) — یک درخواست مؤدبانه |

خروجی نمونه (`caschys_latest` با `limit` برابر ۱):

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

نکته‌ها:
- سرور فیدهای رسمی **RSS** را می‌خواند — فید اصلی `https://stadt-bremerhaven.de/feed/` (۲۰ مورد، عنوان کانال «Caschys Blog»، بررسی زنده در ۵ دسامبر ۲۰۲۶) و شانزده فید موضوع `https://stadt-bremerhaven.de/category/<slug>/feed/` (هر کدام ۲۰ مورد: android, apfelmus, backup-security, firefox, games, google, hardware, internet, ipad, linux, mobile, e-mobility, smart-home, software-co, streaming, windows — همه بررسی زنده در ۵ دسامبر ۲۰۲۶).
- **موارد فید نویسنده، موضوع و تصویر دارند، ولی content:encoded و enclosure ندارند** — خلاصه، متن توضیحات پیش از «Zum Beitrag:» است (لید، معمولاً با «...» تمام می‌شود) و تصویر، اولین `<img>` در HTML توضیحات است. هر ۲۰ مورد فید اصلی نویسندهٔ `dc:creator` و تصویر دارند. هر ۲۰ لینک نمونه‌برداری‌شدهٔ فید در stadt-bremerhaven.de هستند — لینک خارجی دیده نشد، ولی محافظ باقی می‌ماند. لینک‌های مقاله به `/` ختم می‌شوند و پسوند `.html` ندارند.
- **اسلاگ‌های موضوع همان برچسب با حروف کوچک نیستند** — Apple ← `apfelmus`، iOS ← `ipad`، Mobility ← `e-mobility`، Firefox & Thunderbird ← `firefox`، Software & Co ← `software-co`، Backup & Security ← `backup-security`. اسلاگ‌های اشتباه ‎/category/apple/feed/‎، ‎/category/ios/feed/‎، ‎/category/mobility/feed/‎ و ‎/category/firefox-thunderbird/feed/‎ همگی HTTP 200 با ۰ مورد برمی‌گردانند (بررسی زنده در ۵ دسامبر ۲۰۲۶) و در `caschys_by_topic` رد می‌شوند.
- **متن مقاله، صادقانه:** صفحات stadt-bremerhaven.de بلوک JSON-LD از نوع NewsArticle دارند ولی **articleBody ندارند** — متن از پاراگراف‌های `<article>` خوانده می‌شود. پاراگراف‌های اضافی حذف می‌شوند: اولین `<p>`، بایلاین «von Carsten Knobloch 5. Dez. 2026 | 0» (به‌عنوان نویسندهٔ جایگزین نگه داشته می‌شود)، `<p>`های خالی و آخرین `<p>`، یادداشت افیلیت («Hinweis: Dieser Artikel enthält Affiliate-Links. ...»). خلاصه از description در JSON-LD می‌آید (متا دیسکریپشن نسخهٔ کوتاه‌شدهٔ همان متن است)؛ تاریخ از datePublished در JSON-LD می‌آید (جایگزین: تگ `<time datetime="2026-12-05 11:30">`، به وقت محلی اروپا/برلین). نمونه‌ها: مقالهٔ یوتیوب با ۵ پاراگراف / ۲۷۱ واژه، مقالهٔ OpenLeaf با ۶ پاراگراف / ۲۸۵ واژه.
- **پی‌وال نیست:** این یک وبلاگ رایگان است («Free to read»). واژهٔ «Abo» در متن فقط واژهٔ «Musik-Abo» است — نشانگر پی‌وال نیست. شاخهٔ پی‌وال وجود ندارد: صفحه‌ای بدون متن قابل‌استفاده خطا می‌دهد، هرگز ادعای پی‌وال ساختگی نمی‌سازد.
- **wp-json پاسخ HTTP 403 می‌دهد** — هرگز استفاده نمی‌شود.
- **یادداشت نام:** `stadt-bremerhaven-mcp` و `caschys-mcp` در PyPI و npm آزاد هستند و هیچ سروری برای این سایت در گیت‌هاب، Glama یا رجیستری رسمی MCP وجود ندارد (بررسی در ۵ دسامبر ۲۰۲۶) — مسیری خالی. این سرور `io.github.mohammad-abbasi-sh/stadt-bremerhaven-mcp` است، فقط برای خبرهای stadt-bremerhaven.de.
- داده‌ها: فیدهای عمومی RSS و صفحات مقالات stadt-bremerhaven.de — بدون کلید، بدون ورود، فقط‌خواندنی.

## توسعه

```bash
python3 -m venv .venv && .venv/bin/pip install "mcp<2" httpx pytest
.venv/bin/pip install -e .
.venv/bin/python -m pytest tests/ -q
```

- `tests/test_domain.py` — آفلاین، فیدهای واقعی ضبط‌شده (اصلی ۲۰ مورد، گوگل ۲۰ مورد) به‌علاوهٔ دو صفحهٔ واقعی مقاله (یوتیوب، OpenLeaf) و فیکسچرهای مصنوعی بایلاین/بدون متن را تجزیه می‌کند
- `tests/test_live.py` — درخواست‌های زندهٔ محتاطانه به stadt-bremerhaven.de

تست‌ها: ۳۸ از ۳۸ سبز (۳۰ آفلاین + ۸ زنده، ۵ دسامبر ۲۰۲۶).

## مجوز

[PolyForm Noncommercial 1.0.0](https://polyformproject.org/licenses/noncommercial/1.0.0/) — رایگان برای استفادهٔ شخصی و غیرتجاری؛ استفادهٔ تجاری نیازمند مجوز جداگانه است (به LICENSE مراجعه کنید).

---

Built by [Mohammad Abbasi](https://github.com/mohammad-abbasi-sh) — [Almanibama](https://almanibama.ir) · [mabbasi.ir](https://mabbasi.ir)
