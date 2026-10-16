# مستند کامل فایل `src/lazarus/web/templates/login.html`

> تولیدشده در بازبینی عمیق ۴-عاملی LAZARUS · commit 00c699e · tag v5.13.3 · 2026-10-16

## ۱) شناسنامه

| ویژگی | مقدار |
|---|---|
| مسیر | `src/lazarus/web/templates/login.html` |
| تعداد خطوط واقعی | ۲۳۱ (wc -l راستی‌آزمایی شد) |
| حجم | ۱۸۲۴۸ بایت |
| نوع فایل | قالب Jinja2 مستقل (سند HTML کامل، بدون extends؛ CSS و JS درون‌خطی) |
| جایگاه در پکیج | لایهٔ وب (`src/lazarus/web/templates/`)؛ یکی از فقط دو قالبِ ریشه‌دار (به‌همراه setup.html) که زیر `base.html` نمی‌نشینند |
| نقش یک‌خطی | صفحهٔ ورود ادمین: فرم POST با CSRF + اسلایدشوی بازاریابی ۴ اسلایدی + پس‌زمینهٔ دکوراتیو چندلایه (blob/particle/grid/grain/cursor-glow) |

## ۲) جایگاه در معماری

این قالب دروازهٔ احراز هویت کل پنل است و فقط توسط روتهٔ `GET/POST /admin/login` رندر می‌شود (app.py:773-793): در GET با `error=None`، در POST ناموفق با پیام فارسی «نام کاربری یا پسورد اشتباه است» (app.py:792) و در حالت rate-limit با وضعیت HTTP 429 و پیام «تلاش زیاد. ۵ دقیقه دیگر امتحان کنید.» (app.py:781-784). روتهٔ `setup` (app.py:746) و `require_login` کاربران را به همین صفحه ریدایرکت می‌کنند، پس دروازهٔ اولِ «setup → login → admin» است. قرارداد امنیتی‌اش را با بک‌اند جفت کرده: فرم فیلد مخفی `csrf_token` دارد (خط ۱۸۴) که با `csrf_protect` در app.py:552-592 سنجیده می‌شود — و توکن از context processor سراسری `inject_csrf` (app.py:666-670) می‌آید که همین رندر، سشن CSRF را می‌سازد. برخلاف صفحات پنل، این صفحه سند کامل مستقلی است: پالت CSS خودش را در `:root` کپی می‌کند (خط ۱۰)، فونت‌ها را مستقیم از `/static/fonts/fonts.css` می‌گیرد (خط ۸، سیاست T5.8) و هیچ وابستگی به JS/CSS پنل ندارد. کامنت خطوط ۲۱۲-۲۱۶ سابقهٔ طراحی را ثبت کرده: اسپینر قلابی «Security check» ۲.۵ ثانیه‌ای حذف شده و هیچ جانشین کلاینت‌سیدی ندارد (تأیید واقعی روی سرور انجام می‌شود).

## ۳) وابستگی‌ها

فایل غیر-py؛ ارجاع‌های مفهومی:

| وابسته | از کجا | دقیقاً برای چه |
|---|---|---|
| `/static/fonts/fonts.css` | خط ۸، پوشهٔ `web/static/fonts/` | بارگذاری سه خانوادهٔ فونت self-hosted (Space Grotesk / Vazirmatn / JetBrains Mono) بدون منبع ریموت (T5.8) |
| `{{ csrf_token }}` | context processor (app.py:666-670) | فیلد مخفی فرم (خط ۱۸۴)؛ جفت با csrf_protect |
| `{{ error }}` | روتهٔ رندرکننده (app.py:784/792/793) | پیغام خطا؛ **مقدار واقعی فارسی است** («تلاش زیاد…» / «نام کاربری یا پسورد اشتباه است») |
| `action` غایب فرم (خط ۱۸۳) | مرورگر | POST به همان URL جاری (`/admin/login`) |
| `LoginGuard` | app.py (سمت سرور) | شمارش تلاش ناموفق per-IP؛ صفحه فقط 429 دریافت می‌کند |
| نکتهٔ فونتی | — | خط ۱۲ فقط `'Space Grotesk', sans-serif` دارد — بدون Vazirmatn؛ ولی `{{ error }}` فارسی رندر می‌شود (یافتهٔ ۷-۲) |

## ۴) ثابت‌ها و متغیرهای سطح ماژول

