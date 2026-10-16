# مستند کامل فایل `src/lazarus/engine/profiles/__init__.py`

> تولیدشده در بازبینی عمیق ۴-عاملی LAZARUS · commit 00c699e · tag v5.13.3 · 2026-10-16

## ۱) شناسنامه

| ویژگی | مقدار |
|---|---|
| مسیر | `src/lazarus/engine/profiles/__init__.py` |
| تعداد خطوط واقعی | 39 خط طبق `wc -l` (فایل با newline تمام می‌شود) |
| حجم | 1,243 بایت (`stat -c %s`) |
| نوع فایل | `__init__` پکیج Python — رجیستری و فاساد پروفایل‌ها |
| جایگاه در پکیج | `src/lazarus/engine/profiles/` — در کنار دو زیرماژول `flask_react_sqlite.py` (659 خط) و `quick.py` (44 خط) |
| نقش یک‌خطی | رجیستریِ «پروفایل هدف»: هر پروفایل یعنی «این دیزاین در این استک چه شکلی است» (مسیر فایل‌ها، مپینگ تایپ‌ها، قواعد ایستا)؛ این فایل آن‌ها را با `NAME` ثبت می‌کند، پیش‌فرض و `LAUNCHER_FILE`/`PROTECTED_FILES` مشترک را بازصادر می‌کند و `get`/`available` را می‌دهد |

## ۲) جایگاه در معماری

docstring خط 1–8 قرارداد را تعیین می‌کند: «کامپایلر در هر لحظه با دقیقاً یک پروفایل حرف می‌زند و هرگز از کنار آن رد نمی‌شود، پس افزودن استک دوم بعداً یعنی یک ماژول تازه در همین پوشه، نه بازنویسی». این فایل نقطهٔ اتصال سه مصرف‌کنندهٔ هسته است: `compiler_engine` (import در خط 59، استفاده در `compile_blueprint` با `profile_name` و `profiles.get` خط 1713، و امضای 1833)، `assembler` (خط 45، `profiles.get(...)` در 1000–1001 و 1176–1177) و `executor` ماژولی (خط 48، انتخاب پروفایل از `program["target"]["profile"]` یا `profiles.DEFAULT` در 413–414). علاوه بر آن `compiler_runner.py:236–237` نام پروفایل را به‌عنوان `argparse choices=profiles.available()` با پیش‌فرض `profiles.DEFAULT` می‌گیرد، و `LAUNCHER_FILE`/`PROTECTED_FILES` بازصادراتی در `runtime.py:51`، `repair.py:48` و `live_edit.py:45` قرارداد «فایل‌های لمس‌نشدنی» را بین ماژول‌ها تثبیت می‌کند. مالکیت این فایل: فقط ثبت/کشف/انتخاب؛ هیچ منطق مپینگی اینجا نیست — تمام جزئیات تکنولوژی‌محور در `flask_react_sqlite.py` و نسخهٔ quick آن است.

## ۳) وابستگی‌ها

| واردشده | از کجا | دقیقاً برای چه |
|---|---|---|
| `annotations` | `__future__` (خط 10) | type-hintهای تأخیری برای امضای `get(name: str = DEFAULT)` |
| `flask_react_sqlite` | `. ` (خط 12: `from . import flask_react_sqlite`) | پروفایل پایه: از `.NAME` (خط 23 آن فایل، `"flask-react-sqlite"`) برای کلید رجیستری و `DEFAULT`، و از `.LAUNCHER_FILE`/`.PROTECTED_FILES` (خط 85–86 آن فایل) برای بازصادرات |
| `quick as flask_react_sqlite_quick` | `. ` (خط 13) | پروفایل quick-mode: از `.NAME` (خط 30 آن فایل، `"flask_react_sqlite_quick"`) برای ثبت دومین کلید رجیستری |

اثر جانبی import: خط 13 زنجیرهٔ `quick.py` را اجرا می‌کند که خودش `flask_react_sqlite` را import کرده (خط 10 آن فایل) و همهٔ نام‌های عمومی پایه را با حلقهٔ `for _name in dir(_base)` در خودش کپی می‌کند؛ یعنی بارگذاری این پکیج = بارگذاری کامل هر دو ماژول (703 خط جمعاً). چرخهٔ import وجود ندارد.

