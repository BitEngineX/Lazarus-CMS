# مستند کامل فایل `src/lazarus/web/templates/admin.html`

> تولیدشده در بازبینی عمیق ۴-عاملی LAZARUS · commit 00c699e · tag v5.13.3 · 2026-10-16

## ۱) شناسنامه

| ویژگی | مقدار |
|---|---|
| مسیر نسبی | `src/lazarus/web/templates/admin.html` |
| تعداد خطوط واقعی | ۱۶۲ (با `wc -l` راستی‌آزمایی شد) |
| نوع فایل | قالب Jinja2 (HTML با `<style>` داخلی، بدون `<script>` مستقل) |
| جایگاه در پکیج | `lazarus.web.templates` — یکی از ۱۰ قالب پوشهٔ `templates/` (base، index، user، setup، login، error، admin، chat، settings، api_settings) |
| نقش یک‌خطی | صفحهٔ داشبورد ادمین پس از ورود (`GET /admin`) — خوش‌آمدگویی، ۴ کارت آماری، فهرست سایت‌های تولیدشده، میان‌برهای سریع و «فعالیت اخیر» |

## ۲) جایگاه در معماری

این فایل نقطهٔ فرود صفحهٔ مدیریت (admin plane) است و فقط توسط `admin()` در `src/lazarus/web/app.py:809-814` رندر می‌شود؛ آن روته پس از `require_login()` قالب را با `sites=_list_output_sites(cfg())` و `config=cfg().public_data()` فرامی‌خواند. `admin.html` با `{% extends "base.html" %}` (خط ۱) روی اسکلت مشترک می‌نشیند و مالکیت کامل بلاک‌های `title` و `content` را می‌گیرد؛ هر CSS لازم را به‌صورت inline در همان فایل حمل می‌کند (خطوط ۵–۷۰) و هیچ فایل JS/CSS خارجی دیگری نمی‌خواند. مالکیت محتوایی آن: نمایش تعداد سایت‌های ساخته‌شده از `sites`، پیوند به چت (`/admin/chat`)، تنظیمات (`/admin/settings`)، پیکربندی API (`/admin/settings/api`) و فرم خروج (`POST /logout`) با فیلد CSRF. این صفحه هرگز خودش خروجی تولیدشده را سرو نمی‌کند (مرز اعتماد T1.2)؛ لینک پیش‌نمایش را به origin خروجی (`output_url`) می‌سپارد. همهٔ متغیرهای سراسری (`version`، `csrf_token`، `output_url`) را context processorهای `app.py:655-682` تزریق می‌کنند، نه این قالب.

## ۳) وابستگی‌ها

فایل قالب است؛ واردکردن پایتونی ندارد. ارجاع‌های مفهومی:

| ارجاع | از کجا | دقیقاً برای چه |
|---|---|---|
| `{% extends "base.html" %}` (خط ۱) | `templates/base.html` | اسکلت HTML، هدر/ناوبری، متغیرهای سراسری، fetch-wrapper |
| بلاک `title` / `content` | بلاک‌های تعریف‌شده در `base.html` | جای‌گذاری عنوان صفحه و بدنه |
| `session` | Flask session (ساخت در `app.py:788-789`) | نمایش نام کاربر با کلید `user` و پیش‌فرض `'Admin'` (خطوط ۷۵، ۱۵۵) |
| `sites` | آرگومان روت `app.py:813` ← `_list_output_sites(cfg())` در `app.py:714-722` | فهرست dictهای `{"name": f.stem, "file": rel_posix, "size": st_size}` |
| `version` | context processor `inject_version` در `app.py:655-664` (`__version__`) | نمایش نسخه در کارت چهارم (خط ۱۰۲) و فعالیت اخیر (خط ۱۵۶) |
| `csrf_token` | context processor `inject_csrf` در `app.py:666-670` | فیلد مخفی فرم خروج (خط ۱۴۲) |
| `output_url` | context processor `inject_output_url` در `app.py:672-682` (`app.config["OUTPUT_URL"]` یا `""`) | ساخت لینک پیش‌نمایش (خطوط ۱۱۲–۱۱۶، ۱۲۲) |
| `config` | آرگومان روت `app.py:814` | **به قالب پاس می‌شود اما در هیچ خطی مصرف نمی‌شود** (یافتهٔ بخش ۷) |
| روتهای هاردکد `/admin/chat`، `/admin/settings`، `/admin/settings/api`، `/logout` | `app.py:816`، `app.py:822`، `app.py:828`، `app.py:795` | مقصدهای لینک‌ها و اکشن فرم — بدون `url_for` |

