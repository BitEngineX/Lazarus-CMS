# مستند کامل فایل `src/lazarus/web/templates/setup.html`

> تولیدشده در بازبینی عمیق ۴-عاملی LAZARUS · commit 00c699e · tag v5.13.3 · 2026-10-16

## ۱) شناسنامه

| ویژگی | مقدار |
|---|---|
| مسیر | `src/lazarus/web/templates/setup.html` |
| تعداد خطوط واقعی | ۱۸۳ (wc -l راستی‌آزمایی شد) |
| حجم | ۱۵۶۱۴ بایت |
| نوع فایل | قالب Jinja2 مستقل (سند HTML کامل، بدون extends؛ CSS/JS درون‌خطی) |
| جایگاه در پکیج | لایهٔ وب (`src/lazarus/web/templates/`)؛ دومین و آخرین قالبِ ریشه‌دار (کنار login.html) که زیر base.html نمی‌نشیند |
| نقش یک‌خطی | جادار اولین‌اجرا: با اعتبارنامهٔ تصادفیِ چاپ‌شده در ترمینال احراز هویت می‌کند و یوزرنیم/پسورد دائمی ادمین را می‌سازد |

## ۲) جایگاه در معماری

این قالب گیتِ «setup → login → admin» را باز می‌کند و فقط توسط روتهٔ `GET/POST /admin/setup` رندر می‌شود (app.py:742-769). روته فقط وقتی زنده است که `config.data["is_first_run"]` برقرار باشد (پرچمی که در ساخت کانفیگ True می‌شود — config.py:105 — و تنها با `complete_setup` خاموش می‌شود — config.py:225-230؛ مهاجرتِ «رفع فریز» config.py:158-162 هم جلوی قفل‌شدن کاربرِ بدون `usr_` را می‌گیرد)؛ در غیر این صورت به login ریدایرکت می‌شود (app.py:745-746) و برعکس، login در حالت first-run به همین صفحه برمی‌گرداند (app.py:776-777). فرم چهار فیلد دارد: `gen_username`/`gen_password` (اعتبارنامهٔ یک‌بارمصرفِ تولیدشده در اولین ساخت کانفیگ — `usr_` + ۱۰ کاراکتر تصادفی در config.py:85 و رمز ۲۰ کاراکتری در config.py:86 که `__main__` آن را در ترمینال چاپ می‌کند) و `new_username`/`new_password` دائمی. POST در خانوادهٔ `PUBLIC_POST_ROUTES` است (app.py:562) یعنی csrf_protect آن را حتی بدون سشن لاگین می‌سنجد و توکن از فیلد مخفی خط ۱۳۶ می‌آید. در موفقیت، `complete_setup` پرچم را می‌بندد، سشن ادمین ساخته می‌شود و به `/admin` می‌رود (app.py:764-767). این صفحه از نظر بصری دوقلوی login.html است (همان پالت/بلاب‌ها/ذرات) با دو تفاوت ساختاری: ستون چپ کاروسل ندارد (یک feature-card ثابت) و اسکریپت فقط دکوراتیو است — هیچ fetch/onclickی ندارد.

## ۳) وابستگی‌ها

فایل غیر-py؛ ارجاع‌های مفهومی:

| وابسته | از کجا | دقیقاً برای چه |
|---|---|---|
| `/static/fonts/fonts.css` | خط ۸، `web/static/fonts/` | فونت‌های self-hosted (T5.8)؛ گیت تست test_fonts.py همین لینک را در صفحات می‌سنجد |
| `{{ csrf_token }}` | context processor (app.py:666-670) | فیلد مخفی خط ۱۳۶؛ جفت با csrf_protect (app.py:571-592) و `PUBLIC_POST_ROUTES` (app.py:562) |
| `{{ error }}` | روتهٔ رندرکننده (app.py:755/758/761/769) | خطاهای فارسی: «اطلاعات ورود اشتباه است» / «یوزرنیم حداقل ۲ کاراکتر» / «پسورد حداقل ۸ کاراکتر» |
| `success` (متغیر context) | app.py:755/758/761/769 | **ارائه می‌شود ولی قالب هرگز مصرفش نمی‌کند** — متغیر مرده (۷-۲) |
| `Config.login` / `complete_setup` | app.py:754/764 ← config.py | اعتبارسنجی `gen_*` و نهایی‌سازی `new_*` + بستن `is_first_run` |
| اعتبارنامهٔ `usr_…` | config.py:85-86 (تولید) + `__main__` (چاپ ترمینال) | همان چیزی که placeholderهای «usr_xxxx...» و «from terminal» به آن اشاره می‌کنند |
| `action` غایب فرم (خط ۱۳۵) | مرورگر | POST به همان `/admin/setup` |
| نکتهٔ فونتی | — | خط ۱۲ فقط `'Space Grotesk', sans-serif` — بدون Vazirmatn؛ ولی `{{ error }}` فارسی است (۷-۳) |