| نام | نوع | مقدار/پیش‌فرض | نقش و اثر |
|---|---|---|---|
| متغیرهای `:root` (خط ۱۰) | CSS vars | `--bg:#09090b; --surface-2:#1c1c21; --surface-3:#27272a; --border:#27272a; --border-subtle:#1e1e22; --text-main:#fafafa; --text-muted:#a1a1aa; --text-subtle:#52525b; --primary:#818cf8; --danger:#ef4444; --success:#22c55e; --brand-500:#6366f1; --brand-700:#4338ca` | کپی دستی پالت base.html؛ توجه: `--surface-3` و `--border` هر دو `#27272a`؛ ریسک drift دو-جایی |
| `navPhrases` | `const Array<string>` (خط ۲۱۹) | `['pip install -e .','lazarus --host 0.0.0.0','describe your site in chat','proposal → blueprint → build']` | ۴ عبارت تایپ هدر — در برابر ۵ عبارت index.html (اینجا `preview → publish` غایب) |
| `navEl` | `const Element` (خط ۲۲۰) | `getElementById('navTyped')` | مقصد تایپ ناوبری |
| `nI, nC, nD` | `let number/number/boolean` (خط ۲۲۰) | `0,0,false` | ماشین حالت تایپ ناوبری (اندیس عبارت/کاراکتر/فاز پاک‌کردن) |
| `curSlide` | `let number` (خط ۲۲۵) | `0` | اسلاید فعال کاروسل |
| `slides`, `dots` | `const NodeList` (خط ۲۲۵) | `querySelectorAll('.slide')` / `('.slide-dot')` | ۴ اسلاید و ۴ نقطه |
| selectorهای دکوراتیو | CSS | `.bg-canvas/.blob(-1..3)/.particles/.particle/.grid-lines/.grain/.cursor-glow` | ۵ لایهٔ پس‌زمینه؛ همه `pointer-events:none` بجز blobها (که پشت‌صحنه‌اند) |
| `@keyframes b1/b2/b3/pf/blink/sh/sp` | CSS | خطوط ۱۹-۲۱، ۲۵، ۴۱، ۸۴، ۸۶ | حرکت blobها (۸/۱۰/۱۲s)، صعود ذره، چشمک کرسر، جاروی security-check، چرخش spinner |

## ۵) کلاس‌ها و توابع

### `navType()` — خط ۲۲۱ (آغاز با `setTimeout(navType,1000)` خط ۲۲۲)

- **ورودی/خروجی:** هیچ؛ همه‌چیز از/به `navPhrases/navEl/nI/nC/nD`.
- **منطق:** فاز تایپ: `navEl.textContent = c.substring(0, nC+1)`، `nC++`؛ به انتهای عبارت که رسید `nD=true` و با `setTimeout(...,2000)` پس از ۲ ثانیه فاز را ریست و تابع را بازمی‌خواند (`nD=false; nC=0; nI=(nI+1)%4`); در میانهٔ تایپ `setTimeout(navType, 60+random*30)`. فاز پاک‌کردن: substring تا `nC-1`، `nC--`؛ به صفر که رسید `nD=false; nI=(nI+1)%4` و `setTimeout(navType,400)`؛ حین پاک‌کردن `setTimeout(navType,20)`.
- **تفاوت ساختاری با index.html:239:** اینجا مکث ۲ ثانیه با setTimeout تودرتو و `return` پیاده شده، نه با متغیر `delay`؛ حلقه هرگز متوقف نمی‌شود.
- **addListener ندارد؛ fetch ندارد.**

### `goTo(i)` — خط ۲۲۶

- **ورودی:** `i:number` (اندیس مقصد؛ از `parseInt(d.dataset.idx)` خط ۲۲۷ یا از `setInterval` خط ۲۲۸).
- **خروجی/raises:** هیچ؛ اگر `i` خارج از 0..3 باشد `slides[i]` undefined → TypeError (امروز هر دو فراخوان امن‌اند).
- **منطق:** `active` را از اسلاید و نقطهٔ فعلی (`curSlide`) برمی‌دارد، `curSlide=i` می‌گذارد و `active` را به اسلاید/نقطهٔ جدید اضافه می‌کند؛ انتقال بصری با transition خط ۴۸ (`opacity/transform 0.5s`).
- **عوارض:** دو `addEventListener('click')` روی هر نقطه (خط ۲۲۷) و یک `setInterval(()=>goTo((curSlide+1)%slides.length),4000)` (خط ۲۲۸) — چرخش خودکار ۴ ثانیه‌ای که با کلیک کاربر **reset نمی‌شود** (یافتهٔ ۷-۶).

