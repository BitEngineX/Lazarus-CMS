# مستند کامل فایل `src/lazarus/web/templates/settings.html`

> تولیدشده در بازبینی عمیق ۴-عاملی LAZARUS · commit 00c699e · tag v5.13.3 · 2026-10-16

## ۱) شناسنامه

| ویژگی | مقدار |
|---|---|
| مسیر | `src/lazarus/web/templates/settings.html` |
| تعداد خطوط واقعی | ۱۷۴ (wc -l راستی‌آزمایی شد) |
| حجم | ۱۰۲۲۴ بایت |
| نوع فایل | قالب Jinja2 فرزند base.html (CSS/JS درون‌خطی در بلاک content) |
| جایگاه در پکیج | لایهٔ وب (`src/lazarus/web/templates/`)؛ صفحهٔ تنظیمات حساب پنل ادمین |
| نقش یک‌خطی | چهار کارت مدیریت: تغییر پسورد، تغییر یوزرنیم، شمارنده‌های مصرف AI (Usage) و انتخاب عمق ساخت (Build Depth) — همه با fetch به APIهای JSON |

## ۲) جایگاه در معماری

این قالب فقط توسط روتهٔ `GET /admin/settings` رندر می‌شود (app.py:822-826) با context یکتا `config=cfg().public_data()` — نسخهٔ بدون-رازِ پیکربندی (config.py:256-273 که `password_hash`/`secret_key`/کلیدهای API را حذف می‌کند). تنها مصرف مستند `{{ }}` در این فایل، عبارت شرطی `selected` روی `config.build_depth` در خطوط ۱۱۸-۱۱۹ است؛ باقی تعامل، چهار فراخوانی fetch است: `GET /api/stats` (app.py:1151-1157 ← `lib.stats_snapshot()` با کلیدهای `calls/retries/failures` از lib.py:194)، `POST /api/save-password` (app.py:1026-1038)، `POST /api/save-username` (app.py:1040-1054) و `POST /api/save-depth` (app.py:1136-1149). توکن CSRF این POSTها را wrapper سراسری `window.fetch` در base.html (خطوط ۲۰۶-۲۲۳) با هدر `X-CSRF-Token` تأمین می‌کند — هم‌راستا با کامنت app.py:556-557 — چون خود اسکریپت این فایل هدر CSRF ست نمی‌کند. کامنت خطوط ۱۲۸-۱۲۹ قرارداد امنیتی صفحه را ثبت کرده: پیام‌های سرور (`d.error`) فقط با `textContent` رندر می‌شوند، هرگز `innerHTML`. صفحه در پایپ‌لاین محصول نقطهٔ «حساب‌داری اپراتور» است: اعتبار ورود را عوض می‌کند و عمق ساخت بعدی (standard/quick) را روی `config.data["build_depth"]` می‌نویسد که quickbuild/toolchain آن را می‌خوانند.

## ۳) وابستگی‌ها

فایل غیر-py؛ ارجاع‌های مفهومی:

| وابسته | از کجا | دقیقاً برای چه |
|---|---|---|
| `base.html` | `{% extends %}` خط ۱ | اسکلت، fetch-wrapper CSRF (خطوط ۲۰۶-۲۲۳ آن)، فونت‌ها (`/static/fonts/fonts.css`)، CSS variables (`--text-muted`، `--surface-2`، `--border`، `--text-main`، `--text-subtle`، `--primary`، `--brand-500`، `--brand-700`، `--success`، `--danger`) |
| `config` (فقط `config.build_depth`) | روتهٔ رندرکننده (app.py:826 ← `public_data()` config.py:256-273) | عبارات Jinja خطوط ۱۱۸-۱۱۹ برای pre-select گزینهٔ ذخیره‌شده |
| `GET /api/stats` | app.py:1151-1157 ← `lib.stats_snapshot()` (lib.py:250-253، دیکشنری STATS در lib.py:194) | پرکردن `#stat_calls/#stat_retries/#stat_failures` |
| `POST /api/save-password` | app.py:1026-1038 | بدنهٔ `{old_password,new_password}`؛ خطاهای فارسی سرور: «پسورد فعلی اشتباه است» (1033)، «پسورد حداقل ۸ کاراکتر» (1036) |
| `POST /api/save-username` | app.py:1040-1054 | بدنهٔ `{password,new_username}`؛ خطاها: «پسورد اشتباه است» (1047)، «یوزرنیم حداقل ۲ کاراکتر» (1050)؛ در موفقیت `session["user"]` هم عوض می‌شود (1053) |
| `POST /api/save-depth` | app.py:1136-1149 | بدنهٔ `{depth:"standard"\|"quick"}`؛ مقدار نامعتبر ← «عمق ساخت نامعتبر است» (1146) |
| `csrf_protect` | app.py:571-592 | گیت قبل-از-روت برای هر ۳ POST؛ توکن از سشن که base.html-wrapper به هدر می‌برد |
| `'Space Grotesk'`/`'JetBrains Mono'` | fonts.css (خطوط ۲۲ و ۴۳ این فایل) | فونت inputها و اعداد آمار |