## ۴) ثابت‌ها و متغیرهای سطح ماژول

| نام | نوع | مقدار/پیش‌فرض | نقش و اثر |
|---|---|---|---|
| متغیرهای `:root` (خط ۱۰) | CSS vars | عیناً همان ۱۳ متغیر login.html:10 (`--bg`…`--brand-700`) | کپی دوم پالت؛ همان ریسک drift |
| `@keyframes b1/b2` (۱۹-۲۰) | CSS | مثل login + **`rotate(0→135deg)`/`rotate(0→-120deg)`** | تفاوت با login: بلاب‌ها اینجا می‌چرخند |
| `@keyframes gp` (۲۹) | CSS | `opacity 0.3→0.8→0.3` روی `::before` گرید (۲۸) | تنفس ۴ ثانیه‌ای خطوط گرید — در login نیست |
| `@keyframes fU/fSR/fSL` (۴۳/۴۸/۵۷) | CSS | fadeUp / از چپ (-40px) / از راست (40px) | ورود پله‌ای ستون‌ها، eyebrow تا دکمه با تأخیرهای ۰.۳s تا ۱.۱s |
| selectorهای فرم | CSS | `.setup-section/.setup-section-title` (۷۶-۷۷)، `.form-hint` (۷۴)، `.error-msg` (۷۹-۸۰)، `.submit-btn` (۸۲-۸۶)، `.login-left/.login-right/.feature-*  /.pill*` | بخش‌بندی دو-بخشی فرم (اعتبار فعلی / اعتبار جدید) |
| `.form-group:nth-child(1..6)` (خط ۶۵) | CSS | تأخیرهای ۰.۸ تا ۱.۰۵ ثانیه | **قواعد ۵ و ۶ مرده‌اند** — فقط ۴ form-group در DOM هست (۷-۵) |
| `particlesEl`/`glow` | `const Element` (۱۷۹/۱۸۰) | `#particles`/`#cursorGlow` | مقاصد JS دکوراتیو؛ برخلاف login، `glow` یک‌بار کش می‌شود |
| IDهای DOM | attr | فقط `particles` و `cursorGlow` | هیچ id فرمی وجود ندارد؛ فرم کاملاً POST سنتی است (بدون JS) |

## ۵) کلاس‌ها و توابع

**هیچ تابع JS، هیچ `addEventListener`، هیچ `fetch`/`EventSource` و هیچ `onclick`ی در این فایل نیست** — کل رفتار تعاملی، ارسال فرم HTML خالص است. تنها دو بلاک اسکریپت دکوراتیو:

| خط | کد | اثر |
|---|---|---|
| ۱۷۹ | حلقهٔ `for(let i=0;i<50;i++)` | ساخت ۵۰ `div.particle` با left/duration(۱۰-۲۵s)/delay(۰-۱۵s)/size(۱-۴px)/opacity(۰.۱-۰.۶) تصادفی و الحاق به `particlesEl` — عین منطق login.html:207 با یک بهینهٔ کوچک: `particlesEl` یک‌بار گرفته شده |
| ۱۸۰ | `document.addEventListener('mousemove', e=>{...})` | تنها listener فایل؛ `glow.style.left/top = clientX/clientY` — نسخهٔ تمیزترِ login.html:210 (عنصر یک‌بار در `glow` کش شده، نه در هر رویداد) |

### بلاک‌های Jinja و عناصر فرم (قرارداد POST)

