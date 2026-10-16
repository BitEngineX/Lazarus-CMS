# مستند کامل فایل `src/lazarus/engine/paths.py`

> تولیدشده در بازبینی عمیق ۴-عاملی LAZARUS · commit 00c699e · tag v5.13.3 · 2026-10-16

## ۱) شناسنامه

| ویژگی | مقدار |
|---|---|
| مسیر | `src/lazarus/engine/paths.py` |
| تعداد خطوط واقعی | ۷۶ (`wc -l`) — بایت: ۲,۵۰۴ |
| نوع فایل | Python ماژول کوچک (فقط توابع path؛ بدون کلاس و بدون IO) |
| جایگاه در پکیج | `lazarus/engine/`، همسایهٔ `lib.py`؛ دو عضوش (`set_workspace`, `workspace`) در `engine/__init__.py:35` re-export می‌شوند |
| نقش یک‌خطی | مرزِ واحد «قالب‌های همراه پکیج (فقط‌خواندنی) در برابر artifactهای workspace (نوشتنی)» و تنها مبدأ حقیقت مسیرهای موتور |

## ۲) جایگاه در معماری

`paths.py` خط یک‌بار-برای-همیشه می‌کشد: قالب‌های خالی (`engine/json/*_blank.json`) داخل پکیج شپیپ می‌شوند و فقط خوانده می‌شوند؛ artifactهای ساخته‌شده (proposal.json، blueprint.json، program.json، memory.json، workbench، budget_telemetry.json) زیر یک workspace بیرون از پکیج نوشته می‌شوند. انگیزه در docstring (۴-۸): در حالت standalone همه‌چیز کنار سورس بود که با pip-install (site-packages فقط‌خواندنی) و اشتراک یک blueprint بین دو پروژه می‌شکست. workspace از قرارداد موجود `core.config` یعنی `~/.lazarus/` پیروی می‌کند (۱۵-۱۷) و با `LAZARUS_WORKSPACE` یا `set_workspace()` بازنشانی می‌شود — `modules/projects.py:152` برای هر پروژه همین کار را می‌کند (`activate()` موتور را به `<project>/engine/` می‌چرخاند). مصرف‌کنندگان: سه stage-engine مسیرهای ثابت خود را در import-time از `paths.artifact`/`paths.template` می‌بندند (proposal_engine.py:42-45، blueprint_store.py:22-24، compiler_engine.py:64-65، proposal_runner.py:51، compiler_runner.py:53) و `lib.Budget.save` در call-time `paths.artifact` می‌گیرد (lib.py:885-886).

## ۳) وابستگی‌ها

| واردشده | از کجا | دقیقاً برای چه |
|---|---|---|
| `annotations` | `__future__` (۲۰) | امضاهای `-> str` مدرن؛ در این فایل نیروی runtime ندارد |
| `os` | stdlib (۲۲) | `path.dirname/abspath/join`، `environ.get`، `path.expanduser` |

هیچ وابستگی به ماژول‌های دیگر lazarus ندارد — عمداً؛ این ماژول باید حتی قبل از config و lib قابل import باشد (استفادهٔ موضعی در `lib.py:885` هم بدون ریسک چرخه است چون آن import داخل تابع است).

## ۴) ثابت‌ها و متغیرهای سطح ماژول

| نام | نوع | مقدار/پیش‌فرض | نقش و اثر |
|---|---|---|---|
| `PACKAGE_DIR` | `str` (۲۴) | `os.path.dirname(os.path.abspath(__file__))` | ریشهٔ پکیج engine روی دیسک؛ تست `test_artifacts.py:62/88/90` با آن قرارداد «قالب داخل پکیج، artifact بیرون آن» را قفل می‌کند |
| `TEMPLATE_DIR` | `str` (۲۷) | `os.path.join(PACKAGE_DIR, "json")` | دایرکتوری قالب‌های شپیپ‌شده (proposal_blank/blueprint_blank/program_blank) |
| `_workspace` | `str` (۳۷) | `_default_workspace()` — یعنی `LAZARUS_WORKSPACE` (expanduser/abspath) یا `~/.lazarus/engine` (۳۰-۳۴) | وضعیت mutable سراسری workspace؛ `artifact()` هر بار مقدار لحظه‌ای را می‌خواند؛ تنها نویسندهٔ آن `set_workspace` است |

## ۵) کلاس‌ها و توابع