## ۴) ثابت‌ها و متغیرهای سطح ماژول

| نام | نوع | مقدار/پیش‌فرض | نقش و اثر |
|---|---|---|---|
| `PROFILES` | `dict[str, module]` | `{flask_react_sqlite.NAME: flask_react_sqlite, flask_react_sqlite_quick.NAME: flask_react_sqlite_quick}` (خط 15–18) | رجیستری مرکزی؛ کلیدها به‌ترتیب `"flask-react-sqlite"` و `"flask_react_sqlite_quick"`؛ مقادیر خودِ ماژول‌های پروفایل‌اند (نه کلاس/دیتاکلاس) — کامپایلر مستقیم به attributeهای ماژول دست می‌زند |
| `DEFAULT` | str | `flask_react_sqlite.NAME` یعنی `"flask-react-sqlite"` (خط 20) | پروفایل پیش‌فرض برای `get()`، برای `compiler_engine.compile_blueprint(..., profile_name=...)` (خط 1692/1833)، `assembler` (1000–1001/1176–1177)، `executor` (414) و پیش‌فرض `--profile` در `compiler_runner.py:236` |
| `LAUNCHER_FILE` | str (بازصادرات) | `flask_react_sqlite.LAUNCHER_FILE` = `"serve.py"` (خط 85 پایه؛ بازصادرات در خط 24) | نام فایل لانچر پروژه‌های خروجی؛ `runtime.py:51` آن را import می‌کند (و `test_shared_tools.py:61` هویت `runtime.SERVE_FILE == profiles.LAUNCHER_FILE == "serve.py"` را قفل می‌کند) |
| `PROTECTED_FILES` | tuple (بازصادرات) | `flask_react_sqlite.PROTECTED_FILES` = `(LAUNCHER_FILE, TOKENS_FILE, UI_CONTRACT_FILE)` (خط 86 پایه؛ بازصادرات در خط 25) | بازِ `("serve.py", "frontend/src/styles/tokens.css", "frontend/src/ui/contract.md")` — فهرست فایل‌هایی که `repair` و `live_edit` نباید بازنویسی کنند؛ `repair.py:48` آن را import می‌کند و `test_shared_tools.py:60` هویت `repair.PROTECTED_FILES is profiles.PROTECTED_FILES` را قفل می‌کند |
| `PROFILES` (کلیدهای درونی) | — | — | کلید 1 `"flask-react-sqlite"`: استک کامل Flask+CORS / SQLAlchemy / SQLite / React+Vite؛ کلید 2 `"flask_react_sqlite_quick"`: همان استک بدون venv/npm (`NO_VENV = True` در quick.py:36) با `describe()` که `mode: "quick"` و `no_venv: true` اضافه می‌کند. نکته: سبک نام‌گذاری دو کلید ناهمگون است (خط‌تیره در برابر زیرخط) — عمدی است تا برنامهٔ کامپایل‌شده مودِ سازنده را ثبت کند (کامنت quick.py:27–29) |

کامنت خط 22–23 (فارسی‌ترجمه): «بازصادرات می‌شود تا ماژول‌ها بتوانند مجموعهٔ حفاظت‌شده را بدون دست‌درازی به ماژولِ یک پروفایلِ مشخص بخوانند».

## ۵) کلاس‌ها و توابع

کلاسی در این فایل نیست؛ دو تابع سطح ماژول دارد.

### `available() -> list[str]` — خط 28–30
- **ورودی:** ندارد. **خروجی:** `sorted(PROFILES)` — یعنی `["flask-react-sqlite", "flask_react_sqlite_quick"]` (نویسهٔ `-` قبل از `_` می‌آید، پس پروفایل پایه اول است). **raises:** ندارد.
- **منطق:** docstring: «هر نام پروفایل، مرتب — برای argparse choices و پیام‌های خطا». مصرف واقعی: `compiler_runner.py:237` (`choices=profiles.available()`) و `tests/test_quick_mode.py:350`.
- **عوارض:** ندارد.