## ۴) ثابت‌ها و متغیرهای سطح ماژول

در قالب Jinja «سطح ماژول» یعنی مقادیر ثابت داخل `<style>` و مقصد hardcode شده. جدول کامل:

| نام | نوع | مقدار/پیش‌فرض | نقش و اثر |
|---|---|---|---|
| `@keyframes fU` (خط ۸) | keyframes CSS | `from{opacity:0; translateY(16px)}` → `to{opacity:1; translateY(0)}` | انیمیشن ورود fade-up که سه بخش صفحه با تأخیر پلکانی `.1s/.2s/.3s` آن را اجرا می‌کنند |
| `.dash` (۶) | کلاس CSS | padding 2rem؛ max-width 1200px؛ مرکز | کانتینر ریشهٔ داشبورد |
| `.dash-welcome` (۷) | کلاس CSS | flex، فاصلهٔ ۲rem پایین، `animation: fU .6s ease-out .1s forwards` | نوار خوش‌آمد |
| `.dash-stats` (۱۵) | کلاس CSS | grid ۴ستونه، gap 1rem، `fU ... .2s` | ردیف کارت‌های آمار |
| `.stat-card` (۱۶–۱۷) | کلاس CSS | شیشه‌ای (rgba(30,30,40,.6) + blur 12px)، حاشیهٔ indigo 0.15، radius 14px | کارت آمار؛ hover: حاشیه 0.4، translateY(-2px) |
| `.stat-card-icon.green/blue/purple/amber` (۲۱–۲۴) | کلاس CSS | پس‌زمینهٔ 0.12 و متن: `#22c55e` / `#3b82f6` / `#a78bfa` / `#f59e0b` | رنگ آیکون ۴ کارت |
| `.stat-card-badge.active` (۲۵–۲۶) | کلاس CSS | فونت 0.6875rem، pill سبز | برچسب «Ready» کارت اول |
| `.dash-grid` (۳۰) | کلاس CSS | grid `1fr 340px`، `fU ... .3s` | چیدمان دوستونهٔ بدنه |
| `.dash-section` (۳۱) | کلاس CSS | همان کارت شیشه‌ای | کارت بخش (سایت‌ها، اکشن‌ها، فعالیت) |
| `.dash-empty .btn-sm` (۴۱–۴۲) | کلاس CSS | pill brand-500؛ hover brand-700 | دکمهٔ «Start Chat» حالت خالی |
| `.dash-action` (۴۵–۴۶) | کلاس CSS | ردیف لینک با hover translateX(4px) | آیتم‌های Quick Actions |
| `.dash-action-icon.indigo/green/blue/amber` (۴۹–۵۲) | کلاس CSS | `#818cf8`/`#22c55e`/`#3b82f6`/`#f59e0b` روی پس‌زمینهٔ 0.12 | آیکون ۴ اکشن |
| `.activity-dot.green/blue` (۶۲–۶۳) | کلاس CSS | دایرهٔ ۸px: `#22c55e` / `#3b82f6` | نقطهٔ رنگی آیتم فعالیت |
| `@media (max-width:900px)` (۶۸) | media query | `.dash-grid` تک‌ستونه؛ `.dash-stats` دوستونه | ریسپانسیو تبلت |
| `@media (max-width:480px)` (۶۹) | media query | `.dash` padding 1rem؛ `.dash-stats` `1fr 1fr` | ریسپانسیو موبایل |
| رشتهٔ مقصد `/admin/chat` (۷۸، ۱۲۹، ۱۳۸) | رشتهٔ ثابت در href | hardcode | مقصد «New Chat»/«Start Chat»/«Open Chat» |
| رشتهٔ مقصد `/admin/settings` (۱۳۹) | رشتهٔ ثابت | hardcode | مقصد «Settings» |
| رشتهٔ مقصد `/admin/settings/api` (۱۴۰) | رشتهٔ ثابت | hardcode | مقصد «API Config» |
| رشتهٔ مقصد/اکشن `/logout` (۱۴۱) | رشتهٔ ثابت | hardcode | اکشن فرم خروج |