| عنصر | خط | قرارداد |
|---|---|---|
| `{% if error %}` … `{{ error }}` … `{% endif %}` | ۱۲۹-۱۳۴ | رندر شرطی پیام خطای فارسی سرور با آیکون ضربدر (۱۳۱) |
| `<form class="login-form" method="POST">` | ۱۳۵ | بدون action → POST به `/admin/setup` |
| `<input type="hidden" name="csrf_token" value="{{ csrf_token }}">` | ۱۳۶ | تنها راه تأمین توکن برای این POST عمومی (app.py:562/582-590) |
| `<input type="text" name="gen_username" ... required autocomplete="off">` | ۱۴۳ | placeholder «usr_xxxx...» — یوزر تولیدی config.py:85 |
| `<input type="password" name="gen_password" ... required autocomplete="off">` | ۱۵۰ | placeholder «from terminal» — رمز چاپ‌شده در ترمینال |
| `<input type="text" name="new_username" ... required autocomplete="off">` | ۱۶۰ | placeholder «ali» |
| `<input type="password" name="new_password" ... required minlength="8" autocomplete="off">` | ۱۶۷ | تنها input با `minlength`؛ hint متنی خط ۱۶۹ |
| `<button type="submit" class="submit-btn">Create account</button>` | ۱۷۲ | submit سنتی؛ بدون id و بدون JS |

**نقشهٔ سرور این فرم (app.py:748-767):** `config.login(gen_username, gen_password)` ناموفق → خط ۷۵۵ «اطلاعات ورود اشتباه است»؛ `len(new_username.strip())<2` → خط ۷۵۹؛ `len(new_password.strip())<8` → خط ۷۶۲؛ موفق → `complete_setup`، `session["logged_in"]=True`، `session["user"]=new_user`، redirect به `url_for("admin")`.

## ۶) پوشش ترتیبی فایل

| خطوط | چه چیزی هست | چرا لازم است |
|---|---|---|
| ۱-۵ | DOCTYPE، `lang="en" dir="ltr"`، charset، viewport | سند مستقل انگلیسی LTR |
| ۶ | `<title>Setup — LAZARUS</title>` | عنوان تب |
| ۷-۸ | کامنت T5.8 + لینک fonts.css | فونت self-hosted |
| ۹-۱۲ | `<style>` + `:root` + reset + body | پالت کپی و فونت پایه (بدون Vazirmatn — ۷-۳) |
| ۱۴-۲۱ | `.bg-canvas` + سه blob + b1/b2/b3 | هاله‌های blur با چرخش (تفاوت با login) |
| ۲۳-۲۵ | `.particles/.particle` + `pf` | ذرات نارنجی `rgba(229,106,74,0.5)` صعودکننده |
| ۲۷-۲۹ | `.grid-lines` + `gp` | گرید ۸۰px با تنفس opacity |
| ۳۱ | `.grain` | نویز feTurbulence با data-URI، شفافیت ۰.۰۴ |
| ۳۳ | `.cursor-glow` | هالهٔ دنبال‌کنندهٔ ماوس |
| ۳۵-۳۹ | header + لوگو | هدر چسبان ۵۶px؛ لوگوی گرادیانی با SVG قلم/شعله (۱۰۱) و «LAZARUS» (۱۰۲) — بدون nav-typing |
| ۴۱-۵۴ | `.main-layout`، `.login-left` + fSR، `.feature-card/-eyebrow/-title/-desc` + fU، `.feature-pills/.pill*` | ستون چپ با انیمیشن از چپ؛ زنجیرهٔ ورود ۰.۵-۰.۸ ثانیه |
| ۵۶-۶۱ | `.login-right` + fSL + `.login-header` | ستون فرم ۴۲۰px با ورود از راست؛ h2/p با تأخیر ۰.۶/۰.۷ |
| ۶۳-۷۴ | `.login-form/.form-group(+delays)/.form-label(.req)/.input-wrap/.form-input(+focus)/.form-hint` | سیستم فرم؛ focus ring آبی؛ svg با focus-within بنفش |
| ۷۶-۷۷ | `.setup-section/.setup-section-title` | دو بخش‌بندی با تیتر نیلی و خط زیرین |
| ۷۹-۸۰ | `.error-msg` | باکس خطای قرمز |
| ۸۲-۸۶ | `.submit-btn` + ripple/hover/active | دکمهٔ گرادیانی با ورود تأخیری ۱.۱s (بدون حالت disabled — برخلاف login) |
| ۸۸ | `@media(max-width:900px)` | حذف ستون چپ، فرم تمام-عرض |
| ۹۱-۹۶ | آغاز body + ۵ لایهٔ پس‌زمینه | canvas/`#particles`/grid/grain/`#cursorGlow` |
| ۹۸-۱۰۸ | header کامل | لوگو + لینک «Sign in» به `/admin/login` (۱۰۵ — hardcode؛ در حالت first-run به همین صفحه برمی‌گردد: app.py:776-777) |
| ۱۱۰-۱۲۲ | ستون چپ | eyebrow سبز «First Time Setup»، «Welcome to LAZARUS»، «…This only takes a moment.»، سه pill: «+ Free forever» / «* No credit card» / «# Self-hosted» |
| ۱۲۴-۱۲۸ | `.login-box/.login-header` | «Create your account» / «Set up admin credentials for LAZARUS.» |
| ۱۲۹-۱۳۴ | `{% if error %}` | رندر خطا (به بخش ۵) |
| ۱۳۵-۱۳۶ | فرم + CSRF مخفی | POST سنتی با توکن |
| ۱۳۷-۱۵۳ | بخش ۱: «Current credentials (from terminal)» | دو فیلد `gen_username` (۱۴۳) و `gen_password` (۱۵۰) با آیکون‌های کاربر/قفل |
| ۱۵۴-۱۷۱ | بخش ۲: «New credentials» | `new_username` (۱۶۰) و `new_password` (۱۶۷ با minlength=8) + hint «Minimum 8 characters» (۱۶۹) |
| ۱۷۲ | دکمهٔ «Create account» | submit |
| ۱۷۸-۱۸۰ | `<script>` دکوراتیو | ذرات + mousemove (به بخش ۵) |
| ۱۸۱-۱۸۳ | `</script></body></html>` | پایان سند |

