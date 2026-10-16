# مستند کامل فایل `tests/test_executor_gates.py`

> تولیدشده در بازبینی عمیق ۴-عاملی LAZARUS · commit 00c699e · tag v5.13.3 · 2026-10-16

## ۱) شناسنامه

| ویژگی | مقدار |
|---|---|
| مسیر نسبی | `tests/test_executor_gates.py` |
| تعداد خطوط واقعی | ۱۹۴ خط (wc -l؛ سطر آخر با `\n` بسته می‌شود) |
| حجم بایت | ۷٬۳۰۶ بایت (stat) |
| نوع فایل | pytest — ماژول تست چهار گیت ایستای import/decorator در Executor |
| جایگاه در پکیج | لایهٔ تست‌های ماژول‌ها (`tests/`)، مالک رگرسیونِ چهار پچ ناشی از بازبینی zone-3: `_missing_local_imports` (سه regex)، `_missing_local_names` (name-graph)، `_undefined_decorators` و `_undefined_module_names` (گیت کلاس B) |
| نقش یک‌خطی | بازتولیدِ دقیقِ هر probe اجراییِ بازبینی zone-3 روی توابع واقعی executor با درخت Editor واقعی و صفر کال API — تا سه نقطه‌کور و یک false positive هرگز برنگردند |

## ۲) جایگاه در معماری

Executor (کارت build) بعد از نوشتن هر سکشن، فایل‌های `.py` را قبل از بستن checkpoint با چهار گیت ایستا می‌سنجد (executor.py:727-759): اگر ماژول/نام محلیِ ناموجود یا نامِ load-شدهٔ بی‌ربط در سطح ماژول پیدا شود، instruction به `FAILED` با note «imports a module or name this project does not have» می‌رود تا یک retry اصلاحی قبل از `pip install` رخ دهد — نه شصت کال بعد. این فایل همان چهار تابع را در سطح واحد، با درخت پروژهٔ واقعیِ ساخته‌شده با `Editor` و بدون هیچ stub، قفل می‌کند. تاریخچه‌اش docstring خودش (خطوط 4-13): بازبینی zone-3 با probe اجرایی ثابت کرد گیت‌ها سه نقطه‌کور و یک مثبت کاذب دارند (plain `import x.y` اسکن نمی‌شد؛ فایل ریشه‌ای گیت مطلق را دور می‌زد؛ `from package import submodule` false positive می‌شد؛ bind درون تابع گیت decorator را راضی می‌کرد). مصرف‌کننده فقط pytest/CI است؛ رابطهٔ مستقیم با `tests/test_executor.py` (تست‌های سطح بالاتر Executor) و `tests/conftest.py` (regex استخراج) دارد.

## ۳) وابستگی‌ها

| واردشده | از کجا | دقیقاً برای چه |
|---|---|---|
| `pytest` | pytest (خط 18) | fixture decorator؛ `tmp_path` |
| `Editor` | `lazarus.engine.editor` (خط 20) | درخت پروژهٔ واقعی در tmp_path: `create/exists/read_or_none` |
| `_missing_local_imports` | `lazarus.modules.executor` (خط 22) | گیت ماژول‌های محلی (regex سه‌گانه: relative/absolute/plain) |
| `_missing_local_names` | `lazarus.modules.executor` (خط 23) | گیت name-graph (ast-based) |
| `_undefined_decorators` | `lazarus.modules.executor` (خط 24) | گیت ریشهٔ decorator سطح ماژول |
| `_undefined_module_names` | `lazarus.modules.executor` (خط 25) | گیت کلاس B: load نام‌ربوط سطح ماژول |

مصرف fixture مشترک از conftest: هیچ. همهٔ توابع تحت تست خصوصی (underscore) هستند — این فایل عمداً white-box است تا قرارداد پیام‌های برگشتی هم قفل شود.

## ۴) ثابت‌ها و متغیرهای سطح ماژول

