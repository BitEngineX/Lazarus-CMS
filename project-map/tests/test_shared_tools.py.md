# مستند کامل فایل `tests/test_shared_tools.py`

> تولیدشده در بازبینی عمیق ۴-عاملی LAZARUS · commit 00c699e · tag v5.13.3 · 2026-10-16

## ۱) شناسنامه

| ویژگی | مقدار |
|---|---|
| مسیر | `tests/test_shared_tools.py` |
| تعداد خطوط واقعی | ۷۵ (wc -l راستی‌آزمایی شد) |
| نوع فایل | Python — ماژول تست pytest با دو نوع گیت: رفتاری (atomic_write/contains/utf8_console) و ساختاری-روی-سورس (`inspect.getsource`) |
| جایگاه در پکیج | suite تست `tests/`؛ نگهبان قواعد T7.x (یکپارچه‌سازی ابزار مشترک موتور در `engine/lib.py` و `engine/profiles.py`) |
| نقش یک‌خطی | سه عادت بد تاریخی را قفل می‌کند (docstring خطوط ۴–۱۳): import کردن privateهای ماژول همسایه، بازنویسی literalهای فایل‌های محافظت‌شده در چند ماژول، و اعلام دستی ترتیب بخش‌های ISA در runner. |

## ۲) جایگاه در معماری

این فایل گیت «یک منبع بودن» برای ابزارهای مشترک موتور است و نه چیزی را اجرا می‌کند نه خروجی می‌دهد؛ فقط by pytest جمع می‌شود. قراردادهایش سه‌لایه‌اند: (۱) **ابزارهای عمومی در `lib`** — `atomic_write`، `contains`، `PLACEHOLDERS`، `utf8_console` باید واقعاً کار کنند و ماژول‌های همسایه (`blueprint_engine`، `compiler_engine`، `proposal_engine`، `editor`) دیگر نام‌های privateشان (`_atomic_write`، `_contains`، `_PLACEHOLDERS`) را bind نکرده باشند؛ (۲) **فایل‌های محافظت‌شده یک‌بار در `profiles`** — `repair.PROTECTED_FILES` باید همان شیء `profiles.PROTECTED_FILES` باشد (هویت، نه کپی) و literal‌هایی مثل `frontend/src/styles/tokens.css` و `serve.py` از سورس ماژول‌ها پاک شده باشند؛ (۳) **ترتیب بخش‌ها فقط در `isa.SECTIONS`** — `compiler_runner` نباید `order` را دستی دوباره اعلام کرده باشد. این فایل هم‌خانوادهٔ `test_gate_vocabulary.py` است (تست `:42` تک‌منبع بودن `PLACEHOLDERS` همان پیام T7 را دارد) و دو تست ساختاری‌اش با `inspect.getsource` سورس واقعی ماژول‌ها را جارو می‌کنند — یعنی «تست روی متن کد»، نه فقط رفتار آن.

## ۳) وابستگی‌ها

