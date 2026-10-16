# مستند کامل فایل `src/lazarus/web/static/fonts/fonts.css`

> تولیدشده در بازبینی عمیق ۴-عاملی LAZARUS · commit 00c699e · tag v5.13.3 · 2026-10-16

## ۱) شناسنامه

| ویژگی | مقدار |
|---|---|
| مسیر | `src/lazarus/web/static/fonts/fonts.css` |
| تعداد خطوط واقعی | 36 خط (خروجی `wc -l`: 36؛ Read نیز 36 خط محتوایی نشان داد) |
| نوع فایل | CSS — استایل‌شیت صرفاً شامل ۳ بلوک `@font-face` + یک کامنت بلوکی سربار |
| جایگاه در پکیج | دارایی (asset) لایهٔ وب؛ تنها استایل‌شیت فونتِ کل UI؛ هم‌پوشه با `README.md` و ۳ فایل باینری فونت در `src/lazarus/web/static/fonts/` |
| نقش یک‌خطی | رجیسترکردن سه خانوادهٔ فونت خودمیزبان (Space Grotesk، Vazirmatn، JetBrains Mono) به‌صورت variable font — جایگزین استایل‌شیت ریموت fonts.googleapis.com به نفع حریم خصوصی (T5.8) |

## ۲) جایگاه در معماری