| نام | نوع | مقدار/پیش‌فرض | نقش و اثر |
|---|---|---|---|
| `PKG` (خط 40) | `str` | `"backend"` | ریشهٔ package پروژهٔ ساختگی؛ آرگومان `project_pkg` هر دو گیت import/name؛ منطبق بر `backend/__init__.py` ساخته‌شده در fixture |
| `FACTORY_APP` (خطوط 117-126) | `str` | سورس پایتون: `create_app()` که `app = Flask(__name__)` را درون تابع bind می‌کند و `@app.route("/")` در سطح ماژول | probe مثبت-کاذبِ تاریخی (app کارخانه‌ای)؛ ورودی `test_a_decorator_root_bound_only_inside_a_function_is_flagged` |

fixtureهای pytest:

| نام | امضا | منطق |
|---|---|---|
| `ed` (خطوط 29-37) | `ed(tmp_path) -> Editor` | `Editor(str(tmp_path/"proj"))` می‌سازد و سه فایل واقعی می‌نویسد: `backend/__init__.py` (خالی)، `backend/services/__init__.py` (خالی)، `backend/services/blog_service.py` (`class BlogService:\n    pass\n`). درخت حداقلی اما واقعی — همهٔ گیت‌ها روی دیسکِ واقعی (داخل Editor) تصمیم می‌گیرند نه روی mock |

## ۵) کلاس‌ها و توابع

### تست‌ها (به ترتیب فایل)