## ۷) بازبینی سخت‌گیرانه

1. **پوشش تست صفر برای این مسیر/قالب (یافتهٔ مهم):** Grep در tests/ هیچ `client.get/post("/admin/setup")`ای پیدا نمی‌کند؛ تنها اشاره، کامنت docstring در test_web_security.py:58 است. جریان first-run (گیت is_first_run، اعتبارسنجی سه‌مرحله‌ای، complete_setup از طریق HTTP، رندر خطاها) هیچ گیت end-to-endای ندارد؛ تست‌ها فقط `complete_setup` را مستقیم روی Config صدا می‌زنند (test_web.py:48، test_fast_mode_ui.py:46، test_config.py:58-60). ریسک: شکستن بی‌سروصدای گیت setup با refactorهای آینده.
2. **متغیر مردهٔ context — `success`:** روته در هر چهار نقطه `success=False` پاس می‌دهد (app.py:755/758/761/769) اما قالب هیچ `{{ success }}`ای ندارد (Grep در فایل: فقط error/csrf_token) — پارامتر بی‌مصرف که reader را به دنبال حالت موفقی می‌فرستد که وجود خارجی ندارد (موفقیت = redirect است).
3. **خطوط ۱۲ و ۱۳۲ — پیام خطای فارسی بدون fallback فونت فارسی و بدون bidi:** زنجیرهٔ فونت صفحه فقط `'Space Grotesk', sans-serif` است، ولی `{{ error }}` در runtime رشتهٔ فارسی می‌گیرد (app.py:755 «اطلاعات ورود اشتباه است»، ۷۵۹ «یوزرنیم حداقل ۲ کاراکتر»، ۷۶۲ «پسورد حداقل ۸ کاراکتر») → متن فارسی به Vazirmatn نمی‌رسد؛ `.error-msg` هم `dir="rtl"` ندارد. عین همان الگوی login.html (و خلاف ادعای تحلیل استاتیک پیشین که login/setup را «بدون متن عربی» می‌دانست).
4. **نبود rate-limit روی POST setup:** روتهٔ setup برخلاف login (app.py:781 `guard.is_limited`) هیچ `LoginGuard`/limiterای ندارد؛ `gen_password` را می‌توان در پنجرهٔ first-run بی‌نهایت brute-force کرد. پنجره کوتاه است (تا اپراتور setup را تمام کند) و مسیر فقط در `is_first_run` باز است، اما این تنها اندپوینتی است که دانستن دو رشتهٔ چاپ‌شده در ترمینال را به کل پنل تبدیل می‌کند — سخت‌سازی پیشنهادی: همان guard per-IP.
5. **خطوط ۱۵۰/۱۶۷ — `autocomplete="off"` روی فیلدهای پسورد:** برای `gen_password` عمدی و قابل‌دفاع است (رمز یک‌بارمصرف)، اما برای `new_password` دائمی، استاندارد امروزی `autocomplete="new-password"` است تا Password Managerها بتوانند پیشنهاد دهند؛ `off` هم مدیریت‌گرها را می‌بندد هم اعتبارنامهٔ دائمی را در معرض اشتباه تایپی بی‌کمک می‌گذارد.
6. **خط ۶۵ — دو قاعدهٔ مرده:** `.form-group:nth-child(5)` و `(6)` هرگز match نمی‌شوند (هر `setup-section` فقط ۲ form-group دارد)؛ باقی‌ماندهٔ نسخه‌ای با فیلدهای بیشتر.
7. **خطوط ۱۱۷-۱۱۹ — بازاریابی سبک:** «Free forever»/«No credit card» وعده‌های تجاری‌اند؛ خطرناک‌تر از C1 (login.html) نیست چون با ماهیت self-hosted/متن‌باز سازگارند، اما در خانوادهٔ «ادعای بدون گیت» قرار می‌گیرند.
8. **دسترس‌پذیری:** لیبل‌ها بدون `for` (۱۴۰/۱۴۷/۱۵۷/۱۶۴)؛ خطاها بدون `aria-live`/`role="alert"` (۱۳۰)؛ ذرات/بلاب‌ها بدون `aria-hidden`؛ انیمیشن‌های ورود بدون `prefers-reduced-motion`.
9. **امنیت — مثبت‌ها:** CSRF روی POST عمومی (app.py:562) که تست سیاستش در test_web_security.py:57-59 به login گره خورده نه setup؛ redirect بعد از موفقیت (نه رندر قالب با سشن تازه)؛ password به‌صورت hash ذخیره می‌شود (config.py). **ریسک فعال جز بند ۴ یافت نشد.**
10. **TODO/نامشخص:** یافت نشد.