**`_default_workspace() -> str` — ۳۰-۳۴.** ورودی: ندارد. خروجی: مسیر workspace پیش‌فرض. منطق: اگر `LAZARUS_WORKSPACE` مقدار داشت → `os.path.abspath(os.path.expanduser(override))` (۳۱-۳۳)؛ وگرنه `os.path.join(expanduser("~"), ".lazarus", "engine")` (۳۴). فقط در import-time یک‌بار صدا زده می‌شود (۳۷) — تغییر env بعد از import بی‌اثر است.

**`workspace() -> str` — ۴۰-۴۲.** getter؛ «دایرکتوری‌ای که موتور در آن می‌نویسد». بدون قفل و بدون side effect.

**`set_workspace(path: str) -> None` — ۴۵-۵۳.** ورودی: مسیر دلخواه. خروجی: ندارد. منطق: `global _workspace` (۵۲) و `_workspace = os.path.abspath(os.path.expanduser(path))` (۵۳). docstring (۴۶-۵۱): برای «هر پروژه build state خودش» و برای تست‌ها تا artifactهایشان به workspace واقعی نریزد. دایرکتوری را **نمی‌سازد** و قفلی ندارد (§۷).

**`artifact(*parts: str) -> str` — ۵۶-۷۱.** ورودی: اجزای مسیر نسبی. خروجی: `os.path.join(_workspace, *parts)`. docstring (۵۷-۷۰) دو قرارداد مهم: (۱) دایرکتوری اینجا ساخته **نمی‌شود** — «نویسنده‌های موتور (`lib.atomic_write`) خودشان والد را می‌سازند؛ ساختنش اینجا یعنی صرفِ import موتور دایرکتوری بسازد و `set_workspace` در تست آشغال در workspace واقعی بگذارد»؛ (۲) «ماژول‌ها مسیرهای پیش‌فرضشان را در import-time از این می‌بندند؛ برای پیش‌فرض‌ها (CLI مستقل) خوب است؛ callerی که بعداً workspace را عوض می‌کند باید مسیر صریح بدهد — کاری که CMS با یک workspace per-proژه می‌کند».

**`template(name: str) -> str` — ۷۴-۷۷.** ورودی: نام فایل قالب. خروجی: `os.path.join(TEMPLATE_DIR, name)`. هیچ بررسی موجودیت انجام نمی‌دهد؛ شکست در لحظهٔ open خواننده رخ می‌دهد.

## ۶) پوشش ترتیبی فایل

| خطوط | چه چیزی هست | چرا لازم است |
|---|---|---|
| ۱-۱۸ | docstring ماژول | فلسفهٔ جداکردن template (پکیج، read-only) از artifact (workspace)؛ پیوند با `~/.lazarus/` |
| ۲۰-۲۲ | importها | فقط os؛ صفر وابستگی داخلی |
| ۲۴-۲۷ | `PACKAGE_DIR` و `TEMPLATE_DIR` | لنگر قالب‌های همراه پکیج |
| ۳۰-۳۴ | `_default_workspace` | env override یا `~/.lazarus/engine` |
| ۳۷ | `_workspace = _default_workspace()` | وضعیت سراسری در import-time |
| ۴۰-۴۲ | `workspace` | getter |
| ۴۵-۵۳ | `set_workspace` | تغییر سراسری workspace (پروژه/تست) |
| ۵۶-۷۱ | `artifact` | مسیر نوشتنی + قرارداد «ساختن دایرکتوری با نویسنده» + هشدار import-time binding |
| ۷۴-۷۷ | `template` | مسیر قالب شپیپ‌شده |

## ۷) بازبینی سخت‌گیرانه