## ۵) کلاس‌ها و توابع

فایل قالب است — کلاس/تابع پایتونی ندارد. تابش JS هم ندارد؛ تنها اسکریپت‌نویسی، دو هندلر inline در خط ۱۱۳ است:

| نام | محل | امضا/شکل | منطق | عوارض |
|---|---|---|---|---|
| هندلر `onmouseover` | خط ۱۳ | `onmouseover="this.style.borderColor='var(--primary)'"` | با ورود اشاره‌گر، رنگ حاشیهٔ کارت سایت را به `--primary` می‌برد | بدون ذخیرهٔ مقدار قبلی؛ فقط معنادار است چون `onmouseout` آن را برمی‌گرداند |
| هندلر `onmouseout` | خط ۱۳ | `onmouseout="this.style.borderColor='var(--border)'"` | بازگرداندن حاشیه به `--border` | همان ردیف؛ معادل CSS-محور `.dash-action:hover` ولی به‌صورت JS inline |

**فهرست کامل عناصر تعاملی (به‌جای توابع):**

| عنصر | خط | رفتار |
|---|---|---|
| `<a href="/admin/chat" class="btn">` | ۷۸–۸۱ | رفتن به چت ادمین (بدون JS) |
| `<a ... target="_blank" rel="noopener">` | ۱۱۳ | بازکردن `{{ output_url }}preview/{{ site.file }}` در تب جدید |
| `<a href="/admin/chat" class="btn-sm">` | ۱۲۹ | «Start Chat» حالت خالی |
| `<a href="/admin/chat" class="dash-action">` | ۱۳۸ | «Open Chat» |
| `<a href="/admin/settings" class="dash-action">` | ۱۳۹ | «Settings» |
| `<a href="/admin/settings/api" class="dash-action">` | ۱۴۰ | «API Config» |
| `<form action="/logout" method="post">` + `<button type="submit" style="all:unset;...">` | ۱۴۱–۱۴۴ | خروج؛ فیلد مخفی CSRF در ۱۴۲؛ دکمه با `all:unset` به شکل ردیف dash-action درمی‌آید |

**fetch / addEventListener / url_for:** هیچ‌کدام در این فایل وجود ندارد — صفر `url_for`، صفر `fetch`، صفر `EventSource`، صفر `addEventListener` (fetch-wrapper و متادیتای CSRF از `base.html` به ارث می‌رسد).

## ۶) پوشش ترتیبی فایل