## ۸) اتصال‌ها

**رندرکننده:** فقط `app.py:742-769` — روتهٔ `GET/POST /admin/setup` (`setup`): GET با `error=None, success=False`؛ سه مسیر خطا با پیام‌های فارسی + `success=False`؛ ریدایرکت‌های متقابل با login (app.py:746 و 776-777).

**چه چیزی را مصرف می‌کند:** `/static/fonts/fonts.css` (خط ۸)؛ context processorهای `csrf_token` (app.py:666-670)؛ سمت سرور `Config.login`/`complete_setup`/`save` (config.py) و پرچم `is_first_run` (config.py:105/152/158-162)؛ اعتبارنامهٔ `usr_…` تولیدی config.py:85-86 که `__main__` چاپ می‌کند.

**تست‌های متصل (Grep در tests/):**
- مستقیم HTTP: **هیچ** — هیچ تستی `/admin/setup` را نمی‌زند (تنها اشارهٔ متنی: test_web_security.py:58).
- غیرمستقیم: `tests/test_web.py:48` و `tests/test_fast_mode_ui.py:46` — fixtureها به‌جای فرم، مستقیم `cfg.complete_setup("ali","testpass123")` می‌زنند (یعنی قرارداد «بعد از setup ادمین لاگین است» فقط در لایهٔ config پوشش دارد).
- `tests/test_config.py:16/58-60/108` و `tests/test_migration.py:23-69` — چرخهٔ `is_first_run` و رفع فریز را در لایهٔ config قفل می‌کنند (قراردادی که این قالب نمایشگر آن است).
- `tests/test_web_security.py:57-59` — سیاست «POST عمومی بدون CSRF رد می‌شود» روی خانوادهٔ login/setup (کامنت ۵۸) هرچند خود request را به login می‌زند.
- `tests/test_fonts.py:24-31` — سیاست فونت self-hosted صفحات بیرون-از-پنل (خانواده‌ای که این قالب هم با خط ۸ عضو آن است).
