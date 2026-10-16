# مستند کامل فایل `src/lazarus/engine/profiles/quick.py`

> تولیدشده در بازبینی عمیق ۴-عاملی LAZARUS · commit 00c699e · tag v5.13.3 · 2026-10-16

## ۱) شناسنامه

| ویژگی | مقدار |
|---|---|
| مسیر | `src/lazarus/engine/profiles/quick.py` |
| تعداد خطوط واقعی | ۴۴ (`wc -l`) — بایت: ۱,۷۹۶ |
| نوع فایل | Python ماژول پروفایل (facade re-export + دو ثابت هویتی + یک تابع) |
| جایگاه در پکیج | `lazarus/engine/profiles/`، کنار `__init__.py` (رجیستری) و `flask_react_sqlite.py` (پروفایل پایه) |
| نقش یک‌خطی | پروفایل مود quick: همان استک Flask+React+SQLite با `NAME` متمایز، `NO_VENV=True` و `describe()` غنی‌شده — بدون حذف هیچ عضو قرارداد پایه |

## ۲) جایگاه در معماری

این فایل نیمهٔ «پروفایل» قرارداد Fast Mode است: مود quick دقیقاً همان Flask + SQLite با SSR را می‌سازد (file mapping و ISA contract عین پایه) و فقط دو گام کند شبکه‌ای را حذف می‌کند — venv/pip و npm/vite (docstring ۴-۹). مکانیزم: یک حلقهٔ re-export همهٔ نام‌های public پایه را کپی می‌کند (۲۳-۲۶) تا compiler، assembler و repair «دقیقاً همان قراردادی را ببینند که برای پروفایل استاندارد می‌بینند» (۱۱-۱۳)؛ سپس هویت متمایز `NAME = "flask_react_sqlite_quick"` (۳۰) تا برنامهٔ کامپایل‌شده ثبت کند چه مودی ساخته است (۲۸-۲۹). `profiles/__init__.py:13` همین ماژول را با نام `flask_react_sqlite_quick` import و در خط ۱۷ در `PROFILES` رجیستر می‌کند؛ مصرف نهایی از مسیر `profiles.get(...)` است (compiler_engine.py:1713، assembler.py:1000/1176، executor.py:413). خروجی `describe()` به `program["target"]` می‌نشیند و `toolchain._is_quick_build` (toolchain.py:266-268) بر پایهٔ `target.no_venv is True` و `source.depth == "quick"` مسیر build quick را برمی‌گزیند. فلسفهٔ پایانی docstring (۱۳-۱۴): «استک دوم یعنی یک پروفایل پایهٔ دیگر اینجا، نه fork موتور».

## ۳) وابستگی‌ها

| واردشده | از کجا | دقیقاً برای چه |
|---|---|---|
| `annotations` | `__future__` (۱۷) | سبک امضا؛ اثر runtime ندارد |
| `flask_react_sqlite as _base` | `. ` — همان پکیج profiles (۱۹) | منبع تک‌تک اعضای re-export و مبنای `describe()` |

هیچ import دیگری — نه stdlib و نه lazarus — ندارد؛ کل سطح فایل از `_base` می‌آید.

## ۴) ثابت‌ها و متغیرهای سطح ماژول