## ۴) ثابت‌ها و متغیرهای سطح ماژول

| نام | نوع | مقدار/پیش‌فرض | نقش و اثر |
|---|---|---|---|
| `@keyframes fU` (خط ۸) | CSS | `translateY(16px)+opacity:0 → 0/1` | انیمیشن ورود header و کارت‌ها |
| selectorهای کارت | CSS | `.settings`(max-width:800px)، `.settings-header`، `.settings-card` (شیشه‌ای: `rgba(30,30,40,0.6)` + blur 12px + قاب نیلی ۱۵٪)، `.form-group/.form-label/.form-input`، `.btn/.btn-primary/.btn-secondary`، `.status-msg(.success/.error)`، `.settings-link`، `.stat-box/.stat-num/.stat-label` | سیستم بصری صفحه؛ `.settings-card:nth-child(2/3/4)` تأخیرهای ۰.۲/۰.۳/۰.۴ ثانیه می‌دهند |
| `setStatus(el,text,kind)` | function (خط ۱۳۰) | — | سازندهٔ باکس وضعیت با textContent |
| `loadStats` | function (خط ۱۳۷) | — | پرکردن سه شمارنده |
| `saveDepth` | function (خط ۱۴۶) | — | POST عمق ساخت |
| `changePassword` | function (خط ۱۵۴) | — | POST تغییر پسورد |
| `changeUsername` | function (خط ۱۶۴) | — | POST تغییر یوزرنیم |
| IDهای DOM | attr | `old_pass`, `new_pass`, `new_pass2`, `pass_status`, `user_pass`, `new_user`, `user_status`, `stat_calls`, `stat_retries`, `stat_failures`, `depth_select`, `depth_status` | ۱۲ شناسه که JS مستقیم به آن‌ها می‌رسد |

## ۵) کلاس‌ها و توابع

### `setStatus(el, text, kind)` — خط ۱۳۰

- **ورودی:** `el` (ظرف وضعیت DOM)، `text` (رشته؛ ممکن است `d.error` سرور باشد)، `kind` (`'success'`/`'error'`/undefined→`''`).
- **خروجی/raises:** هیچ؛ **عوارض:** جایگزینی کامل فرزندان `el`.
- **منطق:** `el.textContent=''` (پاک‌سازی) → ساخت `div.status-msg` با کلاس `'status-msg '+(kind||'')` → `msg.textContent=text` → append. قرارداد XSS: هیچ مسیری به innerHTML نمی‌رود (کامنت ۱۲۸-۱۲۹).
- **نکتهٔ bidi:** پیام‌های فارسی سرور در این باکس بدون `dir="rtl"` رندر می‌شوند (۷-۵).

### `loadStats()` — خط ۱۳۷ (فراخوانی خط ۱۴۵)

- **ورودی/خروجی:** هیچ؛ **IO:** `fetch('/api/stats')` (GET، بدون CSRF لازم).
- **منطق:** `r.json()` → helper درونی `set(id,v)` که `textContent` عنصر را به `v||0` می‌گذارد (اگر عنصر بود) → سه ست: `stat_calls←d.calls`، `stat_retries←d.retries`، `stat_failures←d.failures`؛ `.catch(()=>{})` — **شکست شبکه بی‌صدا است** و «–» اولیه باقی می‌ماند (انتخاب طراحی؛ شمارنده‌ها تزئینی‌اند).

### `saveDepth()` — خط ۱۴۶ (via `onclick` خط ۱۲۱)