### `get(name: str = DEFAULT)` — خط 33–39
- **ورودی:** نام پروفایل؛ اختیاری، پیش‌فرض `"flask-react-sqlite"`. **خروجی:** خودِ ماژول پروفایل (مثلاً `flask_react_sqlite`). **raises:** `KeyError` با پیام قالب‌بندی‌شدهٔ `f"unknown profile {name!r}; available: {known}"` و مهم‌تر از همه با `from None` (خط 39) — یعنی زنجیرهٔ context ORIGINAL KeyError عمداً حذف می‌شود تا پیام فقط «چه نامی اشتباه بود و چه چیزی موجود است» را بدهد.
- **منطق گام‌به‌گام:** `PROFILES[name]` در try (35–36)؛ روی `KeyError`، `known = ", ".join(sorted(PROFILES))` (38) و raise بازنویسی‌شده (39).
- **عوارض:** ندارد؛ اما استثنا گرفته نمی‌شود — `compiler_engine.compile_blueprint` (خط 1713) و `assembler` (1000/1176) آن را رد می‌کنند و KeyError خام به لایهٔ بالاتر می‌رسد (در CLI مسیر `compiler_runner` به‌هرحال با `choices` قبل از رسیدن به `get` فیلتر می‌شود).

## ۶) پوشش ترتیبی فایل

| خطوط | چه چیزی هست | چرا لازم است |
|---|---|---|
| 1–8 | docstring مأموریت پکیج | تعریف «پروفایل هدف» (مسیر فایل‌ها + مپینگ تایپ + قواعد ایستا) و قرارداد مرزی: کامپایلر فقط با یک پروفایل حرف می‌زند؛ استک دوم = ماژول تازه نه بازنویسی |
| 10 | `from __future__ import annotations` | امضای type-hintدار `get` |
| 12 | `from . import flask_react_sqlite` | بارگذاری و ثبت پروفایل پایه |
| 13 | `from . import quick as flask_react_sqlite_quick` | بارگذاری و ثبت پروفایل quick (نام محلی صریح، alias بلند و گویا) |
| 15–18 | `PROFILES` | رجیستری NAME → ماژول |
| 20 | `DEFAULT` | پیش‌فرض سراسری همهٔ مصرف‌کنندگان |
| 22–25 | کامنت + بازصادرات `LAUNCHER_FILE` و `PROTECTED_FILES` | قرارداد فایل‌های حفاظت‌شده/لانچر بدون وابستگی ماژول‌های دیگر به `flask_react_sqlite` به‌طور مستقیم |
| 28–30 | `available()` | فهرست مرتب نام‌ها برای CLI و پیام خطا |
| 33–39 | `get()` | واکشی پروفایل با KeyErrorِ خوانا و بدون زنجیرهٔ context |

## ۷) بازبینی سخت‌گیرانه

1. **بازصادراتِ تک-پروفایلی (خطوط 24–25):** `LAUNCHER_FILE`/`PROTECTED_FILES` هاردکد به `flask_react_sqlite` است. قرارداد docstring («استک دوم = ماژول تازه») را در نظر بگیریم، روزی که پروفایل دوم واقعی با مجموعهٔ حفاظت‌شدهٔ متفاوت اضافه شود، این دو ثابتِ سطح-پکیج برای آن پروفایل غلط خواهند بود و `repair`/`runtime`/`live_edit` همچنان مجموعهٔ استک اول را اجرا می‌کنند — یعنی قراردادِ «فایل‌های لمس‌نشدنی» عملاً به «پروفایل پایه» گره خورده است و این اتصال فقط در همین دو خط کد مستتر است (تست `test_shared_tools.py:60–61` هم همین هویت را قفل کرده، پس تغییرش آگاهانه باید باشد).
2. **KeyError به‌جای استثنای دامنه‌ای (خط 39):** `get` خطای دامنه‌محور ندارد؛ فراخوانی با نام اشتباه از مسیر داده (مثلاً `program["target"]["profile"]` ساخته‌شده توسط نسخهٔ دیگر موتور) KeyError خام را در عمق `compile_blueprint`/`assemble` بلند می‌کند. با `available: ...` در پیام قابل‌دیباگ است، اما از منظر قرارداد خطا با سبک `EditorError`/`AIError` بقیهٔ موتور ناهمگون است.
3. **اثر جانبی import سنگین (خطوط 12–13):** import کردن پکیج هر دو پروفایل را کامل اجرا می‌کند (شامل re/typing و ساخت همهٔ جدول‌های مپینگ پایه). برای پردازه‌های کوتاه CLI هزینه ناچیز اما غیرصفر است؛ چرخهٔ import نیست چون `quick` فقط به `_base` ارجاع دارد.
4. **ناهمگونی سبک نام (`"flask-react-sqlite"` در برابر `"flask_react_sqlite_quick"`):** عمدی و در quick.py:27–29 مستند («Distinct NAME so a compiled program records which mode built it»)؛ با این حال sorted() پایه را اول می‌آورد و در `--help` CLI نام quick ناهم‌شکل دیده می‌شود. باگ نیست؛ بدهی نمایشی خفیف.
5. **`get` بدون هیچ گاردی روی خودِ `PROFILES`:** رجیستری هنگام import ساخته می‌شود و بعداً mutate نمی‌شود؛ پس `DEFAULT` به‌عنوان مقدار پیش‌فرض پارامتر (ارزیابی‌شده در زمان def، خط 33) امن است. ریسکی یافت نشد.
6. **کد مرده / TODO / ریسک امنیتی:** یافت نشد — فایل 39 خطی است و تمام نام‌های تعریف‌شده (`PROFILES`, `DEFAULT`, `available`, `get`, دو بازصادرات) در src/ یا tests/ مصرف فعال دارند (بخش ۸).