| خطوط | چه چیزی هست | چرا لازم است |
|---|---|---|
| ۱ | `{% extends "base.html" %}` | اتصال به اسکلت مشترک (فونت، CSRF meta، ناوبری) |
| ۲ | `{% block title %}Dashboard — LAZARUS{% endblock %}` | عنوان تب مرورگر؛ تنها رشتهٔ UI با نویسهٔ em-dash |
| ۳ | خط خالی | — |
| ۴ | `{% block content %}` | آغاز بدنهٔ اختصاصی صفحه |
| ۵–۷۰ | `<style>` داخلی: ۶ `.dash*`، ۹ `.stat-card*`، ۴ `.dash-section*`، ۵ `.dash-empty*`، ۵ `.dash-action*`، ۷ `.activity*`، `@keyframes fU`، دو media query | استایل کامل داشبورد بدون فایل CSS خارجی؛ انیمیشن ورود پلکانی و ریسپانسیو ۹۰۰/۴۸۰px |
| ۷۲–۷۳ | `<div class="dash">` و `<div class="dash-welcome">` | بازکردن کانتینر و نوار خوش‌آمد |
| ۷۵ | `<h1>Welcome back, {{ session.get('user', 'Admin') }}</h1>` | نام کاربر از session با fallback `'Admin'` (اولین `{{ }}` فایل) |
| ۷۶ | `<p>Manage your AI-powered websites from one place.</p>` | زیرنویس خوش‌آمد (رشتهٔ مهم UI) |
| ۷۸–۸۱ | لینک `btn` به `/admin/chat` با SVG حباب گفتگو | CTA «New Chat» |
| ۸۲–۸۴ | بستن welcome؛ بازکردن `.dash-stats` | — |
| ۸۵–۸۹ | کارت ۱: آیکون سبک check، badge «Ready»، مقدار «Online»، برچسب «Server Status» | وضعیت ثابت سرور ادمین (hardcode، نه پایش واقعی) |
| ۹۰–۹۴ | کارت ۲: مقدار `{{ sites\|length }}`، برچسب «Sites Built» | تنها آمار واقعی صفحه؛ فیلتر Jinja `length` |
| ۹۵–۹۹ | کارت ۳: مقدار «AI»، برچسب «Engine» | نشانگر ثابت موتور |
| ۱۰۰–۱۰۴ | کارت ۴: مقدار `v{{ version }}`، برچسب «Version» | نسخهٔ بسته از context processor |
| ۱۰۵–۱۰۷ | بستن stats؛ بازکردن `.dash-grid` | — |
| ۱۰۸–۱۰۹ | بازکردن `.dash-section` با هدر «My Sites» و badge `{{ sites\|length }} total` | عنوان ستون فهرست سایت‌ها |
| ۱۱۰ | `{% if sites %}` | انشعاب فهرست/حالت خالی |
| ۱۱۱ | `{% for site in sites %}` | حلقه روی dictهای خروجی `_list_output_sites` |
| ۱۱۲ | `{% if output_url %}` | لینک‌دار فقط وقتی سرور خروجی بالا است |
| ۱۱۳ | `<a href="{{ output_url }}preview/{{ site.file }}" target="_blank" rel="noopener" ... onmouseover/onmouseout>` | لینک پیش‌نمایش به origin خروجی + دو هندلر hover inline |
| ۱۱۴–۱۱۶ | `{% else %}` + `<div ... title="The output server is not running">` + `{% endif %}` | حالت بدون origin: کارت بی‌لینک با tooltip توضیح (رشتهٔ مهم UI) |
| ۱۱۷–۱۱۹ | آیکون کرهٔ زمین در مربع ۳۶px | نماد هر سایت |
| ۱۲۰ | `{{ site.name }}` و `{{ site.size }} bytes` | نام فایل (بدون پسوند، `f.stem`) و اندازهٔ بایت |
| ۱۲۱ | SVG فلش راست | نشانهٔ قابل کلیک بودن |
| ۱۲۲ | `{% if output_url %}</a>{% else %}</div>{% endif %}` | بستن همان نوع تگی که در ۱۱۳ باز شد |
| ۱۲۳–۱۲۴ | `{% endfor %}` و `{% else %}` | پایان حلقه؛ ورود به حالت خالی |
| ۱۲۵–۱۳۰ | `.dash-empty`: آیکون، «No sites yet»، «Describe your website in chat and AI will build it.»، لینک «Start Chat» به `/admin/chat` | راهنمای کاربر تازه‌کار (سه رشتهٔ مهم UI) |
| ۱۳۱–۱۳۳ | `{% endif %}`؛ بستن بخش؛ `</div>` ستون راست | — |
| ۱۳۴–۱۳۷ | ستون راست: بازکردن `.dash-section` «Quick Actions» و `.dash-actions` | — |
| ۱۳۸–۱۴۰ | سه لینک dash-action: «Open Chat»/«Build sites with AI»، «Settings»/«Account & preferences»، «API Config»/«Set up your AI provider» | میان‌برهای اصلی (رشته‌های مهم UI) |
| ۱۴۱–۱۴۴ | فرم `POST /logout` با `{{ csrf_token }}` مخفی و دکمهٔ «Sign Out»/«Exit your session» | تنها اکشن تغییردهندهٔ حالت صفحه؛ قرارداد POST+CSRF (T5.2) |
| ۱۴۵–۱۴۶ | بستن `.dash-actions` و `.dash-section` | — |
| ۱۴۷–۱۴۸ | بازکردن بخش «Recent Activity» | — |
| ۱۴۹–۱۵۲ | کامنت HTML: توضیح اینکه فهرست قدیمی «Server started»/«logged in» ادعای دروغ در هر رفرش بود | سند طراحی: فقط واقعیتِ زمان رندر نمایش داده شود |
| ۱۵۳–۱۵۴ | آیتم ۱: نقطهٔ سبز + «Server **running**» + زمان «live» | تنها فعالیت واقعاً قابل ادعا |
| ۱۵۵ | آیتم ۲: «Signed in as **{{ session.get('user', 'Admin') }}**» | هویت جاری session |
| ۱۵۶ | آیتم ۳: نقطهٔ بنفش inline `#a78bfa` + «Lazarus **v{{ version }}** ready» | نسخهٔ آماده |
| ۱۵۷–۱۶۱ | بستن‌های تودرتو: `.dash-activity`، بخش فعالیت، ستون راست، `.dash-grid`، `.dash` | — |
| ۱۶۲ | `{% endblock %}` | پایان بلاک content |