| نام | نوع | مقدار/پیش‌فرض | نقش و اثر |
|---|---|---|---|
| `_base` | module | `flask_react_sqlite` (۱۹) | ارجاع پایه برای حلقهٔ re-export و `describe()` |
| اعضای re-exportشده | هر نام public پایه (حلقهٔ ۲۳-۲۶) | همان مقدار `_base` | همهٔ ثابت‌ها و توابع قرارداد (`STACK`, `BACKEND_PORT`, `FRONTEND_PORT`, `API_PREFIX`, `snake/pascal/slug/kebab`, `remap_sql` + `Remap`, `RULES`, `LAUNCHER_FILE`, `PROTECTED_FILES`, توابع file-name، …) عیناً نمایان می‌شوند. جزئیات حلقه: `dir(_base)` پیمایش می‌شود؛ skip فقط برای نام‌های `_`-دار و `("NAME", "describe")` (۲۴-۲۵)؛ تخصیص `globals()[_name] = getattr(_base, _name)` (۲۶). **نویز جانبی:** نام‌های importشدهٔ پایه هم publicند و کپی می‌شوند — `re` (flask_react_sqlite.py:20)، `NamedTuple` (:21) و `annotations` (اثر `from __future__`، :18) |
| `NAME` | `str` (۳۰) | `"flask_react_sqlite_quick"` | کلید رجیستری `PROFILES` و مقدار `describe()["profile"]`؛ متمایز تا program مودِ سازنده را ثبت کند؛ «tokenهای استک عین پایه‌اند» |
| `NO_VENV` | `bool` (۳۵) | `True` | پرچم ساخت بدون venv/npm (system python + flask/sqlite از وابستگی‌های lazarus-cms + قالب‌های SSR)؛ توضیح مصرف (۳۲-۳۴) در §۷ رد می‌شود |

## ۵) کلاس‌ها و توابع

**`describe() -> dict` — ۳۸-۴۴.** ورودی: ندارد. خروجی: dict توصیف پروفایل برای درج در برنامهٔ کامپایل‌شده. منطق گام‌به‌گام: `info = _base.describe()` (۴۰ — dict تازه؛ پایه در flask_react_sqlite.py:650-659 dict جدید با `dict(STACK)` می‌سازد، پس جهش leak نمی‌شود)؛ `info["profile"] = NAME` (۴۱ — هویت quick جای پایه می‌نشیند)؛ `info["mode"] = "quick"` (۴۲)؛ `info["no_venv"] = True` (۴۳)؛ `return info` (۴۴). raises: ندارد. کلیدهای خروجی: `profile/stack/backend_port/frontend_port/api_prefix/frozen` (وارث) + `profile` (override) + `mode/no_venv` (افزوده). مصرف‌کننده: `compiler_engine` در سکتن target برنامه (مستند compiler_engine: `program["target"] = profile.describe()`)؛ خوانندهٔ نهایی: `toolchain.py:268` (`target.no_venv is not True` → مسیر استاندارد).

کلاس ندارد؛ حلقهٔ ۲۳-۲۶ هم فقط نام‌های سطح ماژول را کپی می‌کند (Step/Remap و توابع پایه عیناً همان اشیاء پایه‌اند، نه کپی).

## ۶) پوشش ترتیبی فایل

| خطوط | چه چیزی هست | چرا لازم است |
|---|---|---|
| ۱-۱۵ | docstring ماژول | تعریف quick (استک استاندارد منهای venv/npm) و مرز «پروفایل جدید به‌جای fork موتور» |
| ۱۷-۱۹ | importها | فقط `_base` |
| ۲۱-۲۶ | حلقهٔ re-export | سطح قرارداد یکسان برای همهٔ مصرف‌کنندگان در هر دو مود |
| ۲۸-۳۰ | کامنت + `NAME` | هویت متمایز برای ثبت در program |
| ۳۲-۳۵ | کامنت + `NO_VENV` | پرچم مسیر بدون venv/npm (متن کامنت consumption را به toolchain.build() نسبت می‌دهد — §۷) |
| ۳۸-۴۴ | `describe` | توصیف ثبت‌شونده در target با mode/no_venv |

## ۷) بازبینی سخت‌گیرانه

