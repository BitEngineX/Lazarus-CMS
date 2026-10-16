# مستند کامل فایل `src/lazarus/web/templates/base.html`

> تولیدشده در بازبینی عمیق ۴-عاملی LAZARUS · commit 00c699e · tag v5.13.3 · 2026-10-16

## ۱) شناسنامه

| ویژگی | مقدار |
|---|---|
| مسیر نسبی | `src/lazarus/web/templates/base.html` |
| تعداد خطوط واقعی | ۲۲۷ (با `wc -l` راستی‌آزمایی شد) |
| نوع فایل | قالب پایهٔ Jinja2 (اسکلت کامل HTML؛ دو `<style>` بزرگ: خطوط ۱۱–۱۴۰ و دو `<script>` وانیلا: ۱۸۶–۲۲۴) |
| جایگاه در پکیج | `lazarus.web.templates` — قالب والد (layout)؛ ۷ قالب با `{% extends "base.html" %}` روی آن می‌نشینند: `index.html`، `user.html`، `error.html`، `settings.html`، `api_settings.html`، `admin.html`، `chat.html` (فقط `login.html` و `setup.html` مستقل‌اند و CSS/سکلت خودشان را کپی کرده‌اند) |
| نقش یک‌خطی | اسکلت مشترک همهٔ صفحات ادمین: تگ‌های head، متادیتای CSRF، فونت‌های self-hosted، پس‌زمینهٔ aurora/particle/grain، هدر و ناوبری، CSS پایه، wrapper سراسری `window.fetch` برای تزریق هدر CSRF و سه بلاک `title`/`content`/`scripts` |

## ۲) جایگاه در معماری

این فایل لایهٔ presentation مشترک کل «صفحهٔ مدیریت» است؛ هیچ روته‌ای مستقیماً آن را رندر نمی‌کند — فقط به‌عنوان والد extension عمل می‌کند و Jinja آن را در هر رندر فرزند بارگذاری می‌کند. مالکیت‌های اصلی آن: (۱) تزریق `{{ csrf_token }}` هم به `<meta name="csrf-token">` (خط ۶) و هم به فرم خروج (۱۷۱) که با `csrf_protect` در `app.py:571-592` جفت می‌شود؛ (۲) wrapper `window.fetch` (خطوط ۲۰۶–۲۲۳) که به هر fetch غیر GET/HEAD هدر `X-CSRF-Token` اضافه می‌کند — قراردادی که `app.py:560-561` (`CSRF_HEADER`) و تست `test_web.py:37-40` به آن وابسته‌اند؛ (۳) بارگذاری `static/fonts/fonts.css` (خط ۱۰) برای اجرای سیاست T5.8 «هیچ منبع ریموتی در این صفحه نباشد»؛ (۴) سیستم طراحی (متغیرهای `:root` خطوط ۱۲–۲۶، کامپوننت‌های پایه، هدر/ناوبری) که قالب‌های فرزند فقط روی آن می‌سازند. رندرکننده‌های غیرمستقیم آن همان روت‌های فرزندند: `/` (app.py:726)، `/admin` (813)، `/admin/chat` (820)، `/admin/settings` (826)، `/admin/settings/api` (832)، `/user` (1174) و هندلر خطای ۵۰۰ (708).

## ۳) وابستگی‌ها

فایل قالب است؛ import پایتونی ندارد. ارجاع‌های مفهومی:

| ارجاع | از کجا | دقیقاً برای چه |
|---|---|---|
| `{{ csrf_token }}` (خطوط ۶ و ۱۷۱) | context processor `inject_csrf` در `app.py:666-670` ← `_csrf_token` (app.py:564-569) | متای CSRF برای JS و فیلد مخفی فرم خروج |
| `request.path` (خطوط ۱۶۳–۱۶۶) | شیء سراسری Flask در context Jinja | ست‌کردن کلاس `active` روی لینک ناوبری جاری |
| `session.get('logged_in')` (خط ۱۶۹) | Flask session (ست در `app.py:788`) | نمایش/عدم‌نمایش دکمهٔ Sign out |
| `/static/fonts/fonts.css` (خط ۱۰) | `src/lazarus/web/static/fonts/` (فونت‌های self-hosted: Space Grotesk، Vazirmatn، JetBrains Mono) | اجرای T5.8؛ font-family در خطوط ۲۹، ۱۰۳، ۱۱۴ |
| روتهای هاردکد `/`، `/admin`، `/admin/chat`، `/admin/settings`، `/logout` (۱۶۳–۱۶۶، ۱۷۰) | `app.py:724/809/816/822/795` | ناوبری و خروج — بدون `url_for` |
| `csrf_protect` | `app.py:571-592` | مصرف‌کنندهٔ سمت سرورِ توکنی که این صفحه منتشر می‌کند (`CSRF_FIELD`="csrf_token"، `CSRF_HEADER`="X-CSRF-Token") |
| بلاک‌های `title`/`content`/`scripts` (۷، ۱۸۳، ۲۲۵) | ۷ قالب فرزند | جای‌گذاری عنوان، بدنه، و (در تئوری) اسکریپت‌های اضافه |

## ۴) ثابت‌ها و متغیرهای سطح ماژول

«سطح ماژول» اینجا = متغیرهای `:root`، ثابت‌های CSS و متغیرهای اسکریپت. جدول کامل:

| نام | نوع | مقدار/پیش‌فرض | نقش و اثر |
|---|---|---|---|
| `--bg` (۱۳) | CSS var | `#09090b` | پس‌زمینهٔ تیرهٔ body (خط ۳۰) |
| `--surface-2` (۱۴) | CSS var | `#1c1c21` | سطح کارت/فرم (۱۲۹ و فرزندان) |
| `--surface-3` (۱۵) | CSS var | `#27272a` | سطح سوم (badgeها) |
| `--border` / `--border-subtle` (۱۶–۱۷) | CSS var | `#27272a` / `#1e1e22` | حاشیهٔ استاندارد و هدر |
| `--text-main` / `--text-muted` / `--text-subtle` (۱۸–۲۰) | CSS var | `#fafafa` / `#a1a1aa` / `#52525b` | سه سطح متن |
| `--primary` (۲۱) | CSS var | `#818cf8` | رنگ برند ثانویه (لینک فعال، focus، h1) |
| `--danger` / `--success` (۲۲–۲۳) | CSS var | `#ef4444` / `#22c55e` | پیام خطا/موفق |
| `--brand-500` / `--brand-700` (۲۴–۲۵) | CSS var | `#6366f1` / `#4338ca` | گرادیان دکمه/لوگو |
| `* { margin:0; padding:0; box-sizing:border-box }` (۲۷) | reset CSS | — | نرمال‌سازی box model |
| `@keyframes blobMove1..4` (۴۴–۴۷) | keyframes | ۸s/۱۰s/۱۲s/۹s infinite | حرکت ۴ بلاب aurora |
| `@keyframes particleFloat` (۵۲) | keyframes | از 100vh تا -10vh | مسیر ذره‌ها |
| `@keyframes gridPulse` (۵۷) | keyframes | opacity 0.3↔0.8 در 4s | تنفس شبکه |
| `@keyframes headerSlide` (۶۷) | keyframes | از translateY(-100%) | ورود هدر |
| `@keyframes logoPulse` (۷۱) | keyframes | glow 3s infinite | نبض لوگو |
| `particlesEl` (۱۸۷) | `const` DOM | `#particles` | کانتینر تزریق ۵۰ ذره |
| `glow` (۱۹۸) | `const` DOM | `#cursorGlow` | هدف دنبال‌کردن ماوس |
| `meta` / `token` / `original` (۲۰۷–۲۱۰) | `const` داخل IIFE | متای CSRF، مقدار آن، `window.fetch` خام | زیرساخت wrapper |
| رشتهٔ ثابت `X-CSRF-Token` (۲۱۶–۲۱۷) | هدر | — | هم‌قرارداد با `CSRF_HEADER` در `app.py:561` |
| عدد ثابت `50` (۱۸۸) | عدد | ۵۰ ذره | چگالی پس‌زمینه |
| بازه‌های تصادفی (۱۹۱–۱۹۵) | اعداد | left 0–100%، duration 10–25s، delay 0–15s، size 1–4px، opacity 0.1–0.6 | تصادفی‌سازی ذره‌ها |