### بلاک‌های JS بدون تابع (سطح اسکریپت)

| خطوط | کد | اثر |
|---|---|---|
| ۲۰۷ | حلقهٔ `for(let i=0;i<50;i++)` | ساخت ۵۰ `div.particle`: left تصادفی ۰-۱۰۰٪، `animationDuration` بین ۱۰-۲۵s، `animationDelay` ۰-۱۵s، ابعاد ۱-۴px، `opacity` ۰.۱-۰.۶؛ الحاق به `#particles` |
| ۲۱۰ | `document.addEventListener('mousemove', e=>{...})` | جابجایی `#cursorGlow` به `clientX/clientY` (بدون throttle؛ transform transition 0.1s آن را نرم می‌کند) |
| ۲۱۲-۲۱۶ | کامنت ۵ خطی | سابقهٔ حذف اسپینر قلابی «Security check»؛ «هیچ چیز صادقانه‌ای سمت کلاینت نیست، پس هیچ چیز انجام نمی‌شود» |
| ۲۲۲ | `setTimeout(navType,1000)` | شروع تایپ با ۱ ثانیه تأخیر |
| ۲۲۷-۲۲۸ | listener نقطه‌ها + interval | تعامل کاروسل (به `goTo`) |

### عناصر فرم (قرارداد POST)

| عنصر | خط | ویژگی‌های کلیدی |
|---|---|---|
| `<form class="login-form" method="POST">` | ۱۸۳ | بدون action → POST به `/admin/login` |
| `<input type="hidden" name="csrf_token" value="{{ csrf_token }}">` | ۱۸۴ | قراردادی که `_csrf_of` در tests/test_web.py:9-29 و test_fast_mode_ui.py:23-37 به آن وابسته است |
| `<input type="text" name="username" ... required autocomplete="username">` | ۱۸۹ | placeholder «ali»؛ آیکون کاربر SVG خط ۱۸۸ |
| `<input type="password" name="password" ... required autocomplete="current-password">` | ۱۹۶ | آیکون قفل SVG خط ۱۹۵ |
| `<button type="submit" id="submitBtn">Sign in</button>` | ۱۹۹ | `id="submitBtn"` امروز توسط هیچ JSای مصرف نمی‌شود (باقی‌ماندهٔ اسپینر حذف‌شده — یافتهٔ ۷-۴) |

## ۶) پوشش ترتیبی فایل