| واردشده | از کجا | دقیقاً برای چه |
|---|---|---|
| `inspect` (خط ۱۶) | stdlib | `inspect.getsource` برای جاروی سورس `repair` (خط ۶۳) و `compiler_runner` (خط ۷۰) در تست‌های ساختاری |
| `blueprint_engine as be` (خط ۱۸) | `src/lazarus/engine/blueprint_engine.py` | probe نبودِ `_atomic_write`/`_PLACEHOLDERS`/`_contains` (۵۰–۵۴) و هویت `be.PLACEHOLDERS is lib.PLACEHOLDERS` (خط ۴۵) |
| `compiler_engine as ce` (خط ۱۹) | `src/lazarus/engine/compiler_engine.py` | probe نبودِ `_atomic_write`/`_PLACEHOLDERS` (خط ۵۰–۵۲) |
| `compiler_runner` (خط ۲۰) | `src/lazarus/engine/compiler_runner.py` | `inspect.getsource(compiler_runner)` برای نبودِ `order = ["bootstrap"` (خط ۷۰) |
| `editor as editor_module` (خط ۲۱) | `src/lazarus/engine/editor.py` | probe نبودِ `_atomic_write`/`_PLACEHOLDERS` (خط ۵۰–۵۲)؛ نام مستعار برای پرهیز از تداخل نام |
| `isa` (خط ۲۲) | `src/lazarus/engine/isa.py` | `isa.SECTIONS == (...)` (خطوط ۶۸–۶۹) |
| `lib` (خط ۲۳) | `src/lazarus/engine/lib.py` | سیستم‌تحت‌آزمون اصلی: `atomic_write` (۳۰)، `contains` (۳۸–۳۹)، `PLACEHOLDERS` (۳۹، ۴۴–۴۶)، `utf8_console` (۷۴–۷۵) |
| `profiles` (خط ۲۴) | `src/lazarus/engine/profiles.py` | `profiles.PROTECTED_FILES` (۶۰) و `profiles.LAUNCHER_FILE` (۶۱) |
| `proposal_engine as pe` (خط ۲۵) | `src/lazarus/engine/proposal_engine.py` | هویت `pe.PLACEHOLDERS is lib.PLACEHOLDERS` (خط ۴۴) و probe نبودِ privateها (۵۰–۵۴) |
| `from lazarus.modules import repair, runtime` (خط ۵۸ — **import داخل تابع**) | `src/lazarus/modules/{repair,runtime}.py` | فقط در `test_the_protected_set_is_declared_once`: هویت `repair.PROTECTED_FILES`، مقدار `runtime.SERVE_FILE`، و جاروی سورس repair |
| `import json` (خط ۳۲ — **import داخل تابع**) | stdlib | فقط در تست ۱ برای پارس فایل نوشته‌شده |

## ۴) ثابت‌ها و متغیرهای سطح ماژول

| نام | نوع | مقدار/پیش‌فرض | نقش و اثر |
|---|---|---|---|
| — (docstring خطوط ۱–۱۴) | str | سند سه‌عادتِ قفل‌شده | تنها محتوای سطح ماژول؛ سه بولت: privateهای بین‌ماژولی، literalهای تکراری فایل‌های محافظت‌شده («serve.py»/tokens/contract)، اعلام دستی ترتیب ISA |

ثابت/متغیر سطح ماژول دیگری وجود ندارد؛ رشته‌های انتظاری (‏`"serve.py"`، `"frontend/src/styles/tokens.css"`، `order = ["bootstrap"`) literal درون تست‌ها هستند.

## ۵) کلاس‌ها و توابع

کلاس و helper وجود ندارد؛ ۷ تابع تست.

### جدول ۷ تست — «نام | سناریو | گام‌ها | assertهای کلیدی | قرارداد قفل‌شده»