## ۸) اتصال‌ها

**چه کسانی این پکیج را import/فراخوانی می‌کنند (src/):**

| فایل:خط | چه چیزی مصرف می‌شود |
|---|---|
| `src/lazarus/engine/compiler_engine.py:59` | `from . import profiles` — `profiles.get(profile_name)` در 1713، `profiles.DEFAULT` به‌عنوان پیش‌فرض امضاها در 1692 و 1833 |
| `src/lazarus/engine/assembler.py:45` | `profiles.get((program.get("target") or {}).get("profile") or profiles.DEFAULT)` در 1000–1001 و 1176–1177 |
| `src/lazarus/modules/executor.py:48` | `from ..engine import lib, profiles` — انتخاب پروفایل از ISA در 413–414 |
| `src/lazarus/engine/compiler_runner.py:42` | `profiles.DEFAULT` و `profiles.available()` برای `--profile` در 236–237 |
| `src/lazarus/modules/repair.py:48` | `from ..engine.profiles import PROTECTED_FILES` |
| `src/lazarus/modules/runtime.py:51` | `from ..engine.profiles import LAUNCHER_FILE` |
| `src/lazarus/modules/live_edit.py:45` | `from ..engine.profiles import LAUNCHER_FILE, PROTECTED_FILES` |

**tests/:**

| فایل:خط | چه چیزی مصرف می‌شود |
|---|---|
| `tests/test_isa_contract.py:25` | `profiles.get()` به‌عنوان پروفایل مرجع در 80 و 94 |
| `tests/test_quick_mode.py:17–18، 346–352، 367` | `from lazarus.engine.profiles import quick as quick_profile`، `available as available_profiles`، `DEFAULT`، و مقایسهٔ `quick.describe()` با پایه (`flask_react_sqlite`) |
| `tests/test_match_transparency.py:20` | `profiles.get()` در 92/105/117 |
| `tests/test_shared_tools.py:24` | قفل هویت بازصادرات‌ها: `repair.PROTECTED_FILES is profiles.PROTECTED_FILES` و `runtime.SERVE_FILE == profiles.LAUNCHER_FILE == "serve.py"` (60–61) |

**این فایل چه چیزهایی را مصرف می‌کند:** فقط دو زیرماژول خود پکیج — `flask_react_sqlite` (برای `NAME`، `LAUNCHER_FILE`، `PROTECTED_FILES`) و `quick` (برای `NAME`)؛ هیچ وابستگی به stdlib دیگر، lib، یا موتور ندارد. خود زیرماژول‌ها به نوبتِ خود مپینگ کامل استک (Step/Remap/describe) را مالکیت می‌کنند و در اسناد جداگانهٔ همین پروژه‌نگاشت پوشش داده می‌شوند.