| خطوط | چه چیزی هست | چرا لازم است |
|---|---|---|
| ۱-۵ | DOCTYPE، `<html lang="en" dir="ltr">`، charset، viewport | سند مستقل؛ صفحهٔ انگلیسی LTR |
| ۶ | `<title>Sign in — LAZARUS</title>` | عنوان تب |
| ۷-۸ | کامنت T5.8 + `<link rel="stylesheet" href="/static/fonts/fonts.css">` | فونت self-hosted؛ گیت تست test_fonts.py:24-25 همین لینک را در صفحه می‌سنجد |
| ۹-۱۱ | `<style>` و `:root` و reset جهانی | پالت کپی‌شده + `*{margin:0;padding:0;box-sizing:border-box}` |
| ۱۲ | body | فونت `'Space Grotesk',sans-serif`، پس‌زمینهٔ `--bg`، `overflow-x:hidden` |
| ۱۴-۲۱ | `.bg-canvas` + سه `.blob` + keyframes `b1/b2/b3` | سه هالهٔ blur-100px با mix-blend-mode:screen و حرکت آهستهٔ ۸/۱۰/۱۲ ثانیه‌ای |
| ۲۳-۲۵ | `.particles/.particle` + `@keyframes pf` | ذرات ۳px رنگ `rgba(229,106,74,0.5)` (نارنجی!) با صعود از 100vh تا -10vh |
| ۲۷-۲۹ | `.grid-lines` + `.grain` | گرید ۸۰px با شفافیت ۰.۰۳ و نویز SVG feTurbulence با data-URI در شفافیت ۰.۰۴ |
| ۳۰ | `.cursor-glow` | هالهٔ ۳۰۰px که با ماوس حرکت می‌کند |
| ۳۲-۴۱ | header + `.header-inner/-left/-logo` + `.nav-typing/.prompt/.nav-cursor` + `@keyframes blink` | هدر چسبان ۵۶px با backdrop-blur، لوگوی گرادیانی با SVG قلم/شعله (خط ۱۰۹)، متن «LAZARUS»، ترمینال تایپ‌شوندهٔ ناوبری |
| ۴۳ | `.main-layout` | چیدمان دوستونی flex با `min-height:calc(100vh - 56px)` |
| ۴۵-۵۹ | `.login-left` + `.slide-container/.slide/.active` + `.slide-eyebrow/-title/-desc/-pills` + `.pill(-icon/-green/-blue/-purple)` + `.slide-dots/.slide-dot(.active)` | سیستم کاروسل: اسلاید غیرفعال `translateX(40px)+opacity:0`، نقطهٔ فعال ۲۴px قرصی |
| ۶۱-۶۶ | `.login-right/.login-box/.login-header` | ستون فرم ۴۲۰px، تیتر «Sign in to LAZARUS» و زیرنویس «Your account: sites, settings, API key.» |
| ۶۸-۷۷ | `.login-form/.form-group/.form-label(.req)/.input-wrap/.form-input` | فرم عمودی؛ input با padding چپ ۳۸px برای آیکون، focus ring آبی ۳px، svg با `:focus-within` بنفش می‌شود |
| ۷۹-۸۰ | `.error-msg` | باکس قرمز شفاف برای `{{ error }}` |
| ۸۲-۸۶ | `.security-check` + `@keyframes sh` + `.spinner` + `@keyframes sp` | **CSS مرده** — هیچ عنصری با این کلاس‌ها در مارک‌آپ نیست (به ۷-۴) |
| ۸۸-۹۴ | `.submit-btn` + `::before`/hover/active/disabled | دکمهٔ گرادیانی ۴۴px با ripple؛ حالت disabled آماده اما بی‌مصرف |
| ۹۶ | `@media(max-width:900px)` | حذف ستون چپ و nav-typing؛ تمام-عرض شدن فرم |
| ۹۸-۱۰۴ | بستن head، آغاز body، پنج لایهٔ پس‌زمینه | ترتیب DOM: canvas ذره‌ها `#particles`، grid-lines، grain، `#cursorGlow` |
| ۱۰۶-۱۱۸ | header کامل | لوگو + برند + ترمینال تایپ (`$` + `#navTyped` + کرسر) |
| ۱۲۰-۱۲۲ | `.main-layout` + `.login-left` | ستون اسلاید |
| ۱۲۴-۱۳۳ | اسلاید ۰ (`data-slide="0"`, active) | eyebrow سبز «AI-Powered CMS»؛ «Build websites with artificial intelligence»؛ «…One prompt, full site.»؛ سه pill: «+ No setup fee» / «* Instant deploy» / «# Private by default» |
| ۱۳۴-۱۴۲ | اسلاید ۱ | eyebrow آبی «Privacy First»؛ «Your data stays on your server»؛ «Ghost Mode ensures your prompts are never stored. Zero-retention by design.»؛ pillها: «* Zero-retention» / «# Self-hosted» — **ادعای بدون پشتوانه در کد** (به ۷-۱) |
| ۱۴۳-۱۵۱ | اسلاید ۲ | eyebrow بنفش «Smart Generation»؛ «One prompt, complete website»؛ «HTML, CSS, and JavaScript generated automatically. Preview instantly.»؛ pillها: «+ HTML + CSS + JS» / «* Auto-validated» |
| ۱۵۲-۱۶۰ | اسلاید ۳ | eyebrow کهربایی «Pay As You Go»؛ «No subscriptions. Just tokens.»؛ «Top up your balance and pay only for what you use.»؛ pillها: «* No subscription» / «+ Real-time billing» — **سیستم billing/بالانس در کد وجود ندارد** (به ۷-۱) |
| ۱۶۱-۱۶۶ | `.slide-dots` | چهار نقطه با `data-idx="0..3"` (اولی active) — فقط کلیک، بدون نقش ARIA |
| ۱۷۰-۱۷۶ | `.login-right/.login-box/.login-header` | تیتر و زیرنویس فرم |
| ۱۷۷-۱۸۲ | `{% if error %}` … `{{ error }}` … `{% endif %}` | تنها بلاک‌های Jinja فایل؛ رندر شرطی پیام خطا با آیکون ضربدر (خط ۱۷۹) |
| ۱۸۳-۲۰۰ | فرم کامل | hidden CSRF، دو input با آیکون، دکمهٔ submit (جدول بخش ۵) |
| ۲۰۵-۲۰۷ | آغاز `<script>` + تولید ذرات | ۵۰ ذره (به بخش ۵) |
| ۲۰۹-۲۱۰ | cursor glow + mousemove | دنبال‌کردن ماوس |
| ۲۱۲-۲۱۶ | کامنت حذف اسپینر قلابی | سند تصمیم امنیتی (honest client-side) |
| ۲۱۸-۲۲۲ | navPhrases + navType + شروع | تایپ هدر (به بخش ۵) |
| ۲۲۴-۲۲۸ | کاروسل: state + goTo + click + interval | چرخش دستی/خودکار اسلایدها |
| ۲۲۹-۲۳۱ | `</script></body></html>` | پایان سند |