| # | نام (خطوط) | سناریو | گام‌ها | assertهای کلیدی | چه قراردادی قفل می‌شود |
|---|---|---|---|---|---|
| ۱ | `test_atomic_write_lands_the_file_and_leaves_no_tmp` (۲۸–۳۴) | نوشتن اتمیک روی مسیر تودرتوی تازه | (۱) `target = tmp_path/"deep"/"nested"/"file.json"`؛ (۲) `lib.atomic_write(str(target), '{"ok": true}')` — با مسیر str نه Path؛ (۳) `import json` محلی و پارس فایل؛ (۴) فهرست‌کردن محتوای پوشهٔ والد | `json.loads(...) == {"ok": True}`؛ `[p.name for p in target.parent.iterdir()] == ["file.json"]` | `atomic_write`: (الف) پوشه‌های والد را خودش می‌سازد (وگرنه FileNotFoundError)، (ب) رشتهٔ JSON را صحیح می‌نویسد، (ج) پس از rename هیچ فایل `.tmp` پسماندی در پوشه نمی‌ماند — قرارداد الگوی tmp+rename |
| ۲ | `test_contains_finds_the_needle_case_insensitively` (۳۷–۳۹) | جستجوی زیررشته‌ای بی‌حساس به بزرگی حرف | دو فراخوانی: `lib.contains("No E-Commerce here", ["e-commerce"])` و `lib.contains("clean answer", lib.PLACEHOLDERS)` | خروجی اول `== "e-commerce"` (سوزنِ یافت‌شده را برمی‌گرداند، نه bool)؛ خروجی دوم `is None` | `contains`: تطبیق case-insensitive روی لیست سوزن‌ها؛ عدم تطابق → `None` (نه False/exception)؛ `PLACEHOLDERS` لیستی از سوزن‌های ممنوعه است |
| ۳ | `test_the_gate_vocabulary_lives_in_one_place` (۴۲–۴۶؛ docstring داخلی: «proposal_engine and blueprint_engine must share one PLACEHOLDERS») | تک‌منبع بودن جدول placeholder | دو مقایسهٔ هویتی `is` بین `pe.PLACEHOLDERS`/`be.PLACEHOLDERS` و `lib.PLACEHOLDERS`؛ سپس جستجوی واژهٔ فارسی `"\u0644\u0637\u0641\u0627"` («لطفا») در جدول | `pe.PLACEHOLDERS is lib.PLACEHOLDERS`؛ `be.PLACEHOLDERS is lib.PLACEHOLDERS`؛ `any("لطفا" in p for p in lib.PLACEHOLDERS)` | re-export واقعی، نه کپی: هر دو موتور باید دقیقاً همان شیء lib را ببینند (تغییر آینده در یکجا دیده می‌شود)؛ نمونهٔ فارسی «لطفا» باید در جدول بماند (گرفتار جایگزینی کل محتوا نشود) |
| ۴ | `test_no_module_binds_another_modules_privates` (۴۹–۵۴) | نبودِ privateهای قرضی در ماژول‌ها | حلقهٔ `hasattr` روی `(be, ce, pe, editor_module)` برای `_atomic_write` و `_PLACEHOLDERS`؛ حلقهٔ دوم روی `(be, pe)` برای `_contains` | `not hasattr(module, "_atomic_write")`؛ `not hasattr(module, "_PLACEHOLDERS")`؛ `not hasattr(module, "_contains")` — هر خطا با `module.__name__` گزارش می‌شود | عادت ۱ docstring: ابزارها فقط عمومی از `lib`؛ هیچ ماژول موتوری دیگر نام private دیگری را bind نکرده (اسم‌ها دقیقاً همین سه‌تا پایش می‌شوند) |
| ۵ | `test_the_protected_set_is_declared_once` (۵۷–۶۴) | تک‌اعلام فایل‌های محافظت‌شده | (۱) import محلی `repair`/`runtime`؛ (۲) هویت `repair.PROTECTED_FILES is profiles.PROTECTED_FILES`؛ (۳) زنجیرهٔ برابری `runtime.SERVE_FILE == profiles.LAUNCHER_FILE == "serve.py"`؛ (۴) `inspect.getsource(repair)` و نبودِ literal `"frontend/src/styles/tokens.css"` | هر سه assert فوق | عادت ۲: فهرست محافظت‌شده فقط در `profiles` تعریف و re-export می‌شود (هویت شیء، نه کپی)؛ نام لانچر `serve.py` در هر دو لایه یکی است؛ repair هیچ literal محافظت‌شده‌ای در متن سورسش ندارد (حتی در کامنت) |
| ۶ | `test_the_runner_section_order_follows_the_isa` (۶۷–۷۰) | ترتیب بخش‌ها فقط از ISA | (۱) `isa.SECTIONS == ("bootstrap","data","backend","frontend","admin","release")`؛ (۲) `'order = ["bootstrap"' not in inspect.getsource(compiler_runner)` | هر دو assert | عادت ۳ (T7.3): runner ترتیب را از `isa.SECTIONS` می‌خواند؛ اعلام دستی با آن الگوی literal ممنوع؛ مقدار دقیق ۶-بخشی ISA پین است |
| ۷ | `test_utf8_console_is_safe_to_call_twice` (۷۳–۷۵) | فراخوانی دوبارهٔ `utf8_console` | دو بار پشت‌سرهم `lib.utf8_console()` | بدون assert مقداری — «raise ندهد» ضمنی است | `utf8_console` idempotent است (دوباره‌پیکربندی کنسول نباید خطا بدهد) — قرارداد کمینه |

