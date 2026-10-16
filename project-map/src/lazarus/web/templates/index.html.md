# مستند کامل فایل `src/lazarus/web/templates/index.html`

> تولیدشده در بازبینی عمیق ۴-عاملی LAZARUS · commit 00c699e · tag v5.13.3 · 2026-10-16

## ۱) شناسنامه

| ویژگی | مقدار |
|---|---|
| مسیر | `src/lazarus/web/templates/index.html` |
| تعداد خطوط واقعی | ۲۵۷ (wc -l راستی‌آزمایی شد) |
| حجم | ۱۱۷۳۸ بایت |
| نوع فایل | قالب Jinja2 (HTML + CSS درون‌خطی + JS درون‌خطی) |
| جایگاه در پکیج | لایهٔ وب (`src/lazarus/web/templates/`)، فرزند `base.html` |
| نقش یک‌خطی | صفحهٔ اصلی دو-حالتهٔ پنل ادمین: یا گالری سایت‌های تولیدشده (شاخهٔ `sites`) یا لندینگ-هیرو با افکت تایپ (شاخهٔ خالی) |

## ۲) جایگاه در معماری

این قالب نقطهٔ ورود عمومی (`GET /`) و همچنین `GET /user` پنل ادمین است؛ هر دو مسیر در `app.py` دقیقاً همان `render_template("index.html", sites=_list_output_sites(cfg()))` را صدا می‌زنند (app.py:726 برای روتهٔ `index` و app.py:1174 برای روتهٔ `user_page`). سه context processor سراسری در app.py:655-682 داده‌هایش را تأمین می‌کنند: `version` (از `__version__`)، `output_url` (از `app.config["OUTPUT_URL"]`) و `csrf_token` (اینجا مصرف نمی‌شود). صفحه مالکیت تصمیم «نمایش گالری در برابر لندینگ» را با شرط Jinja `{% if sites %}` بر عهده دارد؛ `sites` فهرستِ `{name, file, size}` است که `_list_output_sites` (app.py:714-722) از اسکن `rglob("*.html")` روی `output_dir` می‌سازد. چون ادمین هرگز فایل تولیدشده را از مبدا خودش سرو نمی‌کند (T1.2)، لینک هر سایت به `output_url + "preview/" + file` ساخته می‌شود. قالب از `base.html` ارث می‌برد و فقط بلاک‌های `title` و `content` را override می‌کند؛ تمام CSS/JS آن محلی و درون‌خطی است و هیچ فایل استاتیک اضافه‌ای نمی‌خواند.

## ۳) وابستگی‌ها

فایل غیر-py است؛ وابستگی‌ها «ارجاع مفهومی»‌اند نه import:

| وابسته | از کجا | دقیقاً برای چه |
|---|---|---|
| `base.html` | `{% extends %}` خط ۱ | اسکلت HTML، nav، CSS متغیرها (`--surface-2`، `--border`، `--text-main`، `--text-muted`، `--text-subtle`، `--primary`، `--brand-500`، `--brand-700`) و بلاک‌های `title`/`content` |
| `sites` | روتهٔ رندرکننده (app.py:726/1174 ← `_list_output_sites` app.py:714-722) | حلقهٔ گالری؛ هر عضو `{name: stem, file: مسیر نسبی posix, size: بایت}` |
| `output_url` | context processor (app.py:672-682) | شرط خط ۱۱ و ساخت لینک preview در خط ۱۲ |
| `version` | context processor (app.py:655-664، از `__version__`) | نمایش `v{{ version }}` در خط ۱۸۶ |
| `JetBrains Mono` | فونت تعریف‌شده در base/static | فقط در `font-family` خط ۳۱ (با fallback `monospace`) |
| `fadeUp`/`blink` | `@keyframes` تعریف‌شده در همین فایل (خطوط ۴۵ و ۵۷) | انیمیشن‌های ورود و کرسر |

## ۴) ثابت‌ها و متغیرهای سطح ماژول

قالب HTML است؛ معادل «سطح ماژول»، متغیرهای JS بالای اسکریپت و selectorهای CSS کلیدی‌اند:

| نام | نوع | مقدار/پیش‌فرض | نقش و اثر |
|---|---|---|---|
| `phrases` | `const Array<string>` | `['pip install -e .','lazarus --host 0.0.0.0','describe your site in chat','proposal → blueprint → build','preview → publish']` (خط ۲۳۶) | ۵ عبارت تایپ‌شوندهٔ ترمینال؛ بازتاب واقعی پایپ‌لاین محصول (install → run → chat → proposal/blueprint → preview/publish) |
| `el` | `const Element` | `document.getElementById('typedText')` (خط ۲۳۷) | مقصد متن تایپ؛ عنصر span خط ۱۷۰ |
| `phraseIdx` | `let number` | `0` | اندیس عبارت جاری؛ با `% phrases.length` می‌چرخد (خط ۲۴۹) |
| `charIdx` | `let number` | `0` | اندیس کاراکتر جاری؛ در تایپ `++` و در پاک‌کردن `--` |
| `deleting` | `let boolean` | `false` | فاز تایپ/پاک‌کردن ماشین حالت |
| `delay` | `let number` | `80` (خط ۲۳۸) | تأخیر setTimeout؛ **مقداردهی اولیه مرده است** — اولین استفاده داخل `type()` پیش از هر خواندنی بازنویسی می‌شود (یافتهٔ ۷-۴) |
| selectorهای CSS | کلاس | `.home-hero`, `.code-terminal`, `.prompt`, `.typed`, `.cursor-blink`, `.home-title`, `.home-subtitle`, `.home-cta`, `.home-stats`, `.stat-item/.stat-value/.stat-label`, `.home-features`, `.feature-card(-icon)`, `.home-links`, `.home-link` | کل سیستم بصری لندینگ؛ همهٔ مقادیر از CSS variables پوستهٔ base.html می‌خوانند |
| `--brand-500`/`--brand-700` | CSS var | تعریف در base.html | گرادیان دکمهٔ CTA (خط ۶۱) |

## ۵) کلاس‌ها و توابع

فایل فقط یک تابع JS دارد (به‌علاوهٔ دو بلاک Jinja حلقه/شرط که در بخش ۶ پوشش داده شده‌اند):

### `function type()` — خط ۲۳۹ (فراخوانی اولیه خط ۲۵۴)

- **ورودی:** هیچ (از متغیرهای سطح اسکریپت `phrases/el/phraseIdx/charIdx/deleting/delay` می‌خواند و می‌نویسد).
- **خروجی:** هیچ؛ عوارض جانبی: تغییر `el.textContent`، به‌روزرسانی ۴ متغیر حالت، و زمان‌بندی مجدد خودش با `setTimeout(type, delay)` (خط ۲۵۲) — یک ماشین حالت بازگشتی بی‌پایان.
- **raises:** اگر `#typedText` در DOM نباشد (شاخهٔ `sites`)، این تابع اصلاً تعریف/اجرا نمی‌شود چون کل `<script>` داخل شاخهٔ `{% else %}` است (خط ۱۹) — پس بدون null-deref.
- **منطق گام‌به‌گام:**
  1. `current = phrases[phraseIdx]` (خط ۲۴۰).
  2. **فاز تایپ** (`!deleting`، خطوط ۲۴۱-۲۴۵): `el.textContent = current.substring(0, charIdx + 1)`؛ `charIdx++`؛ اگر به انتهای عبارت رسید → `deleting = true` و `delay = 2000` (مکث ۲ ثانیه‌ای کامل‌نمایی)؛ در غیر این صورت `delay = 60 + Math.random() * 40` (تایپ نامنظم انسانی ۶۰-۱۰۰ms).
  3. **فاز پاک‌کردن** (خطوط ۲۴۶-۲۵۰): `el.textContent = current.substring(0, charIdx - 1)`؛ `charIdx--`؛ اگر به صفر رسید → `deleting = false`، `phraseIdx = (phraseIdx + 1) % phrases.length`، `delay = 400` (مکث بین عبارت‌ها)؛ در غیر این صورت `delay = 30` (پاک‌کردن سریع‌تر از تایپ).
  4. `setTimeout(type, delay)` (خط ۲۵۲) — حلقهٔ همیشه‌فعال؛ در تب مخفی توسط مرورگر throttle می‌شود.
  5. فراخوانی دستی `type()` در خط ۲۵۴ اجرای ماشین را شروع می‌کند.
- **addListener ندارد؛ fetch/EventSource ندارد** — تنها JS این فایل همین تایپ‌رایتر است و هیچ تعامل شبکه‌ای ندارد.

### جدول عناصر تعاملی/شناسه‌دار