- **ورودی:** مقدار `#depth_select` (`standard`/`quick`)؛ **IO:** `POST /api/save-depth` با JSON `{depth}` (هدر CSRF را wrapper base.html اضافه می‌کند).
- **منطق:** پاسخ `d.ok` → `setStatus(st,'Build depth saved: '+(depth==='quick'?'Quick':'Standard'),'success')`؛ در غیر این صورت `(d.error||'Error')` با `error`؛ `.catch` → `'Error saving'` با `error`. مسیر خطا کامل است (برخلاف دو تابع بعدی).

### `changePassword()` — خط ۱۵۴ (via `onclick` خط ۷۳)

- **ورودی:** `old_pass/new_pass/new_pass2`؛ **خروجی:** وضعیت در `#pass_status`؛ **IO:** `POST /api/save-password` با `{old_password:o,new_password:n}`.
- **منطق گام‌به‌گام:** ۱) `n!==n2` → خطای کلاینتی «Passwords do not match» و return (۱۵۷)؛ ۲) `n.length<8` → «Password must be at least 8 characters» و return (۱۵۸)؛ ۳) fetch؛ پاسخ ok → «Password updated» + خالی‌کردن هر سه input (۱۶۱)؛ غیر-ok → `(d.error||'Error')` یعنی همان پیام‌های فارسی سرور (۱۶۰).
- **raises:** **`.catch()` ندارد** — قطع شبکه/۵۰۰ یعنی unhandled rejection و هیچ بازخوردی به کاربر (۷-۱).

### `changeUsername()` — خط ۱۶۴ (via `onclick` خط ۹۱)

- **ورودی:** `user_pass/new_user`؛ **خروجی:** وضعیت در `#user_status`؛ **IO:** `POST /api/save-username` با `{password:p,new_username:u}`.
- **منطق:** `u.length<2` → «Username must be at least 2 characters» و return (۱۶۷)؛ fetch؛ ok → «Username updated» + خالی‌کردن `#new_user` (۱۷۰)؛ غیر-ok → `(d.error||'Error')`.
- **raises:** مثل بالا **بدون `.catch()`** (۷-۱). توجه: اعتبارسنجی کلاینت فقط طول است؛ تطابق نهایی با سرور (۱۶۷ در برابر ۱۰۵۰) تکرار شده — هم‌خوان.
- **addListener/EventSource:** هیچ؛ سه اتصال رویدادِ صفحه همگی attributeهای inline `onclick` (خطوط ۷۳، ۹۱، ۱۲۱) + `loadStats()` خودفراخوان.

## ۶) پوشش ترتیبی فایل

