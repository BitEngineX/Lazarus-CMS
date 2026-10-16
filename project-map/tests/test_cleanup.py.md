# مستند کامل فایل `tests/test_cleanup.py`

> تولیدشده در بازبینی عمیق ۴-عاملی LAZARUS · commit 00c699e · tag v5.13.3 · 2026-10-16

## ۱) شناسنامه

| ویژگی | مقدار |
|---|---|
| مسیر | `tests/test_cleanup.py` |
| تعداد خطوط واقعی | ۵۹ (خط ۱ تا ۵۹)؛ خاتمه با newline |
| حجم | ۲۳۷۴ بایت |
| نوع فایل | Python — ماژول تست pytest؛ کوچک‌ترین فایل مأموریت |
| جایگاه در پکیج | لایهٔ تست؛ رگرسیونِ «دستهٔ پاک‌سازی T6» (Issue #18) با دو مالک متفاوت: `modules/toolchain.py` (publish) و `web/templates/index.html` (صفحهٔ خانه) |
| نقش یک‌خطی | قفل‌کردن دو تغییر رفتارِ دستهٔ پاک‌سازی + اثبات صفر-مصرف‌کننده‌بودنِ نمادهای حذف‌شده |

docstring (۱–۹): «مرده همان مرده است» — هر نماد حذف‌شده هنگام برداشتن تسک و هنگام نوشتن این فایل شمارش rg مصرف‌کنندهٔ صفر داشت. دو تغییر رفتاری تست واقعی می‌گیرند: (۱) هرس نباید به دایرکتوری‌هایی که مانیفست publish نمی‌شناسد دست بزند، (۲) صفحهٔ خانه باید بدون متغیر همیشه‌خالی `sites` که قبلاً به آن داده می‌شد رندر شود.

## ۲) جایگاه در معماری

این فایل در لایهٔ تست، دو نقطهٔ دور از هم را قفل می‌کند: تابع خصوصی `toolchain._prune_empty` (toolchain.py:599–۶۱۹+) که بعد از publish دایرکتوری‌های خالی‌شده را عمیق‌ترین اول و همراه والدینِ خالی حذف می‌کند — با گارد سختِ «فقط دایرکتوری که واقعاً فایل published داشته، نه هر دایرکتوری خالی»؛ و شاخهٔ خالیِ قالب `index.html` (`{% if sites %}` در خط ۵ و بلوک `.home-hero` در ۱۶۷) که اکنون `sites` واقعی از `_list_output_sites` (app.py:714-722) می‌خورد (T1.2) و در نبود خروجی، hero بدون هیچ ارجاع preview رندر می‌شود. فراخوان‌شده‌ها: فقط pytest/CI؛ هیچ چیز از src/tests آن را import نمی‌کند؛ در عوض fixture `app_ctx` را از `test_web.py` قرض می‌گیرد (الگوی سه‌گانهٔ test_web_security/test_cleanup/test_fonts). اجرا آفلاین؛ تست‌های prune فقط روی tmp_path و تست صفحه از `app.test_client()`.

## ۳) وابستگی‌ها

| واردشده | از کجا | دقیقاً برای چه |
|---|---|---|
| `Path` | `pathlib` (خط ۱۰) | **مرده** — هیچ `Path(` در فایل نیست؛ مسیرها از `tmp_path` (که خودش Path است) مشتق می‌شوند |
| `toolchain` | `lazarus.modules` (خط ۱۲) | فراخوانی مستقیم تابع خصوصی `toolchain._prune_empty` (۳۲، ۴۴) |
| `app_ctx` | `tests/test_web.py` (خط ۱۴، با `# noqa: F401 -- pytest fixture import`) | fixture سه‌تایی `(app, cfg, password)` با workspace در tmp_path — برای تست صفحهٔ خانه |

## ۴) ثابت‌ها و متغیرهای سطح ماژول

| نام | نوع | مقدار/پیش‌فرض | نقش و اثر |
|---|---|---|---|
| (متغیر ماژولی) | — | — | **هیچ** — هیچ انتسابی در سطح ماژول نیست؛ فایل فقط سه import، سه تابع تست و fixture قرضی دارد |

## ۵) کلاس‌ها و توابع

هیچ کلاس/fixture/helper‌ای در این فایل تعریف نمی‌شود؛ fixture `app_ctx` کامل در `test_web.py:44-65` تعریف شده و برای این فایل همین‌قدر مهم است که: `Path.home→tmp_path`، `complete_setup("ali","testpass123")`، ساخت `output_dir/index.html` + `style.css` + `secret.html` بیرونی، `create_app()` با `TESTING=True` و `OUTPUT_URL="http://localhost:5200/"`.

| نام (خط) | سناریو | گام‌ها | assertهای کلیدی | چه قراردادی قفل می‌شود |
|---|---|---|---|---|
| `test_prune_empty_takes_only_what_the_manifest_emptied` (۱۷) | XD-19: سویپِ قبلی کل درخت خروجی را rglob می‌کرد و هر دایرکتوری خالی — حتی دایرکتوری کاربر — را حذف می‌کرد؛ اکنون فقط دایرکتوریِ دارندهٔ فایل published و والدین خالی‌شده‌اش می‌روند | `stale_root = tmp_path/"old"/"deep"` با `gone.css` پر؛ `user_dir = tmp_path/"user_notes"` خالی («و هیچ کار ما نیست»)؛ unlink فایل (شبیه‌سازیِ «publish قبل از هرس لینک را برداشت؛ دایرکتوری‌های خالی‌مانده ورودیِ `_prune_empty`اند» — کامنت ۲۹–۳۰)؛ `toolchain._prune_empty([stale_root], tmp_path)` | `not stale_root.exists()` («دایرکتوری خالی‌شده توسط مانیفست باید هرس شود» — والدِ `old` هم با آن)؛ `user_dir.exists()` («دایرکتوری خالیِ ساختهٔ کاربر باید بماند») | قرارداد انتخاب‌گری `_prune_empty` (toolchain.py:604-607): «خروجی سایتِ تولیدی را سرو می‌کند اما برای تمیزکاریِ ما نیست» — فقط ورودی صریحِ مانیفست + والدین خالی؛ نه rglob سراسری |
| `test_prune_empty_never_eats_the_root` (۳۸) | ریشهٔ publish هرگز نباید حذف شود | `root = tmp_path/"output"` و `child = root/"assets"` خالی؛ `toolchain._prune_empty([child], root)` | `root.exists()` («خود ریشهٔ publish هرگز نباید حذف شود») | گارد `while path != root` (toolchain.py:612): صعود از والدین خالی در ریشه می‌ایستد؛ `rmdir` فقط وقتی خالی موفق است (۶۱۷) |
| `test_the_home_page_no_longer_renders_the_dead_sites_branch` (۴۹) | شاخهٔ گالری حالا برای فایل‌های خروجی واقعی زنده است (T1.2)؛ آنچه قفل می‌شود خودِ شرط است: با هیچ خروجی، hero رندر شود و هیچ چیز در صفحه به preview iframe ارجاع ندهد | `app, cfg, _ = app_ctx`؛ `(cfg.output_dir/"index.html").unlink()` («شاخهٔ قالب را اجباری می‌کند» — sites خالی می‌شود)؛ `client = app.test_client()`؛ `page = client.get("/")` | `"home-hero" in page` («شاخهٔ hero همان است که باید رندر شود»)؛ `"url_for('preview'" not in page` | قرارداد صفحۀ خانه: مسیر `/` با `sites=_list_output_sites(cfg())` (app.py:726) رندر می‌کند و با sites خالی شاخهٔ `{% if sites %}` خاموش و hero روشن است؛ رشتهٔ `url_for('preview'` (که فقط شاخهٔ گالری می‌سازد) نباید در خروجی خالی باشد |

## ۶) پوشش ترتیبی فایل

| خطوط | چه چیزی هست | چرا لازم است |
|---|---|---|
| ۱–۹ | docstring ماژول | وضعیت T6/Issue #18: صفر rg برای نمادهای حذف‌شده + دو تغییر رفتاری |
| ۱۰ | `from pathlib import Path` | مرده (میراث پیش‌نویس؛ تست‌ها از tmp_path مشتق می‌کنند) |
| ۱۲ | import toolchain | هدف تست‌های prune |
| ۱۴ | import `app_ctx` از test_web | قرض fixture وب با noqa |
| ۱۷–۳۵ | تست انتخاب‌گری prune | stale هرس، user_dir زنده |
| ۳۸–۴۶ | تست مصونیت ریشه | root هرگز حذف نمی‌شود |
| ۴۹–۵۹ | تست شاخهٔ خالی صفحهٔ خانه | hero + نبود ارجاع preview |

پوشش ۱ تا ۵۹ بدون شکاف.

## ۷) بازبینی سخت‌گیرانه

1. **خط ۱۰ (import مرده):** `Path` وارد و هرگز مصرف نشده — هر دو تست مسیرها را از `tmp_path` می‌سازند؛ تنها import زائدی که در یک فایل «پاک‌سازی» باقی مانده است (نمادین اما قابل حذف).
2. **خط ۳۸–۴۶ (assert ناتمام در جهت مقابل):** تست فقط بقای root را قفل می‌کند؛ حذف شدن `child` (رفتار موردانتظار سویپ برای دایرکتوری خالی که مانیفست شناخته) assert نمی‌شود — اگر `_prune_empty` روزی هیچ‌چیز را حذف نکند، این تست هم سبز می‌ماند و گارد root بی‌معنا می‌شود.
3. **خط ۵۹ (قفل رشته‌محور):** `"url_for('preview'" not in page` به شکل دقیق صدا زدن url_for گره است؛ اگر قالب همان مرجع مرده را با URL هاردکد `/preview/...` بنویسد، assert سبز می‌ماند و شاخهٔ مرده برمی‌گردد — یک `"preview" not in page` فراگیرتر بود.
4. **خط ۵۵ (وابستگی به محتوای fixture):** unlink `index.html` به این تکیه دارد که `app_ctx` دقیقاً همان فایل را ساخته (test_web.py:52-53)؛ اگر fixture فایل دیگری بگذارد، sites خالی نمی‌شود و تست قرمزِ گمراه‌کننده می‌دهد.
5. **خطوط ۳۲/۴۴ (کوپلینگ white-box):** `_prune_empty` تابع خصوصی است؛ هر rename/restructure در toolchain این فایل را می‌شکند حتی با ثابت ماندن رفتار publish بیرونی — همان tradeoff آگاهانهٔ تست‌های ناحیهٔ C.
6. **پوشش‌نایافته:** شاخهٔ مثبت گالری (sites پر) در صفحهٔ خانه اینجا قفل نمی‌شود (docstring آن را به T1.2 و test_web.py ارجاع می‌دهد)؛ و رفتار `_prune_empty` با ورودی تکراری/دایرکتوری غایب نیز بی‌تست است (`seen` set در toolchain.py:609).
7. TODO / ریسک امنیتی / کد مردهٔ دیگر: **یافت نشد**.

## ۸) اتصال‌ها

**چه چیزهایی این فایل را مصرف می‌کنند؟** با Grep در `src/` و `tests/`: هیچ فایلی `test_cleanup` را import یا ارجاع نمی‌کند؛ اجرا از طریق pytest/CI. (مستند project-map آن را از مصرف‌کنندگان fixture `test_web.py` شمرده است — ارجاع متنی.)

**این فایل چه چیزهایی را مصرف می‌کند؟**
- `src/lazarus/modules/toolchain.py` — `_prune_empty` (۵۹۹–۶۱۹+: مرتب‌سازی deepest-first با `sorted(..., key=len(p.parts), reverse=True)` در ۶۱۰، گارد `path != root` در ۶۱۲، `rmdir` فقط-خالی ۶۱۷، شکست آرام روی OSError ۶۱۸–۶۱۹)؛ فراخوان‌کنندهٔ واقعی آن جریان publish در همان ماژول است.
- `tests/test_web.py` — fixture `app_ctx` (۴۴–۶۵) با کلیدهای `output_dir` و `create_app`.
- `src/lazarus/web/app.py` — مسیر خانه `/` با `render_template("index.html", sites=_list_output_sites(cfg()))` (۷۲۶) و `_list_output_sites` (۷۱۴–۷۲۲).
- `src/lazarus/web/templates/index.html` — شرط `{% if sites %}` (۵)، حلقهٔ گالری (۷)، بلوک `.home-hero` (۱۶۷)؛ قرارداد نبودِ `url_for('preview'...` در شاخهٔ خالی.