## ۷) بازبینی سخت‌گیرانه

1. **خطوط ۱۳۴-۱۴۲ و ۱۵۲-۱۶۰ — بازاریابی ناهمسو با کد (C1 در docs/reviews/zone-4-crosscheck.md:34):** «Ghost Mode ensures your prompts are never stored. Zero-retention by design» در حالی که هر پیام چت در `~/.lazarus/memory/conversations.json` ذخیره می‌شود (memory.py:44-55؛ مسیر رندر app.py:520) و هیچ «Ghost Mode»ای در src/ وجود ندارد (Grep: بدون نتیجه)؛ «Top up your balance / Real-time billing» بدون هیچ سیستم billing/بالانس در کد. ادعاهای «Instant deploy» نیز غیرواقع‌سنج. اصلاح پیشنهادی همان crosscheck: حذف اسلایدها یا بازنویسی به ادعاهای قابل‌اثبات.
2. **خطوط ۱۲ و ۸۰ — fallback فونت فارسی ناقص در برابر `{{ error }}` فارسی:** زنجیرهٔ فونت فقط `'Space Grotesk', sans-serif` است؛ ولی این صفحه در runtime رشتهٔ فارسی رندر می‌کند (app.py:784 «تلاش زیاد. ۵ دقیقه دیگر امتحان کنید.» و app.py:792 «نام کاربری یا پسورد اشتباه است» در خط ۱۸۰). تحلیل استاتیک پیشین (مستند Vazirmatn: «login.html متنی عربی ندارد») از `{{ error }}` پویا غافل بوده — متن خطای فارسی به Vazirmatn نمی‌رسد و به sans-serif عمومی می‌افتد. همچنین باکس `.error-msg` بدون `dir="rtl"` است.
3. **خط ۱۰ — کپی پالت از base.html:** ۱۳ متغیر تکرار شده؛ هر تغییر پالت در base.html باید دستی اینجا هم اعمال شود و هیچ گیت تستی هم‌خوانی را نمی‌سنجد (ریسک drift دوپاره‌شدن هویت بصری). ضمناً `--surface-3` و `--border` هر دو `#27272a` — یکی احتمالاً اشتباه تایپی است.
4. **خطوط ۸۲-۸۶ و ۱۹۹ — کد مردهٔ پس از حذف اسپینر:** `.security-check`، `.spinner`، `@keyframes sh`، `@keyframes sp` بدون هیچ عنصر متناظر؛ `id="submitBtn"` (خط ۱۹۹) هم دیگر از JS مصرف نمی‌شود (کامنت ۲۱۲-۲۱۶ تأیید می‌کند مصرف‌کنندهٔ قبلی حذف شده).
5. **خط ۲۴ — رنگ ناهمگون ذرات:** `rgba(229,106,74,…)` نارنجی/زنگاری است در پالتی که کاملاً نیلی/بنفش است؛ احتمالاً باقی‌ماندهٔ تم دیگری.
6. **خط ۲۲۸ — interval کاروسل با کلیک هم‌نفس نمی‌شود:** `setInterval` ۴ ثانیه‌ای reset نمی‌شود؛ کلیک روی نقطه (خط ۲۲۷) می‌تواند بلافاصله با پرش خودکار بعدی تصادم کند؛ همچنین هیچ pause-on-hover/`prefers-reduced-motion`ای برای کاروسل خودکار و ذرات/blobهای بی‌پایان نیست (WCAG 2.2.2).
7. **دسترس‌پذیری:** خطوط ۱۶۲-۱۶۵ نقطه‌های کاروسل `div` با `cursor:pointer` اما بدون `role="button"`/`tabindex`/`aria-label` → با کیبورد غیرقابل‌استفاده؛ اسلایدهای نامرئی (`opacity:0; pointer-events:none`) همچنان در accessibility tree متن دارند (باید `aria-hidden`/`hidden` می‌گرفتند)؛ لایه‌های دکوراتیو (۱۰۰-۱۰۴) بدون `aria-hidden`.
8. **خط ۲۱۰ — mousemove بدون guard برای نبودن عنصر:** اگر `#cursorGlow` روزی حذف شود، `g.style` روی null می‌ترکد؛ همچنین حرکت هاله روی دستگاه لمسی هرگز اجرا نمی‌شود و عنصر در وضعیت اولیه (بدون left/top صریح) می‌ماند.
9. **امنیت — مثبت‌ها:** فیلد CSRF مخفی (۱۸۴) که تست‌های متعدد به آن وابسته‌اند (test_web.py:19-29، test_web_security.py:43-59)؛ `autocomplete="current-password"` درست (۱۹۶)؛ `required` سمت کلاینت صرفاً UX است و اعتبارسنجی واقعی سمت سرور؛ `X-Frame-Options: DENY` روی همین صفحه هم تست می‌شود (test_web.py:772-774). **ریسک امنیتی فعال یافت نشد**؛ تنها حاشیه: پیام خطای ۷۹۲ تفاوت «کاربر اشتباه»/«پسورد اشتباه» را افشا نمی‌کند — درست.
10. **TODO:** غیر از کامنت مستند ۲۱۲-۲۱۶ هیچ TODO/متغیر نامعلومی نیست.

