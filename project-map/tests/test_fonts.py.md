# مستند کامل فایل `tests/test_fonts.py`

> تولیدشده در بازبینی عمیق ۴-عاملی LAZARUS · commit 00c699e · tag v5.13.3 · 2026-10-16

## ۱) شناسنامه

| ویژگی | مقدار |
|---|---|
| مسیر | `tests/test_fonts.py` |
| تعداد خطوط واقعی | ۵۳ (wc -l راستی‌آزمایی شد) |
| نوع فایل | Python — ماژول تست pytest (ترکیب تست HTTP با test client و تست ایستای سورس قالب‌ها) |
| جایگاه در پکیج | suite تست `tests/`؛ گیت رگرسیون لایهٔ وب در محور «تایپوگرافی بومی» — پوشهٔ `src/lazarus/web/static/fonts/` و قالب‌های `src/lazarus/web/templates/` |
| نقش یک‌خطی | قرارداد T5.8 (Issue #17) را قفل می‌کند: فونت‌ها متعلق به خود محصول‌اند — یک استایل‌شیت محلی، سه فونت متغیر باندل‌شده، و صفر میزبان فونت راه‌دور در هر قالب. |

docstring خطوط ۱–۹ (ترجمهٔ وفادار): «فونت‌ها مال ما هستند (T5.8، Issue #17). صفات قبلاً Space Grotesk / Vazirmatn / JetBrains Mono را در زمان درخواست از fonts.googleapis.com می‌گرفتند: IP و بازدید هر بازدیدکننده به شخص ثالث می‌رفت — در اپلیکیشنی که وعده‌اش این است هیچ‌چیز از دستگاه خارج نمی‌شود. این تست‌ها جایگزین را پین می‌کنند: یک استایل‌شیت محلی، سه فونت متغیر باندل‌شده، صفر میزبان فونت راه‌دور در قالب‌ها.»

## ۲) جایگاه در معماری

این فایل در پایپ‌لاین اجرایی کال ندارد؛ گیت رگرسیون تصمیم حریم خصوصی T5.8 است. دو نوع گیت را کنار هم می‌گذارد: **رفتاری از پشت HTTP** — با `client` (test client واقعی Flask از `test_web.py`) صفحهٔ `/admin/login` رندر می‌شود و دارایی‌های `/static/fonts/*` سرو می‌شوند تا زنجیرهٔ کامل «قالب → استایل‌شیت → فایل فونت» تأیید شود — و **ایستای روی سورس** — همهٔ `*.html`های پوشهٔ templates با `glob` جارو می‌شوند تا حتی قالبی که تست رندر ندارد هم از لینک راه‌دور ممنوع شود (docstring خطوط ۴۸–۴۹: «یک `<link>` فراموش‌شده لحظهٔ رندر، نشتی را برمی‌گرداند»). وابستگی ساختاری‌اش به `tests/test_web.py` است: fixtureهای `app_ctx`/`client` آن را با import بین‌ماژولی قرض می‌گیرد (خط ۱۵) — یعنی هر تست فونت عملاً با اپ کاملاً setup‌شده (کاربر ali، دایرکتوری خروجی ساختگی، `TESTING=True`) روی tmp_path اجرا می‌شود. قراردادهایش سه فایل باینری باندل‌شده (`SpaceGrotesk-Variable.ttf`، `Vazirmatn-Variable.ttf`، `JetBrainsMono-Variable.woff2`) و `fonts.css` را به‌عنوان سطح API عمومی وب قفل می‌کند؛ مستندات باینری‌های همان پوشه (`project-map/src/lazarus/web/static/fonts/*.md`) این تست را نقطهٔ مصرف ثبت کرده‌اند.

## ۳) وابستگی‌ها

| واردشده | از کجا | دقیقاً برای چه |
|---|---|---|
| `re` (خط ۱۰) | stdlib | `re.search(r"https?://", css)` برای یافتن هر URL راه‌دور در استایل‌شیت (خط ۳۵) |
| `from pathlib import Path` (خط ۱۱) | stdlib | ساخت `_TEMPLATES` از مسیر خود فایل (خط ۱۷) و `glob("*.html")` در تست ۴ |
| `pytest` (خط ۱۳) | pytest | تزریق fixtureها (بدون استفادهٔ مستقیم از API) |
| `from test_web import app_ctx, client` (خط ۱۵، با `# noqa: F401 -- pytest fixture import`) | `tests/test_web.py` (fixtureها در خطوط ۴۳–۶۵ و ۶۸–۷۱) | قرض گرفتن هارنس کامل: `app_ctx` → پچ `Path.home` روی tmp_path + `Config` + `complete_setup("ali","testpass123")` + دایرکتوری خروجی ساختگی + `create_app()` با `TESTING=True` و `OUTPUT_URL`؛ `client` → `app.test_client()`. `app_ctx` مستقیم استفاده نمی‌شود (فقط برای گره زدن زنجیرهٔ fixture در نام‌فضای ماژول؛ noqa برای همین است) |

هیچ import مستقیمی از `lazarus.*` در این فایل نیست — تمام تعامل با محصول از پشت HTTP است.

## ۴) ثابت‌ها و متغیرهای سطح ماژول

| نام | نوع | مقدار/پیش‌فرض | نقش و اثر |
|---|---|---|---|
| `_TEMPLATES` (خط ۱۷) | `Path` | `Path(__file__).resolve().parents[1] / "src/lazarus/web/templates"` | ریشهٔ جاروی قالب‌ها؛ نسبت به محل خود فایل تست محاسبه می‌شود (`tests/../` = ریشهٔ repo) — یعنی سورسِ repo را می‌سنجد نه بستهٔ نصب‌شده |
| `_FONTS` (خطوط ۱۸–۱۹) | `tuple[str, str, str]` | `("SpaceGrotesk-Variable.ttf", "Vazirmatn-Variable.ttf", "JetBrainsMono-Variable.woff2")` | قرارداد موجودی باندل: هر سه نام باید از مسیر `/static/fonts/` سرو شوند؛ تغییر نام هر فایل در پوشهٔ استاتیک بدون هم‌زمان‌سازی این تاپل، تست ۳ را قرمز می‌کند |

## ۵) کلاس‌ها و توابع

کلاس و helper وجود ندارد؛ ۴ تابع تست (هر چهار `client` را به‌عنوان پارامتر fixture می‌گیرند).

### جدول ۴ تست — «نام | سناریو | گام‌ها | assertهای کلیدی | قرارداد قفل‌شده»

| # | نام (خطوط) | سناریو | گام‌ها | assertهای کلیدی | چه قراردادی قفل می‌شود |
|---|---|---|---|---|---|
| ۱ | `test_the_login_page_loads_fonts_from_the_package` (۲۲–۲۷؛ docstring خط ۲۳: «A rendered page must point at the local stylesheet and at nothing else») | رندر واقعی صفحهٔ ورود | (۱) `client.get("/admin/login")`؛ (۲) `get_data(as_text=True)` → HTML کامل؛ (۳) سه جستجوی زیررشته | `"/static/fonts/fonts.css" in page`؛ `"fonts.googleapis" not in page`؛ `"fonts.gstatic" not in page` | صفحهٔ رندرشده دقیقاً به استایل‌شیت محلی اشاره می‌کند؛ هر دو میزبان معروف فونت راه‌دور (googleapis برای CSS، gstatic برای باینری) در خروجی رندر ممنوع‌اند |
| ۲ | `test_the_font_stylesheet_is_local_and_served` (۳۰–۳۵) | سرو خود استایل‌شیت | (۱) `client.get("/static/fonts/fonts.css")`؛ (۲) status؛ (۳) شمارش `@font-face`؛ (۴) regex روی کل CSS | `r.status_code == 200`؛ `css.count("@font-face") == 3` با پیام «a bundled family lost its face»؛ `not re.search(r"https?://", css)` با پیام «the font stylesheet phones home» | `fonts.css` از مسیر استاتیک سرو می‌شود؛ دقیقاً سه نما (سه خانوادهٔ باندل‌شده) دارد؛ حتی یک URL (http یا https) در خود CSS وجود ندارد — قرارداد «این فایل هرگز home می‌خواند؟ نه» |
| ۳ | `test_every_bundled_font_file_is_served` (۳۸–۴۴؛ docstring ۳۹–۴۰: «files ship in the wheel via package-data; a missing one would 404 here and render the whole UI in a fallback font») | موجودی و سلامت باینری‌ها | حلقه روی `_FONTS`: `client.get(f"/static/fonts/{name}")`؛ status؛ اندازهٔ بایت | `r.status_code == 200` (با نام فایل به‌عنوان پیام)؛ `len(r.get_data()) > 50_000` با پیام «{name} looks truncated» | هر سه فونت واقعاً در بسته سوار و از `/static/fonts/` سرو می‌شوند؛ آستانهٔ ۵۰,۰۰۰ بایت فایل‌های ناقص/جایگزین‌شده (مثلاً pointer خالی یا Git LFS جاافتاده) را می‌گیرد |
| ۴ | `test_no_template_loads_a_remote_font_host` (۴۷–۵۳؛ docstring ۴۸–۴۹: «Sweep every template, not just the pages with a test: one forgotten <link> reintroduces the leak the moment it renders») | جاروی سورس همهٔ قالب‌ها | (۱) `sorted(_TEMPLATES.glob("*.html"))`؛ (۲) برای هر قالب `read_text(encoding="utf-8")`؛ (۳) دو جستجو با نام فایل به‌عنوان پیام assert | `"fonts.googleapis" not in text`؛ `"fonts.gstatic" not in text` (هر خطا `page.name` را گزارش می‌کند) | هیچ قالبی — حتی قالب‌های بدون تست رندر — نباید میزبان فونت راه‌دور را در سورس داشته باشد؛ پوشش مستقل از رندر (سورس‌سطح) |

## ۶) پوشش ترتیبی فایل

| خطوط | چه چیزی هست | چرا لازم است |
|---|---|---|
| ۱–۹ | docstring مأموریت (T5.8 / Issue #17) | انگیزهٔ حریم خصوصی («هیچ‌چیز از دستگاه خارج نمی‌شود») و خلاصهٔ قرارداد سه‌جزئی |
| ۱۰–۱۳ | importها: `re`، `Path`، `pytest` | ابزار regex و فایل‌سیستی و تزریق fixture |
| ۱۴ | خالی | قالب‌بندی |
| ۱۵ | `from test_web import app_ctx, client` + noqa | تنها اتصال به هارنس؛ بدون آن `client` قابل resolve نیست |
| ۱۶ | خالی | قالب‌بندی |
| ۱۷–۱۹ | `_TEMPLATES` و `_FONTS` | دو ثابت قرارداد: محل جارو و موجودی باندل |
| ۲۰–۲۱ | خالی | قالب‌بندی |
| ۲۲–۲۷ | تست ۱: صفحهٔ ورود | گیت زنجیرهٔ رندر (HTML خروجی) |
| ۲۸–۲۹ | خالی | قالب‌بندی |
| ۳۰–۳۵ | تست ۲: استایل‌شیت | گیت زنجیرهٔ CSS: سه نما، صفر URL |
| ۳۶–۳۷ | خالی | قالب‌بندی |
| ۳۸–۴۴ | تست ۳: باینری‌ها | گیت موجودی + گارد ترانکیشن (‏>۵۰KB) |
| ۴۵–۴۶ | خالی | قالب‌بندی |
| ۴۷–۵۳ | تست ۴: جاروی قالب‌ها | گیت سورس‌سطح مستقل از رندر |

پوشش ۱ تا ۵۳ بدون شکاف؛ فایل در خط ۵۳ (`assert "fonts.gstatic" not in text, page.name`) پایان می‌یابد.

## ۷) بازبینی سخت‌گیرانه

1. **جاروی تست ۴ غیربازگشتی و مقید به چیدمان تخت است (خط ۵۰).** `_TEMPLATES.glob("*.html")` فقط سطح اول پوشه را می‌گیرد؛ امروز templates تخت است (۱۰ فایل: base/error/index/login/setup/settings/user/admin/chat/api_settings — تأیید با LS) اما اگر روزی زیرپوشه‌ای (مثلاً `emails/` یا `partials/`) اضافه شود، قالب‌هایش از گیت ضد-نشتی بیرون می‌مانند بدون هیچ نشانه‌ای. `rglob` جایگزین امن‌تری است.
2. **`_TEMPLATES` سورس repo را می‌سنجد نه بستهٔ نصب‌شده (خط ۱۷).** مسیر از `Path(__file__).parents[1]` ساخته می‌شود؛ در اجرای pytest از checkout درست است، اما تست ۳ در docstringش ادعای wheel/package-data دارد (خط ۳۹) در حالی که موجودی wheel را مستقیم نمی‌سنجد — فقط سرو از اپِ ساخته‌شده در repo را. شکاف معنایی کوچک بین ادعا و مکانیزم.
3. **تست ۲ تعداد نما را دقیق پین می‌کند (خط ۳۴: `== 3`).** پیام خطا («a bundled family lost its face») لحن «حداقل» دارد، اما شرط دقیقاً برابر-۳ است؛ افزودن هر نمای چهارم (مثلاً face جدا برای وزن‌ها یا خانوادهٔ جدید) بدون ویرایش این عدد قرمز است — عمدی اما باید هنگام توسعهٔ تایپوگرافی به‌خاطر آمد.
4. **تست ۱ فقط یک صفحهٔ رندر را می‌بیند.** زنجیرهٔ رندر برای صفحات دیگر (settings/setup/chat) تست رندر ندارد؛ پوشش‌شان فقط از جاروی سورسِ تست ۴ می‌آید. اگر فونت راه‌دور در رانتایم با JS تزریق شود (بدون رشتهٔ literal در قالب — مثلاً از استرینگ چسبانده‌شده)، هر دو گیت ۱ و ۴ از آن رد می‌شوند؛ گیت CSP هدر (در test_web) است که آن لایه را می‌بندد، نه این فایل.
5. **آستانهٔ ۵۰,۰۰۰ بایت (خط ۴۴) عدد جادویی بدون نام است؛** سه فونت واقعی (طبق مستندات باینری، ۱۱۳,۶۷۲ بایت برای JetBrainsMono و مشابه برای بقیه) به‌راحتی می‌گذرانند، اما اگر فونت متغیر جایگزینِ بهینه‌تری زیر ۵۰KB بیاید، تست به‌دروغ قرمز می‌شود — آستانه باید با نیت «ترانکیشن» بازبینی شود.
6. **وابستگی بین‌ماژولی fixtureها (خط ۱۵) با noqa مستند شده اما شکننده به rename است؛** اگر `test_web.py` نام `client`/`app_ctx` را عوض کند، این فایل با خطای جمع‌آوری pytest می‌میرد (نه فراموش‌شدنی — خوب)، ولی اگر fixture را به conftest منتقل کنند و import باقی بماند، بدون خطا بی‌اثر می‌شود. TODO/کد مرده: یافت نشد؛ ریسک امنیتی مستقیم: یافت نشد (نفی‌های دو میزبان شناخته‌شده کامل‌اند).

## ۸) اتصال‌ها

**چه کسی این فایل را import/فراخوانی می‌کند (Grep در src/ و tests/):** هیچ‌کس — فایل تست است. ارجاع‌های متنی: چهار مستند باینری/استایل‌شیت `project-map/src/lazarus/web/static/fonts/` (‏`JetBrainsMono-Variable.woff2.md:18/27/57`، `Vazirmatn-Variable.ttf.md`، `SpaceGrotesk-Variable.ttf.md`، `fonts.css.md`، `README.md.md`) و project-mapهای `src/lazarus/web/app.py.md`، `src/lazarus/web/templates/base.html.md`، `login.html.md`، `setup.html.md` (همه به‌عنوان گیت مصرف‌کنندهٔ همان دارایی‌ها).

**این فایل چه چیزهایی را مصرف می‌کند:**
- از `test_web.py`: fixtureهای `app_ctx` (خط ۴۳–۶۵: پچ home، setup کاربر، create_app) و `client` (خط ۶۸–۷۱: test client) — قرارداد ضمنی: `/admin/login` باید بدون لاگین رندر شود و `/static/fonts/*` مسیر عمومی استاتیک باشد.
- مسیرهای HTTP محصول: `GET /admin/login` (۲۴)، `GET /static/fonts/fonts.css` (۳۱)، `GET /static/fonts/{name}` برای سه نام `_FONTS` (۴۲).
- فایل‌سیستی: `src/lazarus/web/templates/*.html` (۵۰–۵۱) — سورس هر ۱۰ قالب فعلی.
- رشته‌های ممنوعهٔ قراردادی: `fonts.googleapis`، `fonts.gstatic`، `https?://` در CSS؛ رشتهٔ الزامی: `/static/fonts/fonts.css`؛ شمار الزامی: `@font-face == 3` و باندل سه‌تایی `SpaceGrotesk-Variable.ttf` / `Vazirmatn-Variable.ttf` / `JetBrainsMono-Variable.woff2` که باید با محتوای واقعی `src/lazarus/web/static/fonts/` و لینک‌های `base.html:10` / `login.html:8` / `setup.html:8` هم‌خوان بماند.