## ۵) کلاس‌ها و توابع

کلاس وجود ندارد؛ فایل دو بلاک `<script>` با ساختار زیر دارد:

| تابع/بلاک | امضا (خط) | ورودی | خروجی | منطق گام‌به‌گام | عوارض جانبی/IO |
|---|---|---|---|---|---|
| حلقهٔ particles | بلاک اسکریپت ۱ (۱۸۶–۲۰۰) | — | — | ۱) گرفتن `#particles` ۲) برای `i` از ۰ تا ۴۹: ساخت `div.particle`، ست تصادفی `left`، `animationDuration`، `animationDelay`، `width/height`، `opacity` ۳) append | ۵۰ گره DOM با انیمیشن infinite — هزینهٔ رندر دائمی |
| listener ماوس | `document.addEventListener('mousemove', cb)` (۱۹۹) | `cb(e)` با `e.clientX/clientY` | — | one-liner: `glow.style.left/top` را به مختصات ماوس می‌برد | تنها `addEventListener` فایل؛ بدون throttle/rAF — نوشتن استایل در هر رویداد |
| IIFE wrapper | `(function(){...})()` (۲۰۶–۲۲۳) | — | — | ۱) گرفتن `meta[name="csrf-token"]`؛ نبود → return ۲) `token=meta.content` ۳) `original=window.fetch` ۴) جایگزینی `window.fetch` با تابعی که: `opts=opts\|\|{}`، `method=(opts.method\|\|'GET').toUpperCase()`، برای هر متد غیر GET/HEAD هدرها را در `new Headers(opts.headers\|\|{})` می‌ریزد، اگر `X-CSRF-Token` نبود آن را با token ست می‌کند، و در پایان `original.call(this,url,opts)` | بازنویسی سراسری fetch؛ کامنت ۲۰۲–۲۰۵ فلسفه: درخواست تغییردهندهٔ state از این صفحه توکن دارد و درخواست بین‌سایتی ندارد؛ هیچ fetch مستقیمی در خود base نیست |

**هندلر inline HTML:** هیچ. **fetch مستقیم:** هیچ. **url_for:** هیچ. **EventSource/WebSocket:** هیچ.

**عناصر تعاملی HTML:** فرم `POST /logout` (۱۷۰–۱۷۶) با `{{ csrf_token }}` مخفی و دکمهٔ `btn-outline` «Sign out» — تنها فرم فایل.

## ۶) پوشش ترتیبی فایل