| نام | سناریو | گام‌ها | assertهای کلیدی | چه قراردادی قفل می‌شود |
|---|---|---|---|---|
| `test_a_plain_dotted_import_of_a_ghost_module_is_caught` (خطوط 46-49) | patch 1: plain import نقطه‌دار به ماژول شبح | سورس با `import backend.services.ghost`؛ `_missing_local_imports("backend/app.py", content, ed, PKG)` | خروجی == `["backend/services/ghost"]` (مسیر slash-دار، دقیقاً یک مورد) | فرم `import x.y.z` اسکن می‌شود (`_PLAIN_IMPORT`, executor.py:852-854) و پیام مسیرِ فایلِ gموم است — bug class «registry که `m_admin_crud` را import می‌کرد» |
| `test_a_plain_import_of_a_real_module_passes` (خطوط 52-54) | plain import واقعی | `import backend.services.blog_service`؛ همان گیت | خروجی == `[]` | هیچ false positive برای ماژول موجود؛ شکل خروجی فقط برای گم‌شده‌ها |
| `test_a_third_party_plain_import_is_not_our_business` (خطوط 57-59) | import بیرونی/stdlib | `import sqlalchemy.orm` و `import os` | خروجی == `[]` | گیت فقط package خودِ پروژه (`dotted.split(".",1)[0] != project_pkg → continue`, executor.py:911) — کتابخانه‌های ثالث را ممنوع اعلان نمی‌کند |
| `test_a_root_file_gets_the_absolute_import_gate` (خطوط 65-73) | patch 2: فایل ریشه‌ای (`serve.py` بدون دایرکتوری) | `from backend.ghost import serve_it` از `serve.py`؛ `_missing_local_imports("serve.py", ...)` | خروجی == `["backend/ghost"]` | مشتق package root از دایرکتوریِ فایلِ importer (`dirname("")`) دیگر گیت مطلق را دور نمی‌زند — `project_pkg` ریشهٔ مطلق گیت است (executor.py:900-907) |
| `test_a_root_file_with_a_real_import_passes` (خطوط 76-78) | فایل ریشه‌ای با import واقعی | `from backend.services.blog_service import BlogService` از `serve.py` | خروجی == `[]` | مسیر درست (package موجود) از فایل ریشه هم عبور می‌کند |
| `test_a_root_file_is_also_checked_for_undefined_names` (خطوط 81-85) | نقطه‌کورِ name-graph برای فایل ریشه | `from backend.services.blog_service import Ghost` از `serve.py`؛ `_missing_local_names("serve.py", ...)` | خروجی == `["Ghost (from backend.services.blog_service)"]` | گیت نام، ماژولِ موجود را باز می‌کند (`_defined_names`) و نام غایب را با قالب `"<name> (from <module>)"` گزارش می‌کند — فایل ریشه هم مشمول است |
| `test_from_package_import_submodule_is_not_a_false_positive` (خطوط 91-98) | patch 3: `from backend import services` (بستن زیرماژول) | سورس `from backend import services\nprint(services)`؛ `_missing_local_names` | خروجی == `[]` | نامی که زیرماژولِ موجود روی دیسک است «missing» اعلام نمی‌شود (بند submodule در executor.py:990-996) — false positive تاریخی که checkpoint را روی کد سالم می‌ایستاند |
| `test_from_package_import_a_ghost_name_is_still_caught` (خطوط 101-104) | نام شبح از package | `from backend import ghost`؛ `_missing_local_names` | خروجی == `["ghost (from backend)"]` | همان بند submodule فقط وقتی زیرماژول واقعاً هست عبور می‌کند؛ `ghost/` وجود ندارد → ثبت |
| `test_a_name_missing_from_a_real_module_is_still_caught` (خطوط 107-111) | نام غایب از ماژول موجود | `from backend.services.blog_service import NotThere` | خروجی == `["NotThere (from backend.services.blog_service)"]` | قلب name-graph: ماژول موجود ≠ همهٔ نام‌های importشده موجود؛ mismatch در checkpoint گرفته می‌شود نه در اولین import |
| `test_a_decorator_root_bound_only_inside_a_function_is_flagged` (خطوط 129-130) | patch 4: bind درون تابع (app کارخانه‌ای) | `_undefined_decorators(".py", FACTORY_APP)` | خروجی == `["app"]` | گیت decorator فقط bind سطح ماژول را قبول می‌کند (`_module_level_binds` بدنهٔ تابع را نمی‌شمارد مگر `global`) — `@app.route` روی فایلِ بدون `app` ماژول-سطحی fatal است (executor.py:260-261 آن را fatal می‌کند) |
| `test_a_decorator_root_bound_at_module_level_passes` (خطوط 133-138) | bind واقعی سطح ماژول | `app = flask.Flask(__name__)` سپس `@app.route("/")` | خروجی == `[]` | الگوی استاندارد Flask عبور می‌کند — bind از طریق Assign (executor.py:305-312) |
| `test_a_global_declaration_binds_at_module_level` (خطوط 141-152) | `global app` درون تابع init | `_app = None`؛ `def init(): global app; app = object()`؛ `@app.route("/")` | خروجی == `[]` | `global` داخل بدنهٔ تابع bind واقعیِ ماژول-سطحی است (`ast.Global` در executor.py:295-297/319-320)؛ flag-کردنش false positive تازه می‌بود |
| `test_a_star_import_still_keeps_the_gate_quiet` (خطوط 155-157) | star-import | `from helpers import *` + decorator `@app.route` | خروجی == `[]` | ستاره هر چیزی را ممکن است bind کند؛ گیت محافظه‌کار سکوت می‌کند (مارکر `"*"` در executor.py:349-350) — تشخیصِ منفیِ ممنوع |
| `test_a_module_level_ghost_assignment_is_caught` (خطوط 163-167) | گیت کلاس B: probe اصلی | `bp = admin_blueprint`؛ `_undefined_module_names(".py", code)` | خروجی == `["admin_blueprint (undefined at module level)"]` | هر load در گزارهٔ سطح ماژول باید bind ماژول-سطحی داشته باشد؛ قالب پیام `"<name> (undefined at module level)"` قفل است (executor.py:1046) |
| `test_a_module_level_use_of_a_real_import_passes` (خطوط 170-172) | load از import واقعی | `from flask import Flask; app = Flask(__name__); BLUEPRINTS = [app]` | خروجی == `[]` | bindهای از جنس ImportFrom/Assign در درون لیست هم قبول‌اند |
| `test_builtins_and_dunder_globals_are_not_flagged` (خطوط 175-177) | builtin/dunder | `print(__name__); print(__file__); TOTAL = len([1,2])` | خروجی == `[]` | `_BUILTINS = frozenset(dir(builtins))` و الگوی `__x__` معاف‌اند (executor.py:1043-1045) — بدون این، هر فایل پایتونی رد می‌شد |
| `test_names_inside_function_bodies_are_not_this_gate_s_business` (خطوط 180-183) | load درون بدنهٔ تابع | `def handler(): return ghost_local` | خروجی == `[]` | بدنهٔ def/class در import اجرا نمی‌شود؛ گیت کلاس B فقط گزاره‌های سطح ماژول را می‌گردد (executor.py:1032-1037) |
| `test_a_conditional_module_level_import_counts_as_bound` (خطوط 186-194) | import شرطی try/except در سطح ماژول | `try: import ujson as json / except ImportError: import json` سپس `payload = json.dumps({})` | خروجی == `[]` | بلوک `if/try/with` سطح ماژول در import اجرا می‌شود و bind داخلش واقعی است (`_module_level_binds` بازگشتی به Try، executor.py:324/326) |