| عنصر | خط | رفتار |
|---|---|---|
| `<span id="typedText">` | ۱۷۰ | هدف `type()`؛ خالی شروع می‌شود |
| `<a class="home-cta" href="/admin/chat">` | ۱۷۵-۱۷۸ | CTA اصلی «Start building» — لینک ساده، بدون JS |
| `<a class="home-link" href="/admin/chat">` | ۲۲۰-۲۲۳ | «Open Chat» |
| `<a class="home-link" href="/admin">` | ۲۲۴-۲۲۷ | «Settings» |
| `<a class="home-link" href="/admin/settings/api">` | ۲۲۸-۲۳۱ | «API Config» |
| `<a href="{{ output_url }}preview/{{ site.file }}" target="_blank" rel="noopener">` | ۱۲ | تنها لینک خارج‌رونده به مبدا خروجی؛ `rel="noopener"` امنیت tab-nabbing را پوشش می‌دهد |

## ۶) پوشش ترتیبی فایل

| خطوط | چه چیزی هست | چرا لازم است |
|---|---|---|
| ۱ | `{% extends "base.html" %}` | اتصال به اسکلت مشترک پنل |
| ۲ | `{% block title %}Lazarus{% endblock %}` | عنوان تب مرورگر |
| ۴ | `{% block content %}` | آغاز بلاک محتوای overrideشونده |
| ۵ | `{% if sites %}` | تصمیم‌ساز اصلی: گالری یا لندینگ (T1.2) |
| ۶ | `<div style="padding:0;">` | ظرف گالری؛ padding صفر برای تمام-عرض بودن |
| ۷ | `{% for site in sites %}` | حلقهٔ روی سایت‌های تولیدشده |
| ۸ | `<div style="text-align:center;padding:60px 20px;">` | بلوک هر سایت، وسط‌چین |
| ۹ | `<h2>{{ site.name }}</h2>` | نام سایت (stem فایل)؛ autoescape فعال → امن |
| ۱۰ | توضیح انگلیسی «A generated site is served from its own origin…» | مستندسازی مفهوم جدایی مبدا (T1.2) برای کاربر |
| ۱۱ | `{% if output_url %}` | فقط وقتی سرور خروجی بالا آمده لینک بده |
| ۱۲ | لینک `{{ output_url }}preview/{{ site.file }}` + دکمهٔ گرادیانی «Open site ↗» + `target="_blank" rel="noopener"` | تنها راه رسیدن به سایت تولیدشده؛ تب جدید ایزوله |
| ۱۳-۱۵ | `{% else %}` + پیام قرمز «The output server is not running — restart Lazarus to reach this site.» | حالت لینک‌ناپذیر: پیام صادقانه به‌جای لینک شکسته (هم‌راستا با docstring app.py:672-682) |
| ۱۶-۱۷ | بستن div و `{% endfor %}` | پایان هر عضو حلقه |
| ۱۸-۱۹ | بستن ظرف و `{% else %}` | ورود به شاخهٔ لندینگ (بدون سایت تولیدشده) |
| ۲۰-۲۷ | `<style>` آغاز و `.home-hero` | ظرف مرکز-چین تمام‌صفحه با `min-height: calc(100vh - 56px)` (جفت‌شده به ارتفاع nav در base.html) |
| ۲۸-۳۷ | `.code-terminal` | جعبهٔ شبیه‌ساز ترمینال با فونت JetBrains Mono، LTR، انیمیشن fadeUp با تأخیر ۰.۱s |
| ۳۸-۴۴ | `.prompt`, `.typed`, `.cursor-blink` | سه جزء ترمینال: `$` بنفش، متن، کرسر ۲px چشمک‌زن (`blink 1s step-end infinite`) |
| ۴۵ | `@keyframes blink { 50%{opacity:0} }` | چشمک کرسر |
| ۴۶-۵۱ | `.home-title` | تیتر با فونت `clamp(2rem, 1.5rem + 3vw, 3rem)`، ورود fadeUp با تأخیر ۰.۲s و `forwards` |
| ۵۲-۵۶ | `.home-subtitle` | زیرعنوان ۱.۱۲۵rem با max-width 32rem، تأخیر ۰.۳s |
| ۵۷ | `@keyframes fadeUp` | حرکت استاندارد ورود: `translateY(20px)+opacity:0 → 0/1` |
| ۵۸-۶۶ | `.home-cta` | دکمهٔ قرصی گرادیان brand-500→700 با `border-radius:9999px`، تأخیر ۰.۴s |
| ۶۷-۷۵ | `.home-cta::before` | دایرهٔ ripple سفید ۱۰٪ از مرکز، `width/height:0` |
| ۷۶-۷۸ | حالت‌های hover/active | hover: بالا-آمدن ۲px + سایهٔ بنفش + ripple تا ۳۰۰px؛ active: `scale(0.97)` |
| ۷۹ | `.home-cta svg` | ابعاد آیکون ۱۸px |
| ۸۱-۹۵ | `.home-stats`, `.stat-item`, `.stat-value`, `.stat-label` | سه شمارندهٔ نمایشی؛ `tabular-nums` و برچسب uppercase با letter-spacing |
| ۹۷-۱۰۱ | `.home-features` | گرید ۳ستونه با max-width 640px، تأخیر ۰.۷s |
| ۱۰۲-۱۱۱ | `.feature-card` + hover | کارت سطح ۲ با قاب؛ hover: قاب primary و بالا-آمدن با سایه |
| ۱۱۲-۱۲۰ | `.feature-card-icon` + `.green/.blue/.purple` | بج‌های ۳۲px با پس‌زمینهٔ شفاف رنگی (سبز #22c55e، آبی #3b82f6، بنفش #a78bfa) |
| ۱۲۱-۱۲۷ | `.feature-card h3/p` | تایپوگرافی کارت (h3 ۰.۸۱۲۵rem، p ۰.۷۵rem) |
| ۱۲۹-۱۴۵ | `.home-links`, `.home-link` + hover + svg | ردیف چیپ‌های لینک، تأخیر ۰.۸s؛ hover با هالهٔ بنفش ۵٪ |
| ۱۴۷-۱۶۰ | `@media (max-width: 640px)` | تک‌ستونه‌کردن features، wrap کردن stats، کوچک‌سازی تیتر/CTA، ستون‌شدن links، قواعد `.home-icon` (کد مرده — یافتهٔ ۷-۳) |
| ۱۶۱-۱۶۴ | `@media (max-width: 380px)` | تیتر ۱.۵rem و gap کمتر برای موبایل باریک |
| ۱۶۵ | `</style>` | پایان CSS |
| ۱۶۷-۱۷۲ | `.home-hero` + `.code-terminal` | مارک‌آپ ترمینال: `$`، `#typedText`، کرسر |
| ۱۷۳ | `<h1 class="home-title">L A Z A R U S</h1>` | تیتر با حروف فاصله‌دار (بدون letter-spacing CSS — فاصله در خود متن) |
| ۱۷۴ | زیرعنوان انگلیسی «AI-Powered CMS. Describe your website in natural language…» | pitch محصول |
| ۱۷۵-۱۷۸ | CTA `href="/admin/chat"` با SVG حباب-چت + «Start building» | دعوت به اکشن؛ برای کاربر ناشناس به login ریدایرکت می‌شود (require_login در app.py:816-820) |
| ۱۸۰-۱۹۳ | `.home-stats` | سه آمار: «Ready/Status»، «v{{ version }}/Version»، «AI/CMS» — دو تای اول ثابت و تزئینی |
| ۱۹۵-۲۱۷ | `.home-features` | سه کارت: Instant Deploy (چک‌دایرهٔ سبز، خط ۱۹۸)، Private by Default (سپر آبی، خط ۲۰۵)، Smart AI (علامت سؤال بنفش، خط ۲۱۲) |
| ۲۱۹-۲۳۲ | `.home-links` | سه چیپ: Open Chat→`/admin/chat`، Settings→`/admin`، API Config→`/admin/settings/api` — همه hardcode بدون `url_for` |
| ۲۳۵-۲۳۸ | آغاز `<script>` و تعریف `phrases/el/state` | داده و حالت تایپ‌رایتر (به بخش ۵) |
| ۲۳۹-۲۵۳ | `function type()` + `setTimeout` | ماشین حالت تایپ/پاک‌کردن (به بخش ۵) |
| ۲۵۴ | `type();` | شروع انیمیشن |
| ۲۵۵-۲۵۷ | `</script>` ، `{% endif %}` ، `{% endblock %}` | بستن شاخهٔ else، شرط sites و بلاک content |

## ۷) بازبینی سخت‌گیرانه

1. **خط ۱۲ — ساخت لینک با الحاق رشته‌ای و بدون encoding:** `{{ output_url }}preview/{{ site.file }}` نه `url_for` است و نه percent-encoding؛ `site.file` از `relative_to(...).as_posix()` می‌آید (app.py:719-720) و می‌تواند شامل `/` (زیرپوشه) یا فاصله/کاراکترهای خاص در نام فایل تولیدشده باشد → href خراب. دقیقاً همان الگوی ثبت‌شده در admin.html:113.
2. **خطوط ۱۵۶-۱۵۷ — کد مردهٔ CSS:** قواعد `.home-icon` و `.home-icon svg` در media query هیچ عنصر متناظری در مارک‌آپ ندارند (هیچ `home-icon` دیگری در فایل نیست) — باقی‌ماندهٔ نسخهٔ قبلی هیرو.
3. **خط ۲۳۸ — مقداردهی مردهٔ `delay = 80`:** اولین مصرف `delay` داخل `type()` پیش از هر `setTimeout` بازنویسی می‌شود؛ initializer بی‌اثر است.
4. **خطوط ۵-۱۸ — پنهان‌شدن کامل ناوبری محتوایی در حالت گالری:** به‌محض وجود یک فایل html در output_dir، هیرو، CTA و هر سه چیپ لینک حذف می‌شوند و کاربر فقط فهرست سایت‌ها را می‌بیند؛ رفتار عمدی و قفل‌شده با تست (test_cleanup.py:49-59) اما ناوبری به Settings/API را فقط nav مشترک base.html تأمین می‌کند.
5. **خطوط ۱۷۵/۲۲۰/۲۲۴/۲۲۸ — hardcode مسیرها بدون `url_for`:** سه لینک داخلی با رشتهٔ خام؛ تست فقط `url_for('preview'` را منع می‌کند (test_cleanup.py:59) پس این‌ها باقی‌اند؛ اجرای اپ زیر url-prefix خارجی می‌شکند.
6. **خط ۲۴ — عدد جادویی ۵۶:** `calc(100vh - 56px)` به ارتفاع nav در base.html جفت نامشه؛ تغییر ارتفاع هدر در base یعنی هیرو بلندتر/کوتاه‌تر از viewport.
7. **دسترس‌پذیری (a11y):** خط ۱۷۳ تیتر «L A Z A R U S» با فاصله در خود متن → screen reader حرف‌به‌حرف می‌خواند (باید `letter-spacing` یا `aria-label` می‌بود)؛ `#typedText` و `.cursor-blink` (خطوط ۱۷۰-۱۷۱) بدون `aria-hidden` متن دائماً-متحرک را به AT می‌دهند؛ هیچ `prefers-reduced-motion` برای ۵ انیمیشن fadeUp/blink رعایت نشده.
۸. **کارایی جزئی:** حلقهٔ `setTimeout` بی‌پایان (خط ۲۵۲) حتی وقتی صفحه در تب پس‌زمینه است ادامه دارد (throttle مرورگر تنها تخفیف است) و ۵ انیمیشن `forwards` پس از پایان نگه داشته می‌شوند — اثر عملی ناچیز.
9. **امنیت:** `{{ site.name }}`، `{{ site.file }}`، `{{ output_url }}`، `{{ version }}` همگی با autoescape پیش‌فرض Jinja رندر می‌شوند → تزریق HTML از نام فایل تولیدشده ممکن نیست؛ `rel="noopener"` موجود است؛ **ریسک امنیتی فعال یافت نشد**.
10. **TODO/کد مردهٔ دیگر:** غیر از بندهای ۲ و ۳، یافت نشد.

## ۸) اتصال‌ها

**چه کسی این قالب را رندر می‌کند (Grep render_template در src/):**
- `app.py:726` — روتهٔ `GET /` (`index`): `render_template("index.html", sites=_list_output_sites(cfg()))`
- `app.py:1174` — روتهٔ `GET /user` (`user_page`): همان رندر عیناً؛ این قالب **user.html را مصرف نمی‌کند** و user.html یتیم است.

**چه چیزی را مصرف می‌کند:** `base.html` (extends)، context processorهای `version`/`output_url` (app.py:655-664/672-682)، `_list_output_sites` (app.py:714-722).

**تست‌های متصل (Grep در tests/):**
- `tests/test_web.py:130-133` — `test_admin_root_renders_landing_not_generated_site`: `GET /` باید ۲۰۰ باشد و رشتهٔ «GENERATED SITE» در خروجی نباشد (قرارداد: `/` هرگز خودِ سایت تولیدشده را سرو نمی‌کند).
- `tests/test_cleanup.py:49-59` — `test_the_home_page_no_longer_renders_the_dead_sites_branch`: با حذف `output_dir/index.html` شاخهٔ هیرو (`home-hero`) باید رندر شود و `url_for('preview'` در صفحه نباشد (قرارداد: لینک preview با url_for ساخته نمی‌شود؛ گالری فقط برای فایل‌های واقعی).
- `tests/test_web.py:124-127` — غیرمستقیم: `/index.html` روی ادمین باید 404 باشد (قالب هم‌نام فایل تولیدشده اشتباه گرفته نشود).