## ۶) پوشش ترتیبی فایل

| خطوط | چه چیزی هست | چرا لازم است |
|---|---|---|
| ۱–۱۴ | docstring چندبخشی | سند سه عادت قفل‌شده با نام نمادهای تاریخی (`_atomic_write`، `_contains`، `_PLACEHOLDERS`) — تنها جای توضیح «چرا این تست‌ها» |
| ۱۵ | خالی | قالب‌بندی |
| ۱۶ | `import inspect` | ابزار دو تست ساختاری (۵ و ۶) |
| ۱۷ | خالی | قالب‌بندی |
| ۱۸–۲۵ | هشت import موتور با alias (be/ce/editor_module/pe) | پوشش کامل ماژول‌هایی که روزی private قرض می‌گرفتند |
| ۲۶–۲۷ | خالی | قالب‌بندی |
| ۲۸–۳۴ | تست ۱: atomic_write رفتاری | تنها تست فایل‌سیستی فایل؛ قرارداد والد+بدون tmp |
| ۳۵–۳۶ | خالی | قالب‌بندی |
| ۳۷–۳۹ | تست ۲: contains | قرارداد امضای بازگشت سوزن/None |
| ۴۰–۴۱ | خالی | قالب‌بندی |
| ۴۲–۴۶ | تست ۳: تک‌منبعی PLACEHOLDERS | هویت + پین محتوای فارسی «لطفا» |
| ۴۷–۴۸ | خالی | قالب‌بندی |
| ۴۹–۵۴ | تست ۴: ممنوعیت private قرضی | نگهبان سورس‌سطح‌به‌عنوان (hasattr) |
| ۵۵–۵۶ | خالی | قالب‌بندی |
| ۵۷–۶۴ | تست ۵: تک‌اعلام PROTECTED_FILES/serve.py | هویت + زنجیرهٔ برابری + جاروی سورس repair |
| ۶۵–۶۶ | خالی | قالب‌بندی |
| ۶۷–۷۰ | تست ۶: ترتیب ISA ↔ runner | پین مقدار SECTIONS + ممنوعیت اعلام دستی |
| ۷۱–۷۲ | خالی | قالب‌بندی |
| ۷۳–۷۵ | تست ۷: utf8_console دوبار | idempotency حداقلی |

پوشش ۱ تا ۷۵ بدون شکاف؛ فایل در خط ۷۵ (`lib.utf8_console()`) پایان می‌یابد.

## ۷) بازبینی سخت‌گیرانه