| خطوط | چه چیزی هست | چرا لازم است |
|---|---|---|
| ۱–۲ | `<!DOCTYPE html>` و `<html lang="en" dir="ltr">` | سند HTML5؛ زبان/جهت ثابت انگلیسی |
| ۳–۵ | `<head>`، `<meta charset="UTF-8">`، `<meta viewport>` | انکدینگ و ریسپانسیو |
| ۶ | `<meta name="csrf-token" content="{{ csrf_token }}">` | پل CSRF به JS — اولین `{{ }}` فایل |
| ۷ | `<title>{% block title %}Lazarus{% endblock %}</title>` | عنوان پیش‌فرض؛ فرزندان override می‌کنند |
| ۸–۹ | کامنت T5.8: «Self-hosted fonts … nothing on this page may load from a remote host» | سند سیاست منبع‌ها |
| ۱۰ | `<link rel="stylesheet" href="/static/fonts/fonts.css">` | تنها فایل CSS خارجیِ کل اپ ادمین |
| ۱۱–۲۶ | آغاز `<style>` و `:root` با ۱۳ متغیر | سیستم رنگ متمرکز |
| ۲۷–۳۵ | reset، body (فونت `'Space Grotesk','Vazirmatn',sans-serif`، پس‌زمینه، `overflow-x:hidden`)، html | پایهٔ تایپوگرافی و عدم اسکرول افقی |
| ۳۷–۴۷ | لایهٔ aurora: `.bg-canvas`، `.blob`، `.blob-1..4` (شعاع ۶۰۰/۵۰۰/۴۰۰/۳۰۰px، رنگ‌های indigo/violet/blue/pink با `mix-blend-mode:screen` و `blur(100px)`) و ۴ keyframes | پس‌زمینهٔ زندهٔ برند |
| ۴۹–۵۲ | `.particles`/`.particle` (نارنجی rgba(229,106,74,.5)) و `particleFloat` | لایهٔ ذرات (محتوا با JS تزریق می‌شود) |
| ۵۴–۵۷ | `.grid-lines` با `::before` دو linear-gradient 80px و `gridPulse` | بافت شبکه‌ای ۳٪ opacity |
| ۵۹–۶۰ | `.grain` با data-URI SVG feTurbulence | نویز فیلمی ۴٪ — بدون فایل خارجی |
| ۶۲–۶۳ | `.cursor-glow` (۳۰۰px، indigo 8٪، `translate(-50%,-50%)`) | هالهٔ دنبال‌کنندهٔ ماوس |
| ۶۵–۶۷ | `header` sticky (z-index 30، blur(20px) saturate(180%)، ارتفاع ۵۶px) و `headerSlide` | هدر چسبان شیشه‌ای |
| ۶۸–۸۱ | `.header-inner/-left/-logo/-brand`، `.header-nav a` (+`:hover`/`.active`)، `.btn-outline` | هویت و ناوبری |
| ۸۲–۹۳ | `@media (max-width:640px)`: مخفی‌کردن span دکمه‌ها، کوچک‌کردن nav، `.logo-wordmark` (تعریف‌نشده در این فایل — برای فرزندان)، کوچک‌سازی blobها (`transform: scale(0.5)`) | موبایل |
| ۹۵–۹۶ | `.main-content` (z-index 2، max-width 1280px) | لنگر محتوای همهٔ صفحات |
| ۹۸–۱۱۱ | استایل فرم‌ها: `input/select/textarea`، placeholder، focus (حلقهٔ indigo 0.15) | فرم‌های یکدست login/settings/api |
| ۱۱۲–۱۲۶ | `button/.btn` و واریانت‌های `.btn-blue`/`.btn-red`/`.btn-sm` | سیستم دکمه |
| ۱۲۷–۱۳۵ | کاربردی‌ها: `.error`/`.success`/`.card`/`.row`/`.text-center`/`.text-muted`/`.mt-1`/`.mb-1` | ابزارهای عمومی (بخش ۷: بیشترشان بی‌مصرف‌اند) |
| ۱۳۶–۱۳۹ | `h1` (رنگ primary)، `h2`، `h3`، `label` | تیترهای پایه |
| ۱۴۱–۱۴۲ | بستن `</style></head>` و بازکردن `<body>` | — |
| ۱۴۳–۱۴۸ | `.bg-canvas` با ۴ `.blob` | اجزای aurora |
| ۱۴۹–۱۵۲ | `#particles`، `.grid-lines`، `.grain`، `#cursorGlow` | چهار لایهٔ تزئینی ثابت |
| ۱۵۴–۱۶۱ | هدر: لوگوی SVG (همان path آیکون dash-empty در admin.html)، برند «LAZARUS» | هویت |
| ۱۶۲–۱۶۷ | ناوبری: ۴ لینک «Home» (`/`)، «Dashboard» (`/admin`)، «Chat» (`/admin/chat`)، «Settings» (`/admin/settings`) — هرکدام با `{% if request.path == '...' %}active{% endif %}` (Settings با شرط زیررشته‌ای `'/settings' in request.path` که `/admin/settings/api` را هم پوشش می‌دهد) | هایلایت صفحهٔ جاری — ۴ انشعاب Jinja |
| ۱۶۸–۱۷۸ | `.header-actions`: `{% if session.get('logged_in') %}` → فرم `POST /logout` با `{{ csrf_token }}` مخفی + دکمهٔ «Sign out» با آیکون ← `{% endif %}` | خروج فقط برای نشست لاگین‌شده |
| ۱۷۹–۱۸۱ | بستن header-inner/header | — |
| ۱۸۲–۱۸۴ | `.main-content` با `{% block content %}{% endblock %}` | نقطهٔ تزریق بدنهٔ همهٔ فرزندان |
| ۱۸۶–۱۹۷ | اسکریپت ۱: تزریق ۵۰ ذره با ابعاد/زمان‌بندی تصادفی | انیمیشن پس‌زمینه |
| ۱۹۸–۱۹۹ | گرفتن `#cursorGlow` و `addEventListener('mousemove', ...)` | دنبال‌کردن ماوس |
| ۲۰۱–۲۰۵ | آغاز اسکریپت ۲ + کامنت فلسفهٔ CSRF (توکن در session؛ بین‌سایتی توکن ندارد) | سند طراحی |
| ۲۰۶–۲۲۳ | IIFE wrapper `window.fetch` | تزریق `X-CSRF-Token` به همهٔ متدهای غیر GET/HEAD |
| ۲۲۴–۲۲۵ | بستن اسکریپت و `{% block scripts %}{% endblock %}` | نقطهٔ الحاق اختیاری اسکریپت فرزندان |
| ۲۲۶–۲۲۷ | `</body></html>` | پایان سند |