## ۷) بازبینی سخت‌گیرانه

1. **خط ۸۱۴ (`app.py`) / متغیر مردهٔ `config`:** روت `admin()` در `app.py:813-814` مقدار `config=cfg().public_data()` را پاس می‌دهد ولی هیچ `{{ config... }}` در این قالب نیست — بار اضافی و بالقوه گمراه‌کننده در context (اگر روزی `public_data` چیزی حساس‌تر بگیرد، این مسیر ناخواسته آن را به HTML می‌رساند).
2. **خط ۱۱۳ — نبود `url_for` و نبود کدگذاری URL:** همهٔ مقصدها hardcode اند (`/admin/chat` ×۳، `/admin/settings`، `/admin/settings/api`، `/logout`)؛ تغییر نام روتهای `app.py:816/822/828/795` این صفحه را بی‌صدا می‌شکند. ضمناً `{{ site.file }}` فقط HTML-escape می‌شود نه URL-encode؛ نام فایل تولیدی با `#`، `?` یا فاصله لینک را خراب می‌کند (`_list_output_sites` در `app.py:718-721` هر `*.html` را می‌پذیرد). قرار «OUTPUT_URL با اسلش پایانی» هم فقط قرارداد `__main__` است و قالب بدون بررسی `{{ output_url }}preview/...` را می‌چسباند.
3. **خط ۱۴۳ — `style="all:unset"`:** حذف کامل استایل پیش‌فرض دکمه، outline فوکوس را هم می‌برد → ریسک دسترس‌پذیری کیبورد در تنها اکشن تغییردهندهٔ حالت.
4. **خطوط ۸۶–۸۸ و ۹۶–۹۸ — آمارهای نمایشی:** «Online / Server Status» و «AI / Engine» ثابت‌اند و هیچ health-check پشتشان نیست؛ فقط «Sites Built» واقعی است. گمراه‌کننده نیست (کامنت ۱۴۹–۱۵۲ فلسفه را اعلام می‌کند) اما کارت اول ادعای وضعیت زنده می‌نماید.
5. **خطوط ۷۵ و ۱۵۵ — fallback `'Admin'`:** اگر `session['user']` غایب باشد، نام «Admin» نمایش داده می‌شود؛ با گیتِ `require_login` در `app.py:811` عملاً رخ نمی‌دهد ولی fallback بهتر «unknown» بود.
6. **خط ۱۱۳ — دوگانهٔ سبک hover:** hover کارت سایت با هندلر inline JS پیاده شده در حالی که `.dash-action:hover` (خط ۴۶) CSS است؛ ناسازگاری الگو، نه باگ.
7. **دسترس‌پذیری:** لینک‌های dash-action فقط متن دارند (بدون aria-label اضافی لازم)، ولی کارت‌های آمار به‌عنوان heading ندارند؛ `target="_blank"` با `rel="noopener"` بسته شده (۱۱۳) — درست.
8. **رشته‌های فارسی UI:** در این فایل هیچ رشتهٔ فارسی وجود ندارد؛ تمام برچسب‌ها انگلیسی‌اند («Dashboard — LAZARUS»، «No sites yet»، …). تنها فارسی‌های مرتبط، پیام‌های `login.html` در `app.py:784/792` هستند که به این قالب نمی‌رسند.
9. **کد مرده / TODO:** یافت نشد — هیچ کامنت TODO/FIXME، هیچ بلاک Jinja بدون باز/بستن جفت، و هیچ کلاس CSS تعریف‌شده‌ای که مصرف نشده باشد (بررسی خط‌به‌خط ۵–۷۰ در برابر ۷۲–۱۶۱).