| خطوط | چه چیزی هست | چرا لازم است |
|---|---|---|
| ۱-۲ | extends base + title «Settings — LAZARUS» | وراثت پوستهٔ پنل |
| ۴-۸ | آغاز content، `.settings`، `.settings-header`، `@keyframes fU` | ظرف ۸۰۰px وسط‌چین + ورود fadeUp هدر |
| ۹-۱۰ | تایپوگرافی h1/p هدر | «Settings» / «Manage your account and preferences.» |
| ۱۲-۱۸ | `.settings-card` + nth-child delays + hover + h3/svg | کارت شیشه‌ای با انیمیشن پله‌ای؛ **nth-child(4) کارت سوم را هدف می‌گیرد و کارت چهارم بی‌تأخیر می‌ماند** (۷-۴) |
| ۲۰-۲۴ | `.form-group/.form-label/.form-input` + focus | فرم عمودی؛ لیبل uppercase ۰.۷۵rem؛ focus ring آبی |
| ۲۶-۳۰ | `.btn/.btn-primary/.btn-secondary` | دکمه‌ها؛ **`.btn-secondary` در مارک‌آپ مصرف نمی‌شود** (۷-۳) |
| ۳۲-۳۴ | `.status-msg(.success/.error)` | باکس‌های نتیجهٔ سبز/قرمز |
| ۳۶-۴۰ | `.settings-link` + hover + svg | **CSS کاملاً مرده — هیچ عنصر settings-link در صفحه نیست** (۷-۳) |
| ۴۲-۴۴ | `.stat-box/.stat-num/.stat-label` | جعبه‌های آمار؛ عدد با JetBrains Mono و رنگ primary |
| ۴۶ | `@media(max-width:640px)` | padding یک‌باره در موبایل |
| ۴۹-۵۳ | ظرف `.settings` + هدر | تیتر صفحه |
| ۵۵-۷۵ | کارت «Change Password» | قفل SVG (۵۸)؛ سه input پسورد (`old_pass` خط ۶۳، `new_pass` خط ۶۷ با `minlength="8"`، `new_pass2` خط ۷۱)؛ دکمهٔ `onclick="changePassword()"` (۷۳)؛ `#pass_status` (۷۴) |
| ۷۷-۹۳ | کارت «Change Username» | کاربر SVG (۸۰)؛ `user_pass` (۸۵)، `new_user` (۸۹)؛ دکمهٔ `onclick="changeUsername()"` (۹۱)؛ `#user_status` (۹۲) |
| ۹۵-۱۰۷ | کارت «Usage» | نمودار SVG (۹۸)؛ سه stat-box: «API calls»/«Retries»/«Failures» با مقدار اولیهٔ «–» (۱۰۲-۱۰۴)؛ hint «Counters since Lazarus started.» (۱۰۶) |
| ۱۰۹-۱۲۴ | کارت «Build Depth» | لایه‌ها SVG (۱۱۲)؛ select دوگزینه‌ای: standard («Standard — full site with React frontend & admin») و quick («Quick (~5 min) — backend-only API, no npm») — **دو عبارت Jinja خطوط ۱۱۸-۱۱۹** `'selected' if config and config.build_depth == … else ''`؛ دکمهٔ `saveDepth()` (۱۲۱)؛ `#depth_status` (۱۲۲) |
| ۱۲۷-۱۲۹ | آغاز script + کامنت XSS | قرارداد «textContent، هرگز innerHTML» |
| ۱۳۰-۱۳۶ | `setStatus` | سازندهٔ پیام وضعیت (به بخش ۵) |
| ۱۳۷-۱۴۵ | `loadStats` + فراخوانی | سه شمارنده از `/api/stats` |
| ۱۴۶-۱۵۳ | `saveDepth` | POST عمق با catch کامل |
| ۱۵۴-۱۶۳ | `changePassword` | اعتبارسنجی دوقلویی + POST + خالی‌کردن فیلدها |
| ۱۶۴-۱۷۲ | `changeUsername` | اعتبارسنجی طول + POST + خالی‌کردن فیلد |
| ۱۷۳-۱۷۴ | `</script>` + `{% endblock %}` | پایان بلاک content |

## ۷) بازبینی سخت‌گیرانه