## ۷) بازبینی سخت‌گیرانه

1. **CSS مرده (خطوط ۱۲۲–۱۲۵، ۱۲۷–۱۳۱، ۱۳۲، ۱۳۴–۱۳۵):** Grep در کل `templates/` نشان می‌دهد هیچ قالبی از `.btn-blue`، `.btn-red`، `.error`، `.success`، `.card`، `.row`، `.text-center`، `.mt-1`، `.mb-1` استفاده نمی‌کند (login/setup خودشان `.error-msg` دارند؛ error.html فقط `.text-muted` را می‌گیرد). حدود ۱۰ قاعدهٔ مرده؛ فقط `.text-muted` و `.btn`/`.btn-sm` واقعاً مصرف می‌شوند.
2. **بلاک مردهٔ `{% block scripts %}` (خط ۲۲۵):** هیچ‌یک از ۷ فرزند آن را override نمی‌کند — تمام JS فرزندان داخل `content` است؛ نقطهٔ الحاق نام‌استفاده.
3. **خط ۸۸ — `.blob { transform: scale(0.5) }` بی‌اثر در موبایل:** هر چهار بلاب با `animation: blobMoveN infinite` حرکت می‌کنند و keyframeها در هر فریم `transform` را بازنویسی می‌کنند؛ پس scale ثابتِ media-query هرگز دیده نمی‌شود (فقط ابعاد کاهش‌یافتهٔ ۸۹–۹۲ اثر دارند). نتیجه: بلاب‌های هم‌مقیاس ولی کوچک‌شده‌نسبت به دسکتاپ نه — نیم‌تعریف.
4. **خط ۲۱۱–۲۲۱ — wrapper با ورودی Request-object می‌شکند:** اگر کسی `fetch(new Request(url,{method:'POST'}))` بزند، `opts` خالی است و `opts.method` تعریف‌نشده → 'GET' → هدر CSRF اضافه نمی‌شود → `csrf_protect` (app.py:589-591) با 400 رد می‌کند. در کد فعلی همهٔ fetchها شکل `(url, opts)` دارند (api_settings، chat، settings)؛ لبهٔ پنهان آینده.
5. **عدم پوشش PUT/PATCH/DELETE (خط ۲۱۴ در برابر app.py:573):** wrapper فقط GET/HEAD را رد می‌کند و سرور هم فقط POST را می‌گیرد؛ امروز روتهای غیر POST وجود ندارند، ولی اگر روتی PUT بگیرد هر دو لایه بی‌خبر از دیگری‌اند (wrapper هدر می‌فرستد، سرور چک نمی‌کند).
6. **خط ۱۹۹ — listener بدون throttle:** نوشتن `style.left/top` در هر رویداد mousemove (می‌تواند صدها بار در ثانیه) بدون `requestAnimationFrame`؛ چون المان `position:fixed` است layout دوباره نیست ولی paint/کامپوزیت مداوم دارد؛ الگوی بهتر: transform. هزینه در دستگاه ضعیف با ۵۰ ذرهٔ متحرک همزمان (۱۸۸) جمع می‌شود.
7. **خط ۲ — `lang="en"` ثابت:** کل اپ ادمین UI انگلیسی دارد ولی پیام‌های فارسی سرور (login: app.py:784/792؛ error.html: `message` فارسی از app.py:706-710) به همین اسکلتِ `lang="en" dir="ltr"` می‌آیند؛ screen-reader فارسی را با گویش انگلیسی می‌خواند. `user.html`/`chat.html` بخش‌های RTL داخلی خود را با `direction:rtl` حل می‌کنند (مثلاً chat.html:83).
8. **تکرار فرم خروج:** `base.html:170-176` و `admin.html:141-144` دو کپی مستقل از `POST /logout` + فیلد CSRF — تغییر قرارداد (مثلاً افزودن confirm) باید دو جا اعمال شود.
9. **ناوبری هاردکد (۱۶۳–۱۶۶):** بدون `url_for`؛ همان شکنندگی admin.html. ضمناً `Home` به `/` می‌رود که وقتی سایتی ساخته شده به‌جای لندینگ، سایت تولیدشده را سرو می‌کند (`app.py:1172-1174` در برابر رفتار `/` در 724-726) — برچسب «Home» برای هر دو معناست.
10. **ناسازگاری برند:** پیش‌فرض title «Lazarus» (۷) در برابر «LAZARUS» هدر (۱۶۰) و «X — LAZARUS» فرزندان.
11. **امنیت — نقاط قوت:** هیچ منبع ریموتی نیست (فقط `/static/fonts/fonts.css` و data-URI؛ T5.8 رعایت شده و `tests/test_fonts.py:25,31` آن را می‌بندد)؛ توکن CSRF هم در متا و هم فرم؛ wrapper با `new Headers` هدرهای تماس‌گیرنده را حفظ می‌کند و فقط اگر هدر غایب بود اضافه می‌کند (۲۱۶–۲۱۸) — override نمی‌شود.
12. **TODO/FIXME:** یافت نشد.