1. **paths.py:۳۱ و ۳۷ — `LAZARUS_WORKSPACE` فقط در import-time خوانده می‌شود.** تغییر متغیر env در حین پروسه اثری ندارد؛ تنها مسیر رسمی تغییر، `set_workspace` است. با فلسفهٔ call-time در `lib.py:96-106` ناسازگار است (اینجا مسیرها فریزند، آنجا credentials زنده‌اند).
2. **paths.py:۵۲-۵۳ — جهش `global _workspace` بدون قفل/اتمیک‌گارینتی در سطح قرارداد.** خواننده‌ها (`artifact` در call-time — lib.py:886) می‌توانند در میانهٔ یک buildِ جاری workspace را عوض‌شده ببینند (`projects.activate`). امروز این رفتار مطلوبِ «هر پروژه workspace خودش» است و جهش str زیر GIL اتمی است، اما هیچ مستند/قفلی از ریسک mid-run switching محافظت نمی‌کند؛ دو thread هم‌زمان set/artifact نتیجهٔ غیرقطعی مسیر می‌دهند.
3. **paths.py:۵۷-۶۴ — ادعای docstring مبهم است.** نقل‌قول: «Both writers in the engine (`lib.atomic_write`) already create their parent directory» — «هر دو نویسنده» گفته می‌شود اما فقط یک نام برده می‌شود؛ نام دوم (احتمالاً نویسندهٔ دیگر موتور) نامشخص است. متن منبع این‌طور است؛ تفسیر بیشتر ممکن نیست.
4. **paths.py:۵۶-۷۱ — `artifact` هیچ‌چیز نمی‌سازد؛ قرارداد فقط برای `lib.atomic_write` برقرار است.** هر نویسندهٔ مستقیم (`open()` خام) باید خودش `makedirs` کند؛ امروز همهٔ مسیرهای artifact با `atomic_write` نوشته می‌شوند، ولی گاردی در کد نیست.
5. **paths.py:۷۴-۷۷ — `template` بدون check موجودیت.** اگر قالبی از package-data جا بماند (پیوند با `pyproject.toml` package-data)، خطا در لحظهٔ مصرف و با FileNotFoundError خام است؛ message مسیر را نشان می‌دهد ولی «قالب گم‌شده» معنادار نیست.
6. **paths.py:۲۴ — `PACKAGE_DIR` به‌شکل fs-محلی.** در نصب zipapp/بستهٔ فشرده `__file__` داخل آرشیو است و `TEMPLATE_DIR` باز نمی‌شود؛ ریسک نظری، نصب فعلی pip/wheel است.
7. **paths.py:۴۵-۵۳ — `set_workspace` مسیر را normalize می‌کند ولی ایجاد نمی‌کند و وجودش را چک نمی‌کند**؛ اولین نوشتن با `atomic_write` دایرکتوری والد را می‌سازد (`lib.py:583`)، پس سکوت اولیه طبیعی است — ولی اگر caller مسیر صریح بدهد و نویسنده atomic نباشد، ترکیب می‌شکند (بند ۴).
8. **TODO/FIXME: صفر.**

## ۸) اتصال‌ها

**چه کسانی import/فراخوانی می‌کنند:**

| مصرف‌کننده | خط | چه چیزی |
|---|---|---|
| `engine/__init__.py` | ۳۵، ۴۴-۴۵ | re-export `set_workspace, workspace` در سطح پکیج |
| `engine/proposal_engine.py` | ۴۲-۴۵ | `paths.artifact("proposal.json")`، `paths.artifact("proposal.md")`، `paths.template("proposal_blank.json")` |
| `engine/blueprint_store.py` | ۲۲، ۲۴ | `paths.artifact("blueprint.json")`، `paths.template("blueprint_blank.json")` |
| `engine/compiler_engine.py` | ۶۴-۶۵ | `paths.template("program_blank.json")` (`BLANK_PATH`)؛ `paths.artifact("workbench")` (`WORKBENCH` — در مستند compiler_engine کد مرده علامت خورده) |
| `engine/proposal_runner.py` | ۵۱ | `paths.artifact("memory.json")` |
| `engine/compiler_runner.py` | ۵۳ | `paths.artifact("program.json")` |
| `engine/lib.py` | ۸۸۵-۸۸۶ | import موضعی داخل `Budget.save` → `paths.artifact("budget_telemetry.json")` |
| `modules/projects.py` | ۱۵، ۱۴۵، ۱۵۲ | docstring و `paths.set_workspace(str(self.engine_dir))` در `activate()` — مصرف‌کنندهٔ اصلی تغییر workspace |
| `tests/test_artifacts.py` | ۴، ۱۸، ۶۲، ۸۲-۹۰ | قفل قرارداد: artifactها بیرون `PACKAGE_DIR`، `BLANK_PATH` داخل آن |
| `tests/test_quick_mode.py` | ۲۰۵ | `from lazarus.engine import paths` (تلمتری در workspace تست) |

**این فایل چه چیزهایی را فراخوانی می‌کند:** فقط `os.path.*` و `os.environ`؛ هیچ فایلی را نمی‌خواند/نمی‌نویسد و هیچ دایرکتوری‌ای نمی‌سازد (قرارداد ساخت با نویسنده‌ها).