این فایل در عمق دارایی‌های لایهٔ وب می‌نشیند و توسط Flask به‌عنوان فایل استاتیک از مسیر `/static/fonts/fonts.css` سرو می‌شود (تست `tests/test_fonts.py:31–35` همین URL را می‌گیرد و 200 را صرف می‌کند). سه قالب `base.html:10`، `login.html:8` و `setup.html:8` آن را با `<link rel="stylesheet" href="/static/fonts/fonts.css">` به صفحات وصل می‌کنند و چون صفحات دیگر قالب‌ها از `base.html` ارث می‌برند، عملاً هر صفحهٔ UI اپراتور این فایل را می‌گیرد. مالکیت آن: تعریفِ نام خانواده‌های فونت + بازهٔ وزنی هر خانواده + فایل باینری متناظر؛ یعنی «لایهٔ رجیستری تایپوگرافی» پروژه، به‌طوری که قالب‌ها فقط با `font-family: 'Space Grotesk', 'Vazirmatn', sans-serif` (مثلاً `base.html:29,103,114`) یا `'JetBrains Mono', monospace` (مثلاً `login.html:38`، `api_settings.html:44`) از آن مصرف می‌کنند. در پایپ‌لاین LAZARUS (chat → Proposal → Blueprint → ISA → ASM → executor → وب‌سایت) این فایل در نقطهٔ «وب‌سایت/پوستهٔ UI» می‌ایستد و هیچ ربطی به موتور/ماژول‌ها ندارد. تصمیم تاریخی آن (T5.8، Issue #17): حذف درخواستِ زمان‌بار از fonts.googleapis.com که IP بازدیدکننده و هر بازدید صفحه را به شخص ثالث می‌سپرد — مغایر وعدهٔ محصول «کلیدها و محتوای تو هرگز از دستگاه خارج نمی‌شوند».

## ۳) وابستگی‌ها

فایل CSS است؛ import ندارد. ارجاع‌های مفهومی و منابعی آن:

| ارجاع‌شده | از کجا | دقیقاً برای چه |
|---|---|---|
| `SpaceGrotesk-Variable.ttf` | URL نسبی، هم‌پوشه در همین پوشه (`static/fonts/`) — خط ۱۹ | فایل فونتِ خانوادهٔ Space Grotesk؛ در `src: url(...) format('truetype-variations')` |
| `Vazirmatn-Variable.ttf` | URL نسبی، هم‌پوشه — خط ۲۷ | فایل فونتِ خانوادهٔ Vazirmatn |
| `JetBrainsMono-Variable.woff2` | URL نسبی، هم‌پوشه — خط ۳۵ | فایل فونتِ خانوادهٔ JetBrains Mono |
| `T5.8` | برچسب تسک پروژه (خط ۲) | شمارهٔ تسک حذف فونت ریموت؛ در `README.md` همین پوشه و `tests/test_fonts.py:2` (با Issue #17) نیز آمده |
| `fonts.googleapis.com` | سرویس ریموت سابق (خط ۳، منفی) | توضیحِ چیستی جایگزینی و انگیزهٔ حریم خصوصی |
| `README.md` | هم‌پوشه (خط ۱۲) | ارجاع برای provenance و لینک‌های لایسنس |
| `font-display: swap` / `format('truetype-variations')` / `format('woff2-variations')` | سینتکس CSS Fonts 4 / متقاطع مرورگرها | تعیین رفتار نمایش و اعلام فرمت متغیر به مرورگر |

## ۴) ثابت‌ها و متغیرهای سطح ماژول

CSS سطح ماژول ندارد؛ معادل آن سه بلوک `@font-face` است که «ثابت‌های رجیستری» فونت پروژه‌اند — هر descriptor بدون استثنا:

### بلوک ۱: `@font-face` فضا — `Space Grotesk` (خطوط 14–20)

| نام (descriptor) | نوع | مقدار/پیش‌فرض | نقش و اثر |
|---|---|---|---|
| `font-family` | رشته | `'Space Grotesk'` | نامی که قالب‌ها در `font-family` می‌آورند (base.html:29,103,114؛ login.html:12,74,88؛ setup.html:12,70,82؛ settings.html:22,26؛ api_settings.html:21,27؛ chat.html:27,96,136) |
| `font-style` | کلمهٔ کلیدی | `normal` | فقط نماکِ ایتالیک را تعریف نمی‌کند؛ درخواست italic به مرورگر synthetic-italic می‌سازد (فایل متغیر فقط normal دارد) |
| `font-weight` | بازهٔ عددی | `300 700` | بازهٔ وزن‌هایی که این نما پوشش می‌دهد (سینتکس فاصله‌گذاری = variable font)؛ وزن‌های >700 در این خانواده نزدیک‌ترین نما (700) را می‌گیرند و ممکن است synthetic-bold شوند |
| `font-display` | کلمهٔ کلیدی | `swap` | دورهٔ بلاک ~0ms و swap: متن بلافاصله با فونت پشتیبان رندر و بعد از بار فونت عوض می‌شود — بدون FOIT |
| `src` | url + format | `url('SpaceGrotesk-Variable.ttf') format('truetype-variations')` | URL نسبی نسبت به خود CSS → `/static/fonts/SpaceGrotesk-Variable.ttf`؛ فرمت اعلام‌شدهٔ variable TrueType |

### بلوک ۲: `@font-face` — `Vazirmatn` (خطوط 22–28)

| نام (descriptor) | نوع | مقدار/پیش‌فرض | نقش و اثر |
|---|---|---|---|
| `font-family` | رشته | `'Vazirmatn'` | نام خانوادهٔ فارسی/عربی؛ به‌عنوان fallback دوم در `base.html:29,103,114` مصرف می‌شود — مرورگر فقط برای گلیف‌هایی که Space Grotesk ندارد (فارسی) فایل ۲۴۱ کیلوبایتی را می‌گیرد |
| `font-style` | کلمهٔ کلیدی | `normal` | همان بلوک ۱ |
| `font-weight` | بازهٔ عددی | `100 900` | عریض‌ترین بازهٔ سه خانواده؛ وزن ۹۰۰ فقط اینجا پوشش دارد |
| `font-display` | کلمهٔ کلیدی | `swap` | همان بلوک ۱ |
| `src` | url + format | `url('Vazirmatn-Variable.ttf') format('truetype-variations')` | فایل متغیر TrueType؛ URL نسبی → `/static/fonts/Vazirmatn-Variable.ttf` |

### بلوک ۳: `@font-face` — `JetBrains Mono` (خطوط 30–36)

| نام (descriptor) | نوع | مقدار/پیش‌فرض | نقش و اثر |
|---|---|---|---|
| `font-family` | رشته | `'JetBrains Mono'` | نام خانوادهٔ مونو؛ مصرف در typing indicator و آمار: `login.html:38` (`.nav-typing`)، `index.html:31`، `settings.html:43` (`.stat-num`)، `api_settings.html:44,45,47,104,105,107,108` |
| `font-style` | کلمهٔ کلیدی | `normal` | همان بلوک ۱ |
| `font-weight` | بازهٔ عددی | `100 800` | پوشش مونو از Thin تا ExtraBold؛ بازهٔ بالای 800 برای این خانواده ندارد |
| `font-display` | کلمهٔ کلیدی | `swap` | همان بلوک ۱ |
| `src` | url + format | `url('JetBrainsMono-Variable.woff2') format('woff2-variations')` | تنها فایل woff2 (فشرده‌تر از ttf)؛ URL نسبی → `/static/fonts/JetBrainsMono-Variable.woff2` |

### کامنت سربار (خطوط 1–13) — داده‌های مستندشدهٔ آن

| داده | مقدار | نقش |
|---|---|---|
| برچسب تسک | `T5.8` (خط ۲) | منش تصمیم خودمیزبانی |
| انگیزه | جایگزینی استایل‌شیت fonts.googleapis.com که IP و آمار بازدید را به شخص ثالث می‌داد (خط ۳–۵) | مستندسازی درون‌کدِ قاعدهٔ حریم خصوصی |
| لایسنس | هر سه زیر SIL OFL 1.1 (خط ۷) | مجوز توزیع باینری‌ها |
| ادعای پوشش وزنی | «هر وزنی که UI می‌خواهد (300..900)» (خط ۸) | توجیه یک‌فایل‌به‌ازای‌هرخانواده — با descriptorهای واقعی ناسازگاری ظریف دارد (بخش ۷) |
| نقش سه خانواده | Space Grotesk: فونت لاتینِ UI و فونت اصلی طراحی؛ Vazirmatn: فونت فارسی/عربی و اولین fallback متن RTL؛ JetBrains Mono: مونو برای typing indicator و آمار (خطوط ۹–۱۱) | قرارداد مصرف برای قالب‌های آینده |

## ۵) کلاس‌ها و توابع

یافت نشد — CSS هیچ کلاس/تابع/متدی ندارد. فقط دو نوع بلوک سینتکسی وجود دارد: کامنت بلوکی `/* ... */` (خط ۱–۱۳) و سه قانون at-rule یعنی `@font-face` (خطوط ۱۴–۲۰، ۲۲–۲۸، ۳۰–۳۶) که هر یک «ورودی» آن جدول descriptorها در بخش ۴ و «خروجی» آن ثبت یک خانوادهٔ فونت در حافظهٔ مرورگر است. هیچ قانونی با سلکتور معمولی، متغیر CSS (`--var`)، `@media` یا `@import` در فایل نیست (فایل ۳۶ خطی را خط‌به‌خط در بخش ۶ پوشش داده‌ایم).

## ۶) پوشش ترتیبی فایل

| خطوط | چه چیزی هست | چرا لازم است |
|---|---|---|
| 1 | شروع کامنت بلوکی `/*` | مستندسازی درون‌فایل |
| 2–3 | «فونت‌های خودمیزبان (T5.8). این سه فایل جایگزین استایل‌شیت fonts.googleapis.com شدند که صفحات قبلاً در زمان درخواست می‌کشیدند» | ثبت منش تاریخی؛ ممنوعیت ضمنی بازگشت به ریموت |
| 3–5 | «درخواستی که IP هر بازدیدکننده و هر بازدید صفحه را به شخص ثالث می‌داد — در اپی که pitch حریم خصوصی‌اش "کلیدها و محتوایت هرگز از دستگاه خارج نمی‌شود" است» | انگیزهٔ اصلی: سازگاری وعدهٔ محصول با رفتار شبکهٔ واقعی |
| 6 | خط خالی کامنت | قالب‌بندی |
| 7 | «هر سه فونت متغیرند زیر SIL OFL 1.1، پس یک فایل به‌ازای هر خانواده» | توضیح طراحی: TTF/woff2 متغیر = تمام وزن‌ها در یک فایل |
| 8 | «هر وزنی که UI می‌خواهد (300..900) را پوشش می‌دهد» | ادعای پوشش وزنی (بخش ۷: با بازهٔ واقعی Space Grotesk نمی‌خواند) |
| 9 | `Space Grotesk -- latin UI face, the original design font` | نقش خانوادهٔ ۱ |
| 10 | `Vazirmatn -- Persian/Arabic face, the first fallback for RTL text` | نقش خانوادهٔ ۲؛ قرارداد fallback RTL |
| 11 | `JetBrains Mono -- monospace, used by the typing indicator and stats` | نقش خانوادهٔ ۳ |
| 12 | `See README.md in this directory for provenance and license links.` | هدایت خواننده به شناسنامهٔ منشأ/لایسنس |
| 13 | پایان کامنت `*/` | — |
| 14–15 | `@font-face {` + `font-family: 'Space Grotesk';` | آغاز ثبت خانوادهٔ ۱ |
| 16–17 | `font-style: normal;` + `font-weight: 300 700;` | نماکِ normal؛ بازهٔ وزن متغیر ۳۰۰ تا ۷۰۰ |
| 18 | `font-display: swap;` | جلوگیری از FOIT؛ رندر فوری با فونت پشتیبان |
| 19 | `src: url('SpaceGrotesk-Variable.ttf') format('truetype-variations');` | بارگذار فایل ۱۳۶,۶۷۶ بایتی از همین پوشه با فرمت متغیر TrueType |
| 20–21 | `}` + خط خالی | پایان بلوک ۱ |
| 22–23 | `@font-face {` + `font-family: 'Vazirmatn';` | آغاز ثبت خانوادهٔ ۲ |
| 24–25 | `font-style: normal;` + `font-weight: 100 900;` | بازهٔ وزن ۱۰۰ تا ۹۰۰ (عریض‌ترین) |
| 26 | `font-display: swap;` | همان |
| 27 | `src: url('Vazirmatn-Variable.ttf') format('truetype-variations');` | بارگذار فایل ۲۴۱,۳۲۸ بایتی |
| 28–29 | `}` + خط خالی | پایان بلوک ۲ |
| 30–31 | `@font-face {` + `font-family: 'JetBrains Mono';` | آغاز ثبت خانوادهٔ ۳ |
| 32–33 | `font-style: normal;` + `font-weight: 100 800;` | بازهٔ وزن ۱۰۰ تا ۸۰۰ |
| 34 | `font-display: swap;` | همان |
| 35 | `src: url('JetBrainsMono-Variable.woff2') format('woff2-variations');` | بارگذار فایل ۱۱۳,۶۷۲ بایتی woff2 |
| 36 | `}` | پایان بلوک ۳ و فایل (newline انتهایی دارد؛ `wc -l` = 36) |

## ۷) بازبینی سخت‌گیرانه

1. **ناسازگاری کامنت با descriptor (fonts.css:8 در برابر :17 و :33)**: کامنت ادعا می‌کند بازهٔ «300..900» پوشش داده می‌شود، اما Space Grotesk فقط `300 700` است و JetBrains Mono ‏`100 800`؛ فقط Vazirmatn واقعاً `100 900` است. امروز (Grep: هیچ `font-weight: 800|900` در قالب‌ها) بی‌ضرر، ولی اگر UI وزن 900 Space Grotesk بخواهد، مرورگر از synthetic-bold استفاده می‌کند و ظاهر خراب می‌شود. کامنت باید «300..700 برای Space Grotesk» می‌گفت.
2. **قرارداد fallback فارسی فقط در base.html برقرار است (fonts.css:10 در برابر قالب‌ها)**: کامنت Vazirmatn را «اولین fallback متن RTL» می‌نامد، اما فقط `base.html:29,103,114` زنجیرهٔ `'Space Grotesk', 'Vazirmatn', sans-serif` را دارد؛ `login.html:12`، `setup.html:12`، `settings.html:22`، `chat.html:27,96,136` و غیره فقط `'Space Grotesk', sans-serif` می‌آورند. امروز قالب‌های بدون زنجیرهٔ کامل هیچ متنی با خط عربی ندارند (Grep `[\p{Arabic}]`: فقط `chat.html` و `user.html` — و chat زنجیرهٔ خود را دارد)، پس فعلاً بی‌خطر است؛ اما افزودن یک رشتهٔ فارسی به این قالب‌ها بی‌سروصدا به فونت sans-serif عمومی می‌افتد و گیت تستی هم زنجیره را نمی‌سنجد (test_fonts.py فقط میزبان ریموت را چک می‌کند). بدهی قراردادی.
3. **سینتکس قدیمیِ `format('truetype-variations')` / `format('woff2-variations')` (خطوط ۱۹، ۲۷، ۳۵)**: این رشته‌ها نسخهٔ legacy سینتکس CSS Fonts 4 هستند؛ نگارش استاندارد جدید `format('ttf') tech('variations')` / `format('woff2') tech('variations')` است. مرورگرهای فعلی هر سه موتور اصلی رشتهٔ legacy را می‌پذیرند، پس کار می‌کند، اما مرورگرهای خیلی قدیمیِ فقط-legacy (بدون پشتیبانی variable) هم می‌پذیرند و بعد فایل متغیر را رندر نمی‌کنند. ریسک کم و پذیرفتنی؛ فقط نکتهٔ نگهداشت.
4. **نبود `unicode-range` (کل فایل)**: هیچ descriptor محدودهٔ یونیکدی تعریف نشده. پیامد عملی مثبت: مرورگر فونت را فقط وقتی می‌گیرد که خانواده واقعاً برای رندر گلیفی انتخاب شود (در base.html چون Vazirmatn دومین fallback است، فایل ۲۴۱KB فقط برای متن فارسی گرفته می‌شود). پیامد منفی: هیچ راه کنترلی برای دانلود نشدنِ زیرمجموعه‌ای نیست و کل فایل متغیر (تا ۲۴۱,۳۲۸ بایت) در نخستین نیاز فارسی دانلود می‌شود. انتخاب طراحی قابل‌دفاع، فقط هزینهٔ انتقال.
5. **کش استاتیک Flask**: `tests/test_fonts.py:31–43` سروِس از مسیر `/static/fonts/…` را 200 می‌سنجد؛ هدرهای کش تابع پیش‌فرض Flask (`SEND_FILE_MAX_AGE_DEFAULT`) خواهد بود و در این فایل کنترل نشده. «نامشخص» در حد تنظیمات app؛ فایل خودش کاری با کش ندارد.
6. **کد مرده / TODO / ریسک امنیتی**: یافت نشد — فایل هیچ URL ریموتی ندارد (تست `test_fonts.py:35` همین را قفل می‌کند: `not re.search(r"https?://", css)`) و هیچ سلکتور بدون استفاده هم ندارد چون اصلاً سلکتور ندارد.

## ۸) اتصال‌ها

**چه کسانی این فایل را مصرف می‌کنند (Grep در src/ و tests/):**

| مصرف‌کننده | محل دقیق | نحوهٔ مصرف |
|---|---|---|
| `src/lazarus/web/templates/base.html` | خط 10: `<link rel="stylesheet" href="/static/fonts/fonts.css">` | بارگذاری در تمام صفحاتی که base را extend می‌کنند |
| `src/lazarus/web/templates/login.html` | خط 8 | بارگذاری در صفحهٔ ورود |
| `src/lazarus/web/templates/setup.html` | خط 8 | بارگذاری در صفحهٔ راه‌اندازی |
| `tests/test_fonts.py` | خط 25 (تست ۱: حضور لینک در `/admin/login`) و خط 31 (تست ۲: GET مستقیم استایل‌شیت) | گیت‌های «استایل‌شیت محلی سرو می‌شود»، «دقیقاً ۳ @font-face»، «هیچ http(s) داخل CSS» |
| `src/lazarus/web/static/fonts/README.md` | خط 13 | ارجاع متنی: «fonts.css تنها فایل ارجاع‌دهنده است» |

**این فایل به چه چیزهایی ارجاع می‌دهد:** `SpaceGrotesk-Variable.ttf` (خط ۱۹)، `Vazirmatn-Variable.ttf` (خط ۲۷)، `JetBrainsMono-Variable.woff2` (خط ۳۵) — هر سه هم‌پوشه، سروشونده از `/static/fonts/` توسط Flask static (تست `tests/test_fonts.py:38–44` هر سه را می‌گیرد و 200 + حجم >۵۰,۰۰۰ بایت می‌سنجد).

**حلقهٔ کامل مصرف خانواده‌های فونت در قالب‌ها (برای دید معماری):** `'Space Grotesk'` در base.html:29,103,114؛ login.html:12,74,88؛ setup.html:12,70,82؛ settings.html:22,26؛ api_settings.html:21,27؛ chat.html:27,96,136. `'JetBrains Mono'` در login.html:38؛ index.html:31؛ settings.html:43؛ api_settings.html:44,45,47,104,105,107,108. `'Vazirmatn'` فقط در base.html:29,103,114. باندل فایل‌ها در wheel: `pyproject.toml:38,45` (`[tool.setuptools.package-data]` → `"web/static/fonts/*"`) — بدون این، ویلد نصب‌شده 404 می‌داد (همان‌طور که docstring تست `test_fonts.py:39–40` می‌گوید).