## ۸) اتصال‌ها

**چه کسی این فایل را مصرف می‌کند (Grep در src/ و tests/):**
- ۷ قالب فرزند با `{% extends "base.html" %}`: `index.html:1`، `user.html:1`، `error.html:1`، `settings.html:1`، `api_settings.html:1`، `admin.html:1`، `chat.html:1` (هر کدام فقط `title` و `content` را پر می‌کنند؛ هیچ‌کدام `scripts` را).
- رندر غیرمستقیم از `src/lazarus/web/app.py`: `render_template`ها در ۷۰۸ (error، 500)، ۷۲۶ (`/`)، ۷۸۲/۷۹۲/۷۹۳ (login — مستقل)، ۸۱۳ (admin)، ۸۲۰ (chat)، ۸۲۶ (settings)، ۸۳۲ (api_settings)، ۱۱۷۴ (user)، و setup در ۷۵۵–۷۶۹ (مستقل).
- `src/lazarus/web/app.py:557` — کامنت صریح: «the JS fetch wrapper in base.html adds it» — قرارداد `X-CSRF-Token` مستند در خود بک‌اند.
- `tests/test_web.py:37-40` — helper `_post_json` رفتار wrapper را تقلید می‌کند (هدر X-CSRF-Token به هر درخواست تغییردهنده)؛ `tests/test_web_security.py:53` — هدر جعلی باید 400 بخورد؛ `tests/test_web.py:191` و `:183-185` — گیت ۴۰۱/۴۰۰ روتهای JSON.
- `tests/test_fonts.py:24-31,41-44` — حضور لینک `/static/fonts/fonts.css` در صفحهٔ رندرشده و سرو‌شدن آن؛ `tests/test_fonts.py` گیت حجم فونت‌ها.
- `project-map/src/lazarus/web/app.py.md` و `project-map/src/lazarus/web/static/fonts/*` — ارجاع مستندات (غیرکد).

**این فایل چه چیزهایی را مصرف می‌کند:**
- `static/fonts/fonts.css` (خط ۱۰) ← فونت‌های woff2/ttf محلی.
- متغیرهای context: `csrf_token` (app.py:666-670)؛ اشیای Flask: `request.path`، `session`.
- روتهای Flask: `/`، `/admin`، `/admin/chat`، `/admin/settings`، `/logout` (POST با CSRF — app.py:795-805).
- DOM API: `getElementById`، `createElement`، `addEventListener('mousemove')`، `Headers`، بازنویسی `window.fetch`.