1. **تست‌های ساختاری هیوریستیکِ الگو-محورند (خطوط ۶۳–۶۴ و ۷۰).** جاروی سورس فقط یک رشتهٔ دقیق را ممنوع می‌کند: `"frontend/src/styles/tokens.css"` و `'order = ["bootstrap"'`. اگر repair لیست محافظت‌شده را با الگوی دیگری (مثلاً آرایهٔ چندسطری یا متغیر واسط) دوباره بنویسد، یا runner ترتیب را با `order = ("bootstrap"` / متغیر دیگری دستی اعلام کند، هر دو تست سبز می‌مانند — نگهبان متن‌های دانه‌درشت است نه منطق.
2. **تست ۴ فقط سه نام مشخص را پایش می‌کند (خطوط ۴۹–۵۴).** قرض‌گرفتن private با نام جدید (مثلاً `_write_json` یا `_NEEDLES`) دیده نمی‌شود؛ این گیت مکمل linter نیست و ادعای عمومی docstring («nothing binds the private names») را فقط برای همان سه نام تاریخی اجرا می‌کند.
3. **تست ۷ هیچ assert صریحی ندارد (خطوط ۷۳–۷۵).** قرارداد «idempotent» فقط از «raise ندهد» استنتاج می‌شود؛ اگر `utf8_console` روزی وضعیت را بد کند ولی کرش نکند (مثلاً encoding را بازنویسی بی‌اثر کند)، تست سبز می‌ماند.
4. **تست ۱ قرارداد «ساخت والد» را ضمنی قفل می‌کند (خطوط ۲۹–۳۰).** مسیر `deep/nested/file.json` از قبل وجود ندارد؛ اگر پیاده‌سازی `atomic_write` والد را نسازد، تست با `FileNotFoundError` می‌میرد — این نیت مثبت است اما در docstring خود تست نام‌برده نشده و شکستش پیام گویا ندارد.
5. **تست ۳ محتوای جدول را با یک نمونه پین می‌کند (خط ۴۶).** فقط «لطفا» سنجیده می‌شود؛ حذف بقیهٔ placeholderهای فارسی/انگلیسی از جدول مشترک، این تست را سبز نگه می‌دارد (پوشش محتوایی حداقلی در برابر گیت هویتیِ قوی).
6. **پوشش نمادهای عمومی دیگر lib ناقص است:** `lib.ask_ai`، `Budget`، ابزارهای دیگر lib در این فایل نیامده‌اند (فایل‌های تست خودشان دارند) — فقط ابزارهای «مشترکِ بین‌ماژولی» اینجا گیت دارند؛ این دامنهٔ آگاهانه است اما از نام فایل برنمی‌آید. TODO/کد مرده/ریسک امنیتی در خود فایل: یافت نشد.

## ۸) اتصال‌ها

**چه کسی این فایل را import/فراخوانی می‌کند (Grep در src/ و tests/):** هیچ‌کس — فایل تست است. ارجاع‌های متنی در project-map: `src/lazarus/engine/lib.py.md:306` (فهرست پوشش تست)، `src/lazarus/engine/isa.py.md:40` و `:242` (قفل SECTIONS، فیکس T7.3)، `src/lazarus/engine/proposal_engine.py.md:409` (برابری PLACEHOLDERS)، `src/lazarus/modules/repair.py.md:33`، `:58`، `:231`، `:258` (هویت PROTECTED_FILES و نبودِ literal tokens.css)، `src/lazarus/engine/blueprint_engine.py.md:141` و `src/lazarus/engine/blueprint_units.py.md:128` (هم‌خانوادهٔ تست‌های facade)، `src/lazarus/modules/__init__.py.md:75` (الگوی import زیرماژول).

**این فایل چه چیزهایی را مصرف می‌کند (نمادبه‌نماد):**
- `lib.atomic_write` (۳۰)، `lib.contains` (۳۸–۳۹)، `lib.PLACEHOLDERS` (۳۹، ۴۴–۴۶)، `lib.utf8_console` (۷۴–۷۵) — از `engine/lib.py`.
- `pe.PLACEHOLDERS` (۴۴)، `be.PLACEHOLDERS` (۴۵) — هویت با lib.
- `isa.SECTIONS` (۶۸) — مقدار ۶-بخشی پین.
- `profiles.PROTECTED_FILES` (۶۰)، `profiles.LAUNCHER_FILE` (۶۱) — از `engine/profiles.py`.
- `repair.PROTECTED_FILES` (۶۰) + سورس `repair` (۶۳)، `runtime.SERVE_FILE` (۶۱)، سورس `compiler_runner` (۷۰) — از `modules/` و `engine/`.
- صفات‌سنجی منفی: `hasattr(be/ce/pe/editor_module, "_atomic_write"/"_PLACEHOLDERS"/"_contains")` (۵۰–۵۴).