## ۸) اتصال‌ها

**رندرکننده (Grep render_template در src/):**
- `app.py:782-784` — POST در حالت rate-limit: `render_template("login.html", error="تلاش زیاد. ۵ دقیقه دیگر امتحان کنید."), 429`
- `app.py:792` — POST با اعتبار ناموفق: `error="نام کاربری یا پسورد اشتباه است"`
- `app.py:793` — GET ساده: `error=None`
- ریدایرکت‌شوندگان به این صفحه: `setup` (app.py:746)، `require_login` (مثلاً app.py:811-812/818-819/824-825/830-831)، `logout` پس از پاک‌کردن سشن به `/` می‌رود نه login (app.py:795-805).

**چه چیزی را مصرف می‌کند:** `/static/fonts/fonts.css` (خط ۸) ← سه باینری فونت؛ context processor `inject_csrf` (app.py:666-670) برای `{{ csrf_token }}`؛ `csrf_protect` سمت سرور (app.py:552-592) قرارداد فیلد خط ۱۸۴ را می‌سنجد.

**تست‌های متصل (Grep در tests/):**
- `tests/test_web.py:9-29` — regex `name="csrf_token" value="([^"]+)"` روی صفحهٔ login و helper `_csrf_of`/`login` (POST با csrf_token) — قرارداد فیلد مخفی را قفل می‌کند؛ helper در ده‌ها تست پس از آن مصرف می‌شود.
- `tests/test_web.py:220-229` — `test_login_rate_limited`: ۱۲ POST پشت‌سرهم با یک توکن؛ انتظار 429 در مجموعهٔ کدها (قرارداد پیام «تلاش زیاد…» با وضعیت 429).
- `tests/test_web.py:179` — ریدایرکت `/admin/login` برای کاربر ناشناس (Location شامل همین مسیر).
- `tests/test_web.py:772-774` — `X-Frame-Options: DENY` روی `/admin/login` (صفحهٔ login نباید iframe شود).
- `tests/test_web_security.py:57-59` — POST عمومی بدون CSRF → رد (قرارداد csrf_protect حتی قبل از auth).
- `tests/test_fonts.py:24-25` — حضور `/static/fonts/fonts.css` در صفحهٔ login (سیاست T5.8).
- `tests/test_fast_mode_ui.py:23-37` — همان helper login برای سناریوهای fast-mode UI.
- ارجاع متنی: `web/static/fonts/README.md` در کامنت خط ۷.