1. **quick.py:۸-۹ و ۳۲-۳۴ — docstring منسوخ دربارهٔ مصرف `NO_VENV`.** نقل‌قول: «Agent C's `toolchain.build()` quick path reads `NO_VENV` off this module». واقعیت کد فعلی: `toolchain.py:244-268` (`_is_quick_build`) پرچم را از **برنامهٔ کامپایل‌شده** می‌خواند — `(program.get("source") or {}).get("depth") == "quick"` و `(program.get("target") or {}).get("no_venv") is not True` — نه از صفت ماژول. فقط `tests/test_quick_mode.py:348` صفت ماژولی `NO_VENV` را می‌خواند. حتی کارت تاریخی (prompts/agent-C-fastmode) این تداخل را به‌عنوان باگ ادغام 5.13.0 ثبت کرده و فیکس، سیگنال را به `program.json` منتقل کرد؛ docstring از آن فیکس عقب مانده. (doc-drift، نه باگ رفتاری.)
2. **quick.py:۲۳-۲۶ — آلودگی سطح.** حلقه بر `dir(_base)` است: علاوه بر قرارداد واقعی، `re`، `NamedTuple` و `annotations` هم به نام‌های public این ماژول اضافه می‌شوند. بی‌ضرر امروز (شبیه importهای base می‌مانند) اما هر نام public آیندهٔ پایه — حتی ابزار داخلی اشتباهاً بی‌زیرخط — بی‌صدا به سطح quick هم می‌چسبد.
3. **quick.py:۲۴ — exclude-list شکننده.** فقط `NAME` و `describe` فیلتر می‌شوند؛ اگر پایه روزی ثابت هویتی دیگری اضافه کند (مثلاً `MODE`)، quick آن را عیناً با مقدار پایه re-export می‌کند و هیچ گیت/تستی هشدار نمی‌دهد (`test_quick_mode.py:348-349` فقط NAME و NO_VENV را قفل کرده).
4. **quick.py:۴۱ — override بدون assert.** `info["profile"] = NAME` مستقیم روی خروجی پایه می‌نشیند؛ اگر پایه کلید `profile` را شرطی کند یا نامش را عوض کند، اینجا KeyError نمی‌دهد بلکه کلید اضافی/کم‌شده بی‌صدا می‌ماند (assembler خوانندهٔ target است).
5. **`NO_VENV` ماژولی و `describe()["no_venv"]` دو مبدأ حقیقت واحدند** (۳۵ در برابر ۴۳) که فقط یکی‌شان مصرف واقعی دارد (بند ۱) — ریسک واگرایی آینده اگر یکی تغییر کند.
6. **TODO/FIXME: صفر.**

## ۸) اتصال‌ها

**چه کسانی import/فراخوانی می‌کنند:**

| مصرف‌کننده | خط | چه چیزی |
|---|---|---|
| `engine/profiles/__init__.py` | ۱۳، ۱۷ | `from . import quick as flask_react_sqlite_quick` و ثبت در `PROFILES` با `NAME` — تنها مستقیم‌واردکنندهٔ ماژول |
| `engine/compiler_engine.py` | ۱۷۱۳ | `profiles.get(profile_name)` → همین ماژول وقتی `profile_name == "flask_react_sqlite_quick"` (تولید target و برنامهٔ quick) |
| `engine/assembler.py` | ۱۰۰۰، ۱۱۷۶ | `profiles.get(program["target"]["profile"])` — همان سطح قرارداد پایه را برای quick می‌خواند |
| `modules/executor.py` | ۴۱۳ | `profiles.get(...)` در نصب/ساخت |
| `modules/toolchain.py` | ۲۴۴-۲۶۸ | مصرف‌کنندهٔ غیرمستقیمِ قرارداد: `program["target"]["no_venv"] is True` (خروجی `describe`) + `source.depth == "quick"` |
| `tests/test_quick_mode.py` | ۳۴۸-۳۴۹، ۳۶۳، ۳۷۷-۳۹۰ | `NO_VENV is True`، `NAME`، `describe()["profile"]`، کامپایل blueprint با `profile_name="flask_react_sqlite_quick"` |

**این فایل چه چیزهایی را فراخوانی می‌کند:** فقط `_base.describe()` (۴۰) و `dir/getattr` پایه (۲۳-۲۶). نام فایل به‌صورت رشته‌ای هیچ‌جا استفاده نشده؛ انتخابش همیشه از طریق رجیستری `profiles.PROFILES[NAME]` است.