1. **خطوط ۱۵۹ و ۱۶۸ — fetch بدون `.catch()` در changePassword/changeUsername:** برخلاف `saveDepth` (۱۵۲) و `loadStats` (۱۴۳)، شکست شبکه/پاسخ غیر-JSON اینجا unhandled rejection است؛ کاربر هیچ بازخوردی نمی‌گیرد و فیلدها سر جای خود می‌مانند. الگوی درست همان خط ۱۵۲ بود.
2. **خطوط ۱۱۸-۱۱۹ — پیش‌فرض «standard» فقط از ترتیب DOM استنباط می‌شود، نه از بک‌اند:** مقدار واقعی `build_depth` در data از لحظهٔ ساخت کانفیگ وجود دارد و پیش‌فرضش «quick» است (config.py:99؛ بازنویسی با `/api/save-depth` در app.py:1147)، پس حالت عادی درست pre-select می‌شود؛ اما اگر کلید از data حذف/خراب شده باشد، هر دو مقایسه False می‌شوند و select بدون `selected` روی گزینهٔ اول DOM (standard) می‌افتد — یعنی UI بی‌سروصدا مقداری متفاوت با واقعیت بک‌اند نشان می‌دهد؛ هم‌ترازی UI/state بدون گیت است.
3. **خطوط ۲۹-۳۰ و ۳۶-۴۰ — کد مردهٔ CSS:** `.btn-secondary` و تمام بلوک `.settings-link` (۴ قاعده) هیچ عنصر متناظری در مارک‌آپ ندارند — باقی‌ماندهٔ نسخه‌ای که لینک‌های ناوبری در همین صفحه بود.
4. **خطوط ۱۳-۱۵ — انتخابگر nth-child ناسازگار با DOM فعلی:** `.settings-card:nth-child(2/3/4)` فرزندان ۲ تا ۴ ظرف `.settings` را هدف می‌گیرند؛ چون `.settings-header` فرزند ۱ و کارت‌ها فرزندان ۲-۵ هستند، کارت چهارم (Build Depth) هرگز تأخیر نمی‌گیرد و بلافاصله با شروع صفحه ظاهرش می‌شود — ناهماهنگ با ریتم ۰.۲/۰.۳/۰.۴ سایر کارت‌ها (احتمالاً وقتی ۳ کارت بود نوشته شده).
5. **خطوط ۳۲-۳۴ با ورودی فارسی سرور — bidi بدون direction:** خطاهای فارسی app.py:1033/1036/1047/1050/1146 در `.status-msg` بدون `dir="rtl"` رندر می‌شوند؛ در صفحهٔ LTR حروف فارسی درست نمایش داده می‌شود ولی آمیختگی با اعداد/ونگلیش («Build depth saved») در یک خط ممکن است ترتیب بصری به‌هم‌ریخته بدهد. فونت مشکلی ندارد چون زنجیرهٔ body از base.html شامل Vazirmatn است.
6. **UX امنیتی — پیام خطای یکسان برای پسورد فعلی اشتباه (خط ۱۶۰ ← app.py:1033):** درست و بدون نشت؛ فقط تذکر: کلاینت پیشاپیش فقط طول/تطابق را می‌سنجد و «پسورد فعلی اشتباه» فقط از سرور می‌آید — رفتار صحیح.
7. **دسترس‌پذیری:** دکمه‌ها با `onclick` inline و بدون `type` مشخص (خطوط ۷۳/۹۱/۱۲۱ داخل فرم نیستند، پس submit نمی‌شوند — مشکلی نیست)؛ لیبل‌ها (۶۲/۶۶/۷۰/۸۴/۸۸/۱۱۶) بدون `for`/`id` جفت‌شده‌اند → کلیک روی لیبل به input نمی‌رود و screen reader ارتباط را از دست می‌دهد؛ `aria-live` روی باکس‌های وضعیت (`pass_status` و غیره) نیست → تغییرات وضعیت به AT اعلام نمی‌شود.
8. **امنیت:** XSS بسته است (textContent در همهٔ مسیرها + autoescape برای دو `{{ }}`)؛ CSRF از wrapper base.html تأمین می‌شود و `csrf_protect` (app.py:582-588) هدر را می‌پذیرد؛ ۴۰۱ «login» برای ناشناس‌ها قبل از هر چیز (app.py:1028/1042). **ریسک فعال یافت نشد.**
9. **TODO/نامشخص:** یافت نشد؛ تنها نامعلومِ سند: مقدار اولیهٔ `build_depth` در config.json تازه (خارج از دامنهٔ این فایل).

## ۸) اتصال‌ها

**رندرکننده:** فقط `app.py:826` — روتهٔ `GET /admin/settings` (`admin_settings`) پس از `require_login` با `config=cfg().public_data()`.

**چه چیزی را مصرف می‌کند (خروجی):** `base.html` (extends) ← fetch-wrapper/فونت/پالت؛ ۴ اندپوینت API جدول بخش ۳؛ `lib.stats_snapshot` به‌طور غیرمستقیم از طریق `/api/stats`.

**تست‌های متصل (Grep در tests/):**
- `tests/test_web.py:234-244` — `test_admin_page_leaks_no_secrets` روی `/admin/settings`: صفحه نباید `password_hash`/`secret_key`/کلید API را نشت کند (قرارداد `public_data` که این قالب مصرفش می‌کند).
- `tests/test_fast_mode_ui.py` — helper login-محور صفحات ادمین؛ سناریوهای depth در `/api/save-depth` (مسیر مصرف‌شدهٔ کارت چهارم).
- `tests/test_web.py:40` — POSTهای هدر-دار `X-CSRF-Token` همان قراردادی که wrapper base.html برای fetchهای این صفحه اجرا می‌کند.
- هم‌سایگی مسیر: `/admin/settings/api` (api_settings.html) صفحهٔ مجزاست و این فایل به آن لینک ندارد (ناوبری از base.html می‌آید).