### جمع‌بندی قراردادهای قفل‌شده

- **قالب پیام‌ها سه‌گانه و مستقیم-قفل‌اند:** `"<module-path>"` (گیت ماژول)، `"<name> (from <module>)"` (گیت نام)، `"<name> (undefined at module level)"` (گیت کلاس B) و ریشهٔ decorator به‌صورت bare-name از `_undefined_decorators`. همهٔ این پیام‌ها مستقیم به `i["note"]` در checkpoint (executor.py:757-758) و به `_CORRECTION` (executor.py:366-373) می‌ریزند — بازنویسی‌شان این تست‌ها را می‌شکند (تصمیم آگاهانه: پیام، قرارداد است).
- **معافیت‌های محافظه‌کار:** ثالث/stdlib، builtin/dunder، star-import، بدنهٔ تابع/کلاس — هر کدام یک تست اختصاصی دارند (خطوط 57، 155، 175، 180).

## ۶) پوشش ترتیبی فایل

| خطوط | چه چیزی هست | چرا لازم است |
|---|---|---|
| 1-17 | docstring ماژول | ثبت تاریخچه: سه نقطه‌کور + یک false positive از بازبینی zone-3 و روش تست (probe واقعی، صفر API) |
| 18-26 | importها | pytest + Editor + چهار تابع گیت |
| 29-37 | fixture `ed` | درخت واقعی backend/services/blog_service.py در tmp_path |
| 40 | `PKG = "backend"` | ریشهٔ package مشترک همهٔ گیت‌های import/name |
| 43-45 | جداکنندهٔ patch 1 | مرز سناریوها |
| 46-59 | سه تست plain import | شبح گرفته می‌شود / واقعی عبور می‌کند / ثالث بی‌طرف |
| 62-64 | جداکنندهٔ patch 2 | مرز فایل‌های ریشه |
| 65-85 | سه تست فایل ریشه‌ای | گیت مطلق + گیت نام برای `serve.py` |
| 88-90 | جداکنندهٔ patch 3 | مرز زیرماژول‌ها |
| 91-111 | سه تست name-graph | submodule false positive / شبح از package / نام غایب از ماژول واقعی |
| 114-116 | جداکنندهٔ patch 4 | مرز decoratorها |
| 117-126 | `FACTORY_APP` | probe تاریخی app کارخانه‌ای |
| 129-157 | چهار تست decorator | درون-تابع گرفته / ماژول-سطحی عبور / global عبور / star سکوت |
| 160-162 | جداکنندهٔ class B | مرز گیت پنجم |
| 163-194 | پنج تست کلاس B | assignment شبح / import واقعی / builtin/dunder / بدنهٔ تابع / try-except |

## ۷) بازبینی سخت‌گیرانه