## ۸) اتصال‌ها

**چه کسی این فایل را مصرف می‌کند (Grep در src/ و tests/):**
- `src/lazarus/web/app.py:813` — تنها نقطهٔ رندر: `render_template("admin.html", sites=..., config=...)` در روتهٔ `GET /admin`.
- `project-map/src/lazarus/web/app.py.md:43,270,409` — فقط مستندات (ارجاع به همین رندر).
- `lazarus-deep-analysis.md:269` — فهرست قالب‌ها (مستند).
- `tests/test_web.py` — قراردادهای این صفحه را می‌بندد: `:105-122` `test_admin_view_link_actually_resolves` (لینک `output_url + preview/ + file` باید واقعاً resolve شود؛ رگرسیون `:99` از دوران لینک به `/preview/...` بدون روته)، `:174-179` `test_admin_pages_require_login` (`/admin` در فهرست صفحات محافظت‌شده)، `:234-240` `test_admin_page_leaks_no_secrets`، `:371` حضور `v{__version__}` در `/admin`، `:411` `test_admin_activity_says_only_what_is_known` (ادعاهای بخش Recent Activity فقط واقعیت‌های زمان رندر)، `:195-217` رفتار ورود/خروج و رد گ_logout با GET، `:124-130` عدم سروِ فایل تولیدشده از origin ادمین.
- `tests/test_fast_mode_ui.py:282,297,423` — از `/admin/chat` استفاده می‌کنند (مقصدهای لینک‌های این صفحه، نه خود قالب).

**این فایل چه چیزهایی را مصرف می‌کند:**
- `base.html` (extends؛ خط ۱) — و از طریق آن `static/fonts/fonts.css`، متادیتای CSRF و fetch-wrapper.
- روتهای Flask: `/admin/chat` (app.py:816)، `/admin/settings` (app.py:822)، `/admin/settings/api` (app.py:828)، `/logout` (app.py:795) و origin خروجی برای `preview/<path>` (app.py:728-738).
- داده: `sites` از `_list_output_sites` (app.py:714-722) و `session`/`version`/`csrf_token`/`output_url` از context processorها (app.py:655-682).