- **پوشش‌نیافتگی شاخهٔ relative (executor.py:877-896)** — هیچ تستی در این فایل فرم `from . import x` یا `from .mod import y` را نمی‌سنجد؛ در حالی که `_missing_local_imports` منطقِ پرشِ نقطه‌ها (`dots - 1`, خط 882-883) و خود regex `_RELATIVE_IMPORT` دارد. پچ‌های ۱-۴ فقط فرم‌های مطلق/plain را قفل کرده‌اند؛ رگرسیونِ آیندهٔ شاخهٔ relative از این گیت می‌گذرد (پوشش احتمالی سطح-بالاترش باید در `test_executor.py` بررسی شود، اینجا نیست).
- **`_PLAIN_IMPORT` نقطه الزامی دارد (executor.py:852-854)** — الگو `(?:\.\w+)+` یعنی bare `import backend` (بدون نقطه) توسط هیچ‌یک از سه regex اسکن نمی‌شود (`_ABSOLUTE_IMPORT` فقط `from ... import ...` است)؛ تستی هم این شکاف را قفل یا انکار نمی‌کند. اثر عملی کم است (package معمولاً وجود دارد) اما همان نوع کلاس باگی است که docstring فایل ادعای بستنش را دارد.
- **regex به‌جای ast در `_missing_local_imports`** — `re.MULTILINE` خطوطِ داخل رشته‌های سه‌گیومه (docstring/مثال مستندات) را هم می‌بیند؛ فایلی که در docstringش خطی با `import backend.services.ghost` شروع شود false positive می‌گیرد. تست‌ها فقط سورس تمیز می‌دهند؛ این لبه ثبت نشده.
- **خط 46-49 و بقیه (کوپل به فرمت پیام)** — مقایسهٔ دقیق لیست‌ها با رشته‌های پیام، آگاهانه سخت‌گیرانه است ولی یعنی هر بازنویسی فونتِ پیام (مثلاً حذف پرانتز) این فایل را می‌شکند؛ با ماهیت «پیام = قرارداد» قابل‌دفاع است، فقط نگهدارنده باید بداند.
- **`test_a_star_import_still_keeps_the_gate_quiet` (خط 155-157)** — سکوت گیت در برابر ستاره قرارداد شده؛ در نتیجه یک فایلِ `from helpers import *` + `@app.route` هرگز توسط گیت decorator گرفته نمی‌شود. این trade-off در docstring موتور صریح است («do not guess») ولی در تست به‌عنوان «ثبت مثبت سکوت» مستند شده نه به‌عنوان ریسک — قابل‌قبول، فقط توهمِ پوششِ کامل ایجاد نکند.
- **خط 129-130 (امضای تست بدون `ed`)** — دو تست decorator و هر پنج تست کلاس B به fixture نیاز ندارند (درست، چون gatem محتوا-محورند)؛ ناهمگونی نیاز به fixture بین بخش‌ها عمدی است و خطای پنهان ندارد.
- TODO/امنیت/کارایی: مورد خاصی یافت نشد؛ تست‌ها در tmp_path می‌نویسند و به شبکه/زمان وابسته نیستند (کاملاً قطعی).

## ۸) اتصال‌ها

با Grep در `src/` و `tests/`:

- **چه کسانی این فایل را مصرف می‌کنند:** هیچ import مستقیمی از `test_executor_gates` در src/ یا tests/ وجود ندارد؛ فقط pytest/CI اجرایش می‌کند. قراردادش مکمل `tests/test_executor.py` (import آن: executor/سطح بالاتر) و `tests/test_extract.py` (استخراج کد) است؛ docstring به بازبینی `docs/reviews` zone-3 ارجاع می‌دهد.
- **این فایل چه چیزهایی را مصرف می‌کند (معکوس اتصال‌ها):**
  - `lazarus.engine.editor.Editor` — `create` (خط 295) برای fixture، `exists` (175) و `read_or_none` (188) غیرمستقیم داخل گیت‌ها.
  - `lazarus.modules.executor`:
    - `_missing_local_imports` (خط 857-917) — با regexهای `_RELATIVE_IMPORT`/`_ABSOLUTE_IMPORT`/`_PLAIN_IMPORT` (846-854).
    - `_missing_local_names` (951-998) — با `_module_target` (941) و `_defined_names` (920).
    - `_undefined_decorators` (330-363) — با `_module_level_binds` (272-327) و معافیت star (349).
    - `_undefined_module_names` (1001-1047) — با `_module_level_binds` و `_BUILTINS` (خط 73).
  - در سمت تولید، همان چهار تابع در `Executor._checkpoint` (740-759) به هم می‌پیوندند و `_undefined_decorators` در `check_file` (260-261) fatal می‌شود — این فایل فقط لایهٔ واحدِ همان توابع را می‌سنجد.
