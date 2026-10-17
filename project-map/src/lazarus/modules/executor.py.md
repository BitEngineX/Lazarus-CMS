# مستند کامل فایل `src/lazarus/modules/executor.py`

> تولیدشده در بازبینی عمیق ۴-عاملی LAZARUS · commit 00c699e · tag v5.13.3 · 2026-10-16

## ۱) شناسنامه

| ویژگی | مقدار |
|---|---|
| مسیر | `src/lazarus/modules/executor.py` |
| تعداد خطوط واقعی | ۱۰۴۷ (`wc -l`)؛ حافظهٔ خواندن تا خط ۱۰۴۷ (رفتار پایان فایل در Read یک خط نمایشی ۱۰۴۸ اضافه می‌کند) |
| حجم | ۴۶٬۴۴۲ بایت (`stat -c %s`) |
| نوع فایل | Python (ماژول کتابخانه‌ای؛ بدون `__main__`) |
| جایگاه در پکیج | `lazarus.modules` — در کنار `session.py`، `repair.py`، `runtime_agent.py`، `live_edit.py`، `jobs.py`، `projects.py`، `toolchain.py`، `quickbuild.py` |
| نقش یک‌خطی | اجراکنندهٔ build: برنامهٔ کامپایل‌شده (program.json) را دستور‌به‌دستور اجرا می‌کند — «assemble → ask → extract → check → write → remember» — و تنها جایی است که فایل‌های پروژه روی دیسک نوشته می‌شوند |

## ۲) جایگاه در معماری

این ماژول آخرین حلقهٔ فعال پایپ‌لاین LAZARUS است: `intake` درخواست را واقعی می‌کند، `proposal_engine` بریف می‌سازد، `blueprint_engine` مشخصه می‌سازد، `compiler_engine` برنامهٔ دستورالعمل‌ها (program.json) را تولید می‌کند و `assembler` هر دستور را به یک پرامپت قابل‌ارسال تبدیل می‌کند — هیچ‌کدام خطی از پروژه نمی‌نویسند. `Executor` همان حلقهٔ اجراست: هر دستور را به ترتیب کامپایلر صدا می‌زند، پاسخ مدل را به فایل برش می‌دهد، بدون‌هزینه بررسی می‌کند، با `Editor` روی دیسک می‌نویسد و نتیجه را به‌عنوان `artifacts` به دستورهای بعدی تزریق می‌کند. تنها فراخوانندهٔ عملیاتی آن `session.py` است (خط ۳۷ ماژول را import می‌کند و خط ۸۹۷ در `_start_build` داخل worker پس‌زمینه می‌سازد: `executor.Executor(project, job=job).run()`)؛ `web/app.py:366` فقط `ExecutionError` را برای پیام خطای دوستانه مصرف می‌کند و `repair.py:404/476`، `live_edit.py:166` و `runtime_agent.py:188` ابزارهای خالص (`check_file`، `extract_code`، `_target_of`) را بازاستفاده می‌کنند. مالکیت این فایل: وضعیت ماندگار هر دستور در `program.json` (status/attempts/note)، دفتر `todo` (پیدا‌شده‌های audit و فایل‌های مشکوک)، گیت‌های ارزانِ import/decorator در `CHECKPOINT`، و گزارش نهایی build (کلیدهای `halted`/`pending`/`failed`/`flawed` که `session.py:903-914` بر سرنوشت state تکیه می‌کند). مدل زبانی از طریق `ask` تزریقی (پیش‌فرض `lib.ask_ai`) صدا زده می‌شود تا کل حلقه در تست با stub قابل رانندگی باشد (`tests/conftest.py` دقیقاً برای همین طراحی شده).

## ۳) وابستگی‌ها

| واردشده | از کجا | دقیقاً برای چه |
|---|---|---|
| `from __future__ import annotations` | خود پایتون (خط ۴۰) | امکان امضاهای `dict \| None` بدون ارزیابی زودهنگام |
| `ast` | stdlib (خط ۴۲) | `ast.parse` در `_parse_error`، `_module_level_binds`، `_undefined_decorators`، `_defined_names`، `_missing_local_names`، `_undefined_module_names`؛ گره‌های `SyntaxError`/`Name`/`Global`/... در گیت‌های AST |
| `builtins` | stdlib (خط ۴۳) | `dir(builtins)` برای ساخت `_BUILTINS` (سپرِ نام‌های مجاز ماژول-سطح در `_undefined_module_names`) |
| `json` | stdlib (خط ۴۴) | `json.loads` در `_parse_error` برای اعتبارسنجی `.json` |
| `os` | stdlib (خط ۴۵) | `os.path.splitext` در `extract_code`/`check_file`؛ `os.path.dirname`/`os.path.join` در `_missing_local_imports` |
| `re` | stdlib (خط ۴۶) | `_FENCE`، `_PROSE`، `_RELATIVE_IMPORT`، `_ABSOLUTE_IMPORT`، `_PLAIN_IMPORT` و `re.match` در `_looks_like` |
| `lib`, `profiles` | `..engine` (خط ۴۸) | `lib.ask_ai` (پیش‌فرض `self.ask`)، `lib.AIError` (شکار در `run`)، `lib.extract_json` (در `_verify`)؛ `profiles.get` و `profiles.DEFAULT` برای انتخاب پروفایل هدف |
| `Prompt`, `assemble` | `..engine.assembler` (خط ۴۹) | `assemble` رندر پرامپت هر دستور؛ `Prompt` برای بازسازی دستی پرامپت+correction (چون `__len__` بازنویسی‌شده `_replace` namedtuple را می‌شکند — نقل‌قول خط ۵۷۹) |
| `Editor`, `EditorError` | `..engine.editor` (خط ۵۰) | لایهٔ دیسک امن: `create`/`overwrite`/`extend`/`exists`/`read`/`read_or_none`/`files`؛ `EditorError` در `run` شکار می‌شود |
| `projects` | `.` (همان بستهٔ modules، خط ۵۱) | `projects.read_json` در `_load` و `projects.write_json` در `_save` |

نکته: `jobs` import نمی‌شود؛ `self.job` duck-typed است و فقط `log`/`step`/`plan`/`at`/`stopping` از قرارداد `jobs.Job` را مصرف می‌کند. `ask` و `editor` هم تزریق‌پذیرند (`__init__` خطوط ۴۰۳-۴۱۵).

## ۴) ثابت‌ها و متغیرهای سطح ماژول

| نام | نوع | مقدار/پیش‌فرض | نقش و اثر |
|---|---|---|---|
| `PENDING` | `str` | `"pending"` (خط ۵۶) | وضعیت دستورِ هنوز اجرا‌نشده؛ در `report` به‌عنوان پیش‌فرضِ status غایب و کلید شمارش `pending` |
| `DONE` | `str` | `"done"` (خط ۵۷) | دستور موفق؛ در `run` معیار پرش، در `_reload_artifacts` معیار بازیابی artifact، و شرط `complete` در `report` |
| `FLAWED` | `str` | `"flawed"` (خط ۵۸) | فایل نوشته شد ولی suspect است (assertion جا افتاده / audit نامفهوم)؛ ساخته می‌شود ولی در دفتر todo ثبت می‌شود |
| `FAILED` | `str` | `"failed"` (خط ۵۹) | هیچ فایلی تولید نشد (parse شکست / decorator بی‌تعریف / گیت import)؛ مبنای توقف در checkpoint |
| `SKIPPED` | `str` | `"skipped"` (خط ۶۰) | دستوری که فایلی برای نوشتن ندارد (`prompt.target_file` خالی — خط ۵۷۰) |
| `MAX_ATTEMPTS` | `int` | `2` (خط ۶۷) | سقف تلاش یک دستور در طول resumeها؛ دستور FAILED/FLAWED با `attempts >= 2` دیگر اجرا نمی‌شود (خط ۵۰۸) تا بودجه در یک نقطه نسوزد؛ با سقف دوفایلی `repair` هم‌خوان است |
| `_BUILTINS` | `frozenset[str]` | `frozenset(dir(builtins))` (خط ۷۳) | نام‌هایی که هر ماژولی حق خواندن ماژول-سطحشان را دارد؛ سپر جلوگیری از false positive در `_undefined_module_names` |
| `ExecutionError` | کلاس (`RuntimeError`) | خط ۷۶-۷۷ | «build نمی‌تواند ادامه یابد»: program/blueprint غیر-dict، program بدون instruction؛ در `web/app.py:366` به خطای دوستانه ترجمه می‌شود |
| `_FENCE` | `re.Pattern` | خط ۸۴-۸۶، `DOTALL\|MULTILINE` | یافتن همهٔ بلوک‌های ```` ```lang … ``` ```` در پاسخ مدل؛ برچسب زبان اختیاری `[A-Za-z0-9_+-]*` |
| `_STARTERS` | `dict[str, tuple[str, ...]]` | خط ۹۰-۱۰۵ | برای هر پسوند، الگوهای «اولین خط واقعیِ فایل»: `.py` (shebang/`#`/docstring/from/import/class/def/decorator/dunder)، `.pyi`، `.js`/`.jsx` (کامنت/`import`/`export`/`const`/.../`"use `)، `.json` (`{`/`[`)، `.html` (doctype/`<html`/`<?xml`/کامنت)، `.css` (کامنت/@rules/`:root`/سلکتور)، `.sql` (کامنت/DDL)، `.txt` (الگوی requirements مثل `name==ver`)؛ پسوند ناشناخته ⇒ هر خطی starter است |
| `_PROSE` | `re.Pattern` | خط ۱۰۹-۱۱۴، IGNORECASE | آغازگرهای نثر بی‌شک («here's/here is»، «i'll/i've»، «let me»، «this file/is/code»، «the file/code/following»، «note that»، «sure,»، «certainly,»، «below is»، «now,/first,» و فارسیِ «اینجا» و «این فایل») تا خطِ شبه‌کدِ نثری حذف شود؛ کوتاه و محافظه‌کار تا خط واقعی فایل را پاک نکند |
| `_TRIM_LIMIT` | `int` | `30` (خط ۱۱۸) | حداکثر خطوط پایانی که `_trim_until_parses` برمی‌دارد؛ عمیق‌تر از هر امضای پایانی مدل، کم‌عمق‌تر از پاک‌کردن کد واقعی |
| `_CORRECTION` | `str` (قالب) | خط ۳۶۶-۳۷۳ | متن بلاک تصحیح با دو جای‌گذاری `{reasons}` و `{target}`؛ به انتهای `user` چسبانده می‌شود و صریحاً «بدون توضیح، بدون fence، بدون commentary» می‌خواهد |
| `_RELATIVE_IMPORT` | `re.Pattern` | خط ۸۴۶-۸۴۷ | `from .mod import names` با گروه‌های نقطه‌ها/ماژول/نام‌ها؛ ورودی گیت ماژول نسبی |
| `_ABSOLUTE_IMPORT` | `re.Pattern` | خط ۸۴۸-۸۴۹ | `from pkg.mod import names`؛ فقط ریشهٔ برابر `project_pkg` گیت می‌شود |
| `_PLAIN_IMPORT` | `re.Pattern` | خط ۸۵۲-۸۵۴ | `import x.y.z` با حداقل یک نقطه (فرمی که گیت‌های اول نادیده می‌گرفتند — نقل‌قول خط ۸۵۰-۸۵۱: `import backend.services.ghost` تا pip install رد می‌شد) |

متغیر سطح ماژول دیگری وجود ندارد؛ همهٔ state در نمونهٔ `Executor` (بخش ۵.۳) و داخل خود `program` (json روی دیسک) زندگی می‌کند.

## ۵) کلاس‌ها و توابع

### ۵.۱ استخراج: پاسخ مدل می‌شود فایل

#### `_fenced_blocks(text: str) -> list[tuple[str, str]]` — خط ۱۲۱-۱۲۳
- ورودی: متن کامل پاسخ مدل. خروجی: لیست `(زبانِ lowercase، بدنه)` برای هر بلوک fence در کل متن (`_FENCE.finditer`).
- بدون عارضهٔ جانبی. بلوک‌های بسته‌نشده تا انتهای متن (`\Z`) هم می‌افتند.

#### `_looks_like(ext: str, line: str) -> bool` — خط ۱۲۶-۱۳۰
- ورودی: پسوند فایل هدف و یک خط. خروجی: آیا این خط می‌تواند «اولین خط واقعی» این نوع فایل باشد.
- گام‌ها: الگوهای `_STARTERS[ext]` را می‌گیرد؛ پسوند بدون الگو ⇒ `True` (خط ۱۲۸-۱۲۹)؛ وگرنه `any(re.match(pattern, line))` — یعنی فقط از ابتدای خط (نه هرجا).
- بدون IO.

#### `_cut_preamble(text: str, ext: str) -> str` — خط ۱۳۳-۱۴۱
- ورودی: متن بدون fence + پسوند. خروجی: متن از اولین خطِ شبه‌کد به بعد.
- گام‌ها: خطوط را می‌شکند؛ اولین خط non-empty که هم `_looks_like` و هم NOT `_PROSE` باشد، برش را تعیین می‌کند (خط ۱۳۹)؛ هیچ خطی مناسب نبود ⇒ متن اصلی برگردانده می‌شود (خط ۱۴۱) تا `_parse_error`/retry تکلیفش را روشن کند.
- نکته: خالی‌های بالای فایل نادیده گرفته می‌شوند؛ `_PROSE` فقط جلوی حذف خط نثریِ شبه‌استارتر را می‌گیرد.

#### `_parse_error(ext: str, text: str) -> str` — خط ۱۴۴-۱۶۷
- ورودی: پسوند + متن. خروجی: رشتهٔ خطا (`"line N: msg"`) یا `""` اگر معتبر است.
- گام‌ها: فقط `.py`/`.pyi` با `ast.parse` (خط ۱۵۳-۱۵۹؛ `SyntaxError` ⇒ خط و پیام؛ `ValueError` برای null توکار/تودرتویی مهلک ⇒ متن استثنا) و `.json` با `json.loads` (خط ۱۶۱-۱۶۵؛ `JSONDecodeError` ⇒ خط و پیام)؛ بقیه پسوندها ⇒ `""` (بدون پارسر — تصمیم مستند در docstring خط ۱۴۵-۱۵۲).
- raises: جز موارد شکارشده، `RecursionError`/`MemoryError` روی ورودی‌های پاتولوژیک شکار نمی‌شود (بخش ۷).

#### `_trim_until_parses(text: str, ext: str) -> str` — خط ۱۷۰-۱۸۶
- ورودی: بدنهٔ استخراج‌شده + پسوند. خروجی: بلندترین پیشوندِ پارس‌شونده (یا متن اصلی اگر هیچ پیشوندی تا عمق ۳۰ پارس نشد).
- گام‌ها: اگر بدون خطاست، همان متن (خط ۱۷۹-۱۸۰)؛ وگرنه برای `back` از ۱ تا `min(30, len(lines))`، پیشوند `lines[:-back].rstrip()` را تست می‌کند و اولین پارس‌شوندهٔ غیرخالی را برمی‌گرداند (خط ۱۸۲-۱۸۵).
- فقط برای `.py`/`.json` اثر دارد (پارسر دارند)؛ هدف: حذف نثر پایانی مثل «That completes the service layer.»

#### `extract_code(reply: str, target_file: str) -> str` — خط ۱۸۹-۲۱۹
- ورودی: پاسخ خام مدل + مسیر فایل هدف (پسوند تعیین‌کننده است). خروجی: متن فایل آمادهٔ نوشتن (همیشه با یک `\n` پایانی) یا `""` اگر چیزی قابل‌قبول نبود.
- گام‌ها:
  1. پاسخ خالی ⇒ `""` (خط ۱۹۹-۲۰۰).
  2. `ext = splitext(...).lower()` (خط ۲۰۱).
  3. بلوک‌های fence وجود دارد ⇒ نقشهٔ برچسب‌های مجاز برای پسوند (`want`، خط ۲۰۷-۲۱۰: `.py`→{python,py}، `.jsx`→{jsx,javascript,js}، `.js`→{javascript,js}، `.json`→{json}، `.html`→{html}، `.css`→{css}، `.sql`→{sql}، `.md`→{markdown,md}، `.txt`→{text,txt,""})؛ بلوک‌های برچسب‌خوردهٔ منطبق (`tagged`) وگرنه همهٔ بلوک‌ها، و از آن‌ها بزرگ‌ترین بدنه انتخاب می‌شود (خط ۲۱۱-۲۱۲) — بزرگ‌ترین، چون مدل‌ها قبل از فایل، snippet کوچک نقل می‌کنند.
  4. بدون fence ⇒ `_cut_preamble` (خط ۲۱۵).
  5. نرمال‌سازی: `strip("\n").rstrip() + "\n"` (خط ۲۱۷)؛ `_trim_until_parses` (خط ۲۱۸)؛ اگر باقی‌مانده خالی است `""` وگرنه `rstrip() + "\n"` (خط ۲۱۹).
- بدون IO؛ خالص. مصرف‌کنندگان بیرونی: `repair.py:404`، `live_edit.py:166`، `runtime_agent.py:188`، `tests/test_extract.py`.

### ۵.۲ بازرسی بدون‌هزینه

#### `check_file(instruction: dict, code: str, target_file: str) -> tuple[list[str], list[str]]` — خط ۲۲۶-۲۶۹
- ورودی: دستور (برای `test.assertions`)، کد استخراج‌شده، مسیر هدف. خروجی: `(fatal, soft)` — fatal یعنی «هیچ فایلی اینجا نیست»، soft یعنی «فایل هست ولی چیزی جا افتاده».
- گام‌ها:
  1. کد خالی/فقط-فضای‌سفید ⇒ `(["the reply contained no file"], [])` (خط ۲۴۴-۲۴۵).
  2. `_parse_error` غیرخالی ⇒ fatal با علت پارس (خط ۲۴۸-۲۵۱)؛ وگرنه خروجی `_undefined_decorators` هر کدام یک fatal «decorates with \`X\` but never defines it» (خط ۲۶۰-۲۶۱) — bug class `routes/admin_crud.py` که فقط decorator می‌زد (نقل‌قول خط ۲۵۳-۲۵۹).
  3. soft: اگر `instruction["test"]["kind"] == "static"` باشد، assertionهای زیررشته‌ایِ غایب در کد ⇒ یک پیام `"missing: \`a\`, \`b\`"` (خط ۲۶۳-۲۶۸).
- فلسفه (docstring ۲۲۸-۲۴۲): fatal فایل را دور می‌ریزد (نوشتنش یعنی سینتکس‌ارور که ۶۰ کال بعد در pip install بیرون می‌زند)؛ soft ارزش ثبت + یک retry دارد ولی فایل را نمی‌اندازد چون assertionها heuristic هستند.

#### `_module_level_binds(tree) -> set[str]` — خط ۲۷۲-۳۲۷
- ورودی: AST پارس‌شده. خروجی: مجموعهٔ نام‌های bound در scope ماژول (جایی که import-time اجرا می‌شود) + نشانگر `"*"` برای star-import.
- گام‌ها (بازگشتی با `visit` روی فرزندان مستقیم هر گره):
  - `FunctionDef/AsyncFunctionDef/ClassDef/Lambda` ⇒ بدنه اجرا نمی‌شود، فقط `global`های درون‌شان با `ast.walk` جمع می‌شود و recurse نمی‌شود (خط ۲۹۱-۲۹۸).
  - `Import/ImportFrom` ⇒ `asname` یا اولین جزء ماژول (برای `import a.b` فقط `a`)؛ `*` ⇒ `"*"` (خط ۲۹۹-۳۰۴).
  - `Assign` ⇒ targetهای `Name` و اعضای `Tuple/List` (با `ast.walk`) (خط ۳۰۵-۳۱۲).
  - `AnnAssign` با target نام ⇒ همان نام (خط ۳۱۳-۳۱۵) — حتی بدون value (بخش ۷).
  - `For` با target نام (خط ۳۱۶-۳۱۸)، `Global` (خط ۳۱۹-۳۲۰)، `NamedExpr` (walrus) با target نام (خط ۳۲۱-۳۲۳).
  - برای هر فرزند `visit(child)` ادامه می‌یابد (خط ۳۲۴) ⇒ walrus در هر عمقِ بیرون از def/class هم جمع می‌شود.
- why: نقش‌بستنِ درون تابع (مثل `app = Flask(...)` داخل factory) نباید `@app.route` ماژول-سطح را توجیه کند (docstring خط ۲۷۶-۲۸۲).

#### `_undefined_decorators(ext: str, code: str) -> list[str]` — خط ۳۳۰-۳۶۳
- ورودی: پسوند (فقط `.py`/`.pyi`، خط ۳۴۱-۳۴۲) + کد. خروجی: ریشه‌های decorator ماژول-سطح که هیچ‌جا bind نشده‌اند.
- گام‌ها: `ast.parse` (خطای syntax ⇒ `[]`، چون گیت پارس صاحب فایل است)؛ `bound = _module_level_binds`؛ `"*"` در bound ⇒ `[]` (star-import همه‌چیز ممکن است bind کند)؛ سپس برای هر `def/async def/class` سطح بالا و هر decorator: ریشه را با پیمایش `Call.func`/`Attribute.value` تا `Name` می‌کشد (خط ۳۵۷-۳۵۹) و اگر در `bound` نیست (بدون تکرار) به `missing` می‌افزاید (خط ۳۶۰-۳۶۲).
- ریزبینگی عمدی (docstring ۳۳۲-۳۳۹): کمتر از این، builtins و star-import را رد می‌کرد؛ بیشتر از این (شمردن bind تابعی) همان باگ in-factory `app` بود.

#### `_severity(checked: tuple[list[str], list[str]]) -> int` — خط ۳۷۶-۳۸۷
- ورودی: جفت `(fatal, soft)`. خروجی: ۲ (هیچ فایلی) / ۱ (فایل ناقص) / ۰ (تمیز).
- مصرف واحد: مقایسهٔ دو تلاش در `_emit` خط ۶۰۷ — retry بدتر نباید تلاش اولِ نزدیک‌به‌درست را overwrite کند.

### ۵.۳ کلاس `Executor` — خط ۳۹۴-۸۳۷

> docstring کلاس (۳۹۵-۴۰۱): «یک برنامهٔ کامپایل‌شده را در یک دایرکتوری پروژه اجرا می‌کند؛ `ask` تزریقی است نه import، تا کل حلقه با stub تست شود.»

#### صفات نمونه (ساخته‌شده در `__init__`)

| صفت | نوع | منبع | نقش |
|---|---|---|---|
| `self.project` | `projects.Project` | آرگومان | مالک مسیرها (`src`، `blueprint_path`، `program_path`) |
| `self.ask` | callable | `ask or lib.ask_ai` (خط ۴۰۶) | تنها درگاه مدل؛ امضای مصرفی: `ask(prompt, system=..., max_tokens=...)` |
| `self.job` | `jobs.Job \| None` | آرگومان | گزارش پیشرفت/توقف؛ `None` ⇒ همهٔ `_log`/`_step` no-op |
| `self.editor` | `Editor` | `editor or Editor(str(project.src))` (خط ۴۰۸) | تنها لایهٔ دیسک |
| `self.blueprint` | `dict` | آرگومان یا `_load(blueprint_path)` (خط ۴۰۹-۴۱۰) | ورودی `assemble` |
| `self.program` | `dict` | آرگومان یا `_load(program_path)` (خط ۴۱۱-۴۱۲) | برنامهٔ دستورها + state ماندگار + `todo` |
| `self.profile` | پروفایل | `profiles.get((program["target"]["profile"]) or profiles.DEFAULT)` (خط ۴۱۳-۴۱۴) | واژگان/قواعد پروفایل برای `assemble` |
| `self.artifacts` | `dict[str, str]` | `{}` (خط ۴۱۵) | حافظهٔ آدرس‌ها: `fs:path` و `ram:name` → متن؛ سوخت `assemble` برای تعریف‌ها به‌جای اعلامیه |

#### `__init__(self, project, *, ask=None, job=None, editor=None, blueprint: dict | None = None, program: dict | None = None)` — خط ۴۰۳-۴۱۵
- گام‌ها: جدول بالا. `blueprint`/`program` تزریق‌نشده از دیسک با `_load` خوانده می‌شوند؛ `target.profile` ناموجود ⇒ پروفایل پیش‌فرض (`profiles.DEFAULT = flask_react_sqlite.NAME` در `engine/profiles/__init__.py:20`).
- raises: `ExecutionError` از `_load`؛ `FileNotFoundError`/JSON خراب از `projects.read_json` (شکار نمی‌شود).
- IO: خواندن دو json.

#### `_load(path, what: str) -> dict` `@staticmethod` — خط ۴۱۹-۴۲۴
- `projects.read_json(path)`؛ غیر-dict ⇒ `ExecutionError(f"no usable {what} at {path}")`. `what` فقط برای پیام («blueprint»/«program»).

#### `_save(self) -> None` — خط ۴۲۶-۴۲۷
- `projects.write_json(self.project.program_path, self.program)` — نقطهٔ唯一 ماندگاری وضعیت؛ در `run` بعد از هر دستور صدا زده می‌شود (کلید قابلیت resume).

#### `_log(self, line: str) -> None` — خط ۴۳۱-۴۳۳ و `_step(self, line: str) -> None` — خط ۴۳۵-۴۳۷
- اگر `job` هست: `job.log(line)` / `job.step(line)`؛ وگرنه هیچ. `_step` شمارندهٔ نوار پیشرفت job را جلو می‌برد (قرارداد `jobs.py:95`).

#### `_remember(self, instruction: dict, code: str) -> None` — خط ۴۴۱-۴۵۶
- ورودی: دستور + متن نهایی فایل. اثر: برای هر آدرس در `instruction["writes"]` یک مدخل در `self.artifacts`.
- گام‌ها: آدرس `ram:*` ⇒ سرِ نام قبل از نقطهٔ اول (`head`) اگر `checkpoint`/`verified` باشد، رد می‌شود (فقط نقش ترتیبی دارند، فایلی پشتشان نیست — خط ۴۵۳-۴۵۵)؛ بقیه (شامل `fs:path`) ⇒ `self.artifacts[address] = code` (خط ۴۵۶).
- چرا هر دو نوع آدرس: مصرف‌کننده (`assemble`) هرچه را دستور خواندن خواسته برمی‌گرداند؛ اگر `fs:` و `ram:` واژه‌نامه‌های جدا داشتند، مصرف‌کننده بعد از تعریف، اعلامیهٔ کهنه می‌گرفت (docstring ۴۴۲-۴۵۰).

#### `_reload_artifacts(self) -> None` — خط ۴۵۸-۴۶۸
- برای resume: از روی دیسک فروشگاه artifacts را بازسازی می‌کند. گام‌ها: همهٔ دستورها با status در `{DONE, FLAWED}`؛ `_target_of` ⇒ مسیر؛ `editor.read_or_none` ⇒ اگر فایل هست `_remember(instruction, existing)`.
- اثر IO: خواندن همهٔ فایل‌های نوشته‌شدهٔ قبلی. فایل غایب ⇒ بی‌صدا رد (artifact ندارد ولی status حفظ می‌شود).

#### `run(self) -> dict` — خط ۴۷۲-۵۳۷
- خروجی: گزارش `report(halted)`. raises: `ExecutionError` اگر برنامه instruction ندارد (خط ۴۸۱-۴۸۳)؛ `lib.AIError` بعد از `_save` دوباره پرتاب می‌شود (خط ۵۲۶-۵۳۱).
- گام‌ها:
  1. `instructions = program["instructions"] or []`؛ خالی ⇒ خطا.
  2. `_reload_artifacts()` (خط ۴۸۷)؛ `remaining` = دستورهای غیر-DONE (خط ۴۸۹).
  3. اگر job: `job.plan(total)`؛ `done_before = total - len(remaining)` و اگر >۰ `job.at(done_before, f"resumed at {done_before}/{total}")` — نوار پیشرفت از عدد مطلق، نه صفر (خط ۴۹۰-۴۹۶).
  4. لاگ `«N instructions, M to run»` (خط ۴۹۷).
  5. حلقه روی `instructions` به ترتیب:
     - DONE ⇒ continue (خط ۵۰۱-۵۰۲).
     - FAILED/FLAWED با `attempts >= MAX_ATTEMPTS` ⇒ لاگ «failed 2 times, not attempting again» و continue (خط ۵۰۸-۵۱۲) — «پرداخت مجدد برای همان پرامپت، راه خون‌ریزی کوتا در یک checkpoint است».
     - `job.stopping` ⇒ لاگ «stopped on request» و break (خط ۵۱۳-۵۱۵).
     - `_step(f"{addr:>3} {op} {label}")` (خط ۵۱۷-۵۱۸) — دسترسی مستقیم به کلیدها (بخش ۷).
     - `halted = self._execute(instruction)` در try؛ `EditorError` ⇒ `status=FAILED`، `note=str(exc)`، لاگ `!` (خط ۵۲۲-۵۲۵)؛ `lib.AIError` ⇒ `_save()` و `raise` (ذخیره اول، تا تلاش بعد resume شود — خط ۵۲۶-۵۳۱).
     - `_save()` بعد از هر دستور (خط ۵۳۲)؛ اگر `halted` غیرخالی: لاگ `halted: ...` و break (خط ۵۳۳-۵۳۵).
  6. `return self.report(halted)`.
- فلسفهٔ docstring (۴۷۳-۴۷۹): خلاصه برمی‌گرداند نه exception برای فایل flawed؛ ولی در checkpointِ بخشِ بی‌فایل می‌ایستد چون ادامه روی حفره ساخته می‌شود.

#### `_execute(self, instruction: dict) -> str` — خط ۵۳۹-۵۴۸
- دیسپاچر opcode: `CHECKPOINT` ⇒ `_checkpoint` (halt reason ممکن)؛ `VERIFY` ⇒ `_verify` و `""`؛ هر چیز دیگر ⇒ `_emit` و `""` (WRITE/EXTEND/... همه «نوشتن» تلقی می‌شوند).

#### `_prompt_for(self, instruction: dict)` — خط ۵۵۲-۵۵۴
- `assemble(instruction, self.blueprint, self.program, artifacts=self.artifacts, profile=self.profile)` — نقطهٔ تلاقی با `engine/assembler.py:984`.

#### `_budget(self, instruction: dict) -> int` — خط ۵۵۶-۵۶۴
- `min(8000, max(1500, int(instruction.get("est_tokens") or 0) * 3))` — سه برابر تخمین کامپایلر با کف ۱۵۰۰ و سقف ۸۰۰۰ توکن؛ «مدلِ بااستدلالِ بلند، توکن قبل از اولین خط فایل می‌سوزاند و فایلی که در آخرین brace بریده یک کال کامل هزینه دارد».

#### `_emit(self, instruction: dict) -> None` — خط ۵۶۶-۶۳۵ (قلب حلقه)
- گام‌ها:
  1. `prompt = self._prompt_for(instruction)`؛ `target = prompt.target_file`؛ خالی ⇒ `status=SKIPPED`، `note="no file to write"`، return (خط ۵۶۷-۵۷۲).
  2. یادداشت قبلی (`note` از گیت checkpoint یا retry فاجعه‌بار): اگر هست، پرامپت دستی بازساخته می‌شود — `Prompt(addr, op, label, target_file, system, user + _CORRECTION(...), est_tokens + max(1, len(correction)//4))` (خط ۵۸۰-۵۸۸)؛ دلیل ساختِ دستی: «Prompt روی `__len__` override کرده یعنی طولِ متن، و این `namedtuple._replace` را می‌شکند» (نقل‌قول خط ۵۷۷-۵۷۹). `had_note` و `original_user` برای بعد ذخیره می‌شوند.
  3. `budget = self._budget(instruction)`؛ `reply = self.ask(prompt.user, system=prompt.system, max_tokens=budget)` (خط ۵۹۰-۵۹۱) — «کال API».
  4. `code = extract_code(reply, target)`؛ `fatal, soft = check_file(instruction, code, target)` (خط ۵۹۲-۵۹۳).
  5. اگر `fatal or soft`: لاگ retry؛ `retry = original_user + _CORRECTION(...)` — از پرامپت دست‌نخورده ساخته می‌شود تا وقتی خود دستور gate-note داشت، correction دوبرابر نشود (خط ۵۹۵-۶۰۱)؛ `reply = self.ask(retry, ...)` (کال دوم)؛ `second = extract_code`؛ `again = check_file`؛ اگر `_severity(again) < _severity((fatal, soft))` ⇒ `(code, (fatal, soft)) = (second, again)` (خط ۶۰۲-۶۰۸) — بهترِ دو تلاش، نه تلاشِ بعدی.
  6. `fatal` باقی ⇒ `attempts += 1`، `status=FAILED`، `note="; ".join(fatal)`، `_note_todo(section, label, fatal)`، لاگ `! target: first-fatal`، return (خط ۶۱۰-۶۱۶).
  7. وگرنه نوشتن: `_write(instruction, target, code)`؛ `_remember(instruction, self.editor.read(target))` — بازخوانی از دیسک تا متنِ canonical ثبت شود (خط ۶۱۸-۶۱۹).
  8. `soft` باقی ⇒ `attempts += 1`، `status=FLAWED`، `note`، `_note_todo`، لاگ `~ target (N bytes, first-soft)` (خط ۶۲۱-۶۲۶).
  9. تمیز ⇒ `status=DONE`، `pop("note")`؛ و `pop("attempts")` فقط اگر `not had_note` — «اگر این retry با gate/feedback رانده شده بود، گیت دوباره چک می‌کند و ممکن است attempts را دوباره زیاد کند؛ پاک‌کردن اینجا شمارنده را صفر و retry بی‌نهایت ممکن می‌کرد» (خط ۶۲۷-۶۳۴)؛ لاگ `+ target (N bytes)`.
- عوارض: دو کال مدل در بدترین حالت، نوشتن یک فایل، تغییر status/note/attempts روی دستور (که `_save` در `run` ماندگار می‌کند).

#### `_write(self, instruction: dict, target: str, code: str) -> None` — خط ۶۳۷-۶۶۰
- قاعدهٔ فعل (docstring ۶۳۸-۶۴۶):
  - `op == "EXTEND"` و فایل موجود: اگر `artifacts["fs:target"]` پر است ⇒ `editor.overwrite` (مدل «کل فایل تا الان» را برگردانده)؛ وگرنه `editor.extend` (مدل «فقط قسمت جدید» را برگردانده — چون artifact نداریم)؛ همان پرسشی که assembler پرسید، نه حدس (خط ۶۴۷-۶۵۲).
  - فایل موجود در غیر این صورت ⇒ «retried or resumed» ⇒ لاگ `. replacing an earlier attempt` و `overwrite` (چون `create` عمداً روی مسیر موجود اج refusing می‌کند) (خط ۶۵۳-۶۵۹).
  - فایل غایب ⇒ `editor.create` (خط ۶۶۰).
- raises: `EditorError` (شکار در `run:522`).

#### `_verify(self, instruction: dict) -> None` — خط ۶۶۲-۶۸۸
- هدف: دستور audit — «بدون فایل، یک گزارش JSON، مستقیم در دفتر todo» (خط ۶۶۳).
- گام‌ها:
  1. `prompt = _prompt_for`؛ `reply = self.ask(prompt.user, system=prompt.system, max_tokens=self._budget(instruction))` — یک کال (بدون retry).
  2. `report = lib.extract_json(reply, want="object")`؛ `check = (instruction.get("operands") or {}).get("check") or instruction["label"]` (خط ۶۶۴-۶۶۹).
  3. `report` غیر-dict ⇒ `attempts += 1`، `status=FLAWED`، `note="the audit did not return JSON"`، لاگ `? check: unreadable reply`، return (خط ۶۷۱-۶۷۹) — «حساب‌ورسبری مثل بقیهٔ مسیرهای شکست: پاسخ audit نامفهوم یک تلاش است، وگرنه این دستور در هر resume یک کال تازه می‌سوزاند، برای همیشه از سقف MAX_ATTEMPTSِ بقیهٔ حلقه بیرون» (نقل‌قول ۶۷۲-۶۷۵).
  4. `findings = [f for f in report.get("findings") or [] if isinstance(f, dict)]`؛ `_record_audit(check, instruction["section"], findings)`؛ `status=DONE`؛ `pop("note")`؛ لاگ `= check: N finding(s)/clean` (خط ۶۸۲-۶۸۸).
- نکته: VERIFY هرگز FAILED نمی‌شود؛ سقفش با FLAWED+attempts اعمال می‌شود (تست `test_executor.py:291-309` همین را قفل می‌کند).

#### `_project_pkg(self) -> str` — خط ۶۹۰-۷۰۷
- ریشهٔ پکیج پروژهٔ تولیدشده از برنامهٔ کامپایلر: پرتکرارترین جزء اول بین `_target_of`هایی که `.py` دارند و `/` در مسیرشان هست (مثلاً `backend`)؛ تایbreak با ترتیب درج؛ بدون کاندیدا ⇒ `""`.
- why (docstring ۶۹۱-۷۰۰): ریشه را از دایرکتوریِ خودِ فایل بگیریم، فایل‌های ریشه‌ای (`app.py`, `wsgi.py`) پکیج خالی می‌گیرند و پکیج خالی هیچ‌چیز را match نمی‌کند ⇒ فایل ریشه که ماژول ساختگی import می‌کند از گیت مطلق می‌گذرد.

#### `_checkpoint(self, instruction: dict) -> str` — خط ۷۰۹-۷۸۶ (سدِ بخش)
- ورودی: دستور CHECKPOINT (assembler عمداً این را به مدل نمی‌فرستد — پرسش برای executor است: «آیا محصول این بخش شایستهٔ ساخت ۱۸ دستور بعدی است؟»).
- گام‌ها:
  1. `section = operands.section or instruction["section"]` (خط ۷۲۲-۷۲۳)؛ `section_work` = دستورهای همان بخش به‌جز CHECKPOINT (خط ۷۲۴-۷۲۵).
  2. **گیت گراف import** برای هر `.py` این بخش (خط ۷۲۷-۷۵۹): محتوا از دیسک (`read_or_none`، غایب ⇒ رد)؛ `missing = _missing_local_imports(...)` + `missing_names = _missing_local_names(...)` + `module_ghosts = _undefined_module_names(...)` (خط ۷۳۲-۷۴۵). اگر ترکیبی غیرخالی: سیاست attempts — `was_done` (پرش DONE→FAILED تلاش جدید است) یا `was_gate_failed` ( قبلاً همین گیت: `note` با `"imports a module or name"` شروع می‌شود؛ هر resume یک تلاش است) ⇒ `attempts += 1`؛ پرش از FLAWED شمارنده را زیاد نمی‌کند (قبلاً حساب شده) (خط ۷۴۷-۷۵۵)؛ سپس `status=FAILED`، `note="imports a module or name this project does not have: …"`، لاگ `!` (خط ۷۵۶-۷۵۹).
  3. دسته‌بندی: `broken` = FAILED با attempts < ۲ (halt می‌کند)؛ `permanently_broken` = FAILED با attempts ≥ ۲ (رد می‌شود، halt نمی‌کند)؛ `suspect` = FLAWED با attempts < ۲ (فقط لاگ «to revisit») (خط ۷۶۱-۷۶۶).
  4. وضعیت خود checkpoint: اگر broken یا permanently_broken ⇒ `FAILED` (تا روی resume دوباره اجرا شود و شمارنده‌ها/لاگ به‌روز بماند)؛ وگرنه `DONE` (خط ۷۶۸-۷۷۴).
  5. لاگ‌ها؛ اگر `broken`: `note="missing: …"` و برگرداندن دلیل halt: «the {section} section did not produce N of its files: …» (خط ۷۷۶-۷۸۴)؛ وگرنه لاگ «| {section} complete» و `""` (خط ۷۸۵-۷۸۶).
- فلسفه (۷۱۷-۷۲۱): فایل suspect نمی‌ایستاند (ثبت شده است)؛ فایلِ نوشته‌نشده می‌ایستاند چون همهٔ پایین‌دستی importِ حفره می‌شود.

#### `_todo(self) -> list` — خط ۷۹۰-۷۹۴
- `program.setdefault("todo", [])`؛ اگر از قبل غیر-list بود (دادهٔ خراب) ⇒ بازنویسی به `[]`. دفتر داخل `program` زندگی می‌کند و با `_save` ماندگار می‌شود.

#### `_record_audit(self, check: str, section: str, findings: list) -> None` — خط ۷۹۶-۸۰۵
- مدخلِ باز‌گذاشتهٔ کامپایلر را با کلید `check` پیدا و `findings`/`status` (`"open"` اگر findings وگرنه `"clear"`) را به‌روز می‌کند؛ نبود ⇒ append یک مدخل تازه `{check, section, status, findings}`. فقط مدخل‌های dict بررسی می‌شوند.

#### `_note_todo(self, section: str, label: str, problems: list) -> None` — خط ۸۰۷-۸۱۳
- برای فایلی که نوشته شد ولی خودش را تأیید نکرد: append بی‌قیدِ `{check: label, section, status: "open", findings: [{severity: "warning", where: label, what: p, fix: "regenerate this file"}]}`. بدون dedupe (بخش ۷).

#### `report(self, halted: str = "") -> dict` — خط ۸۱۷-۸۳۷
- گام‌ها: شمارش status همهٔ دستورها (`status` غایب ⇒ PENDING)؛ `open_todo` = مدخل‌های dict با `status == "open"`.
- خروجی: `{total, counts, done, flawed, failed, pending, halted, complete, files, todo}` که:
  - `complete = not halted and pending == 0 and failed == 0` — FLAWED و SKIPPED مانع complete نیستند (خط ۸۳۳-۸۳۴).
  - `files` = `self.editor.files()` (فهرست مسیرهای نوشته‌شده).
- مصرف‌کنندهٔ مستقیم: `session.py:897-914` (halted ⇒ PROGRAM_REVIEW، pending ⇒ «stopped»+resume، else BUILT).

### ۵.۴ توابع سطح ماژولِ گیت‌های import/decorator

#### `_target_of(instruction: dict) -> str` — خط ۸۴۰-۸۴۳
- اولین `fs:` از `writes` را برمی‌گرداند (بدون پیشوند)؛ نبود ⇒ `""` (CHECKPOINT/VERIFY). مصرف در `_reload_artifacts`، `_project_pkg`، `_checkpoint`، و بیرونی: `repair.py:476`، `tests/test_executor.py:351`.

#### `_missing_local_imports(relative: str, content: str, editor, project_pkg: str) -> list[str]` — خط ۸۵۷-۹۱۷
- هدف (docstring ۸۵۹-۸۷۴): ماژول‌های محلیِ import‌شده که هیچ فایلی روی دیسک تأمین‌شان نمی‌کند — باگِ واقعی registry که `m_admin_crud` را import می‌کرد در حالی که فایل `admin_crud.py` بود؛ پارس می‌شود، همهٔ assertionها را پاس می‌کند و در اولین import می‌میرد — ۶۰ کال بعد از نوشتن فایل.
- گام‌ها:
  1. `package = os.path.dirname(relative)` (برای فایل ریشه `""`).
  2. import نسبی: `dots` = طول نقطه‌ها؛ `base = package`؛ به‌ازای هر نقطهٔ اضافی یک `dirname` (خط ۸۷۷-۸۸۳). اگر ماژول دارد ⇒ target یکتا (`base/module/path`)؛ وگرنه (`from . import x`) برای هر نام (`" as "` جدا می‌شود، خط ۸۸۹) یک target (خط ۸۸۴-۸۹۲).
  3. برای هر target: نه `target + ".py"` و نه `target + "/__init__.py"` روی دیسک ⇒ missing (خط ۸۹۳-۸۹۶).
  4. import مطلق با ریشهٔ `project_pkg` (خط ۸۹۷-۹۰۷) و `import x.y.z` ساده با ریشهٔ `project_pkg` (خط ۹۰۸-۹۱۶): مسیرِ `dotted.replace(".", "/")` باید `.py` یا `__init__.py` داشته باشد، وگرنه missing. ریشهٔ دیگر ⇒ stdlib/third-party، رد.
- مصرف‌کننده: فقط `_checkpoint` (خط ۷۴۰)؛ تست مستقیم در `test_executor_gates.py`.

#### `_defined_names(source: str) -> set[str]` — خط ۹۲۰-۹۳۸
- نام‌های سطح‌بالای یک ماژول: `ClassDef/FunctionDef/AsyncFunctionDef`، targetهای `Name` از `Assign`، و همهٔ aliasهای `Import/ImportFrom` (`asname` یا جزء اول) (خط ۹۲۸-۹۳۷). `SyntaxError` ⇒ مجموعهٔ خالی (فایل را گیت پارس مالکیت می‌کند). توجه: `AnnAssign`/`For`/`Global`/walrus برخلاف `_module_level_binds` جمع نمی‌شوند (بخش ۷).

#### `_module_target(module: str, relative: str, project_pkg: str) -> str | None` — خط ۹۴۱-۹۴۸
- اگر ریشهٔ `module` برابر `project_pkg` است ⇒ مسیر posix (`module.replace(".", "/")`)؛ وگرنه `None` (stdlib/third-party). پارامتر `relative` در بدنه استفاده نمی‌شود (بخش ۷).

#### `_missing_local_names(relative: str, content: str, editor, project_pkg: str) -> list[str]` — خط ۹۵۱-۹۹۸
- هدف (docstring ۹۵۳-۹۶۱): گیت نام‌ها — `from backend.services.blog_query_service import BlogQueryService` از گیت ماژول می‌گذرد ولی اگر آن ماژول `BlogQueryService` را تعریف نکرده باشد (مدل `class Admin` را در auth service نوشته) build در اولین import می‌میرد.
- گام‌ها:
  1. `ast.parse(content)`؛ SyntaxError ⇒ `[]` (گیت پارس صاحبش است، خط ۹۶۴-۹۶۷).
  2. `ast.walk` روی همهٔ `ImportFrom` (شامل درون توابع — import تعویقی هم چک می‌شود):
     - `level و not module` (`from . import x`) ⇒ رد؛ گیت ماژول صاحبش است (خط ۹۷۱-۹۷۲).
     - `_module_target` ⇒ None (خارج پکیج) ⇒ رد؛ ماژول روی دیسک نیست ⇒ رد (گیت ماژول صاحبش است) (خط ۹۷۴-۹۷۹).
     - سورس مقصد: `target.py` وگرنه `target/__init__.py` (خط ۹۸۰-۹۸۱)؛ غایب ⇒ رد.
     - `defined = _defined_names(source)`؛ alias `*` رد؛ نام در defined ⇒ رد؛ وگرنه fallback زیرماژول: `from backend import services` خودِ زیرماژول را bind می‌کند — اگر `target/name.py` یا `target/name/__init__.py` هست رد (خط ۹۸۵-۹۹۶؛ بدون این، گیت کدِ کارا را رد می‌کرد)؛ در نهایت missing با قالب `"name (from module)"` (خط ۹۹۷).
- مصرف‌کننده: `_checkpoint:741`.

#### `_undefined_module_names(ext: str, code: str) -> list[str]` — خط ۱۰۰۱-۱۰۴۷
- هدف (docstring ۱۰۰۲-۱۰۱۲): «کلاس B» — نامی که دستورِ ماژول-سطح می‌خواند و هیچ‌چیز در ماژول-سطح bind نمی‌کند؛ مثل `bp = admin_blueprint` که نه import دارد نه decorator نه نامی import می‌کند و از هر سه گیت قبلی می‌گذشت و در اولین import فایل می‌مرد (که import_check فقط بعد از پرداخت کل build می‌رسد). «`_undefined_decorators` بدون محدودیت decorator».
- گام‌ها:
  1. فقط `.py`/`.pyi` (خط ۱۰۱۴-۱۰۱۵)؛ `ast.parse` (SyntaxError ⇒ `[]`)؛ `bound = _module_level_binds`؛ `"*"` ⇒ `[]` (خط ۱۰۱۶-۱۰۲۲).
  2. `loads()` — generator که هر `Name` با ctx از نوع `Load` را در `ast.walk` گره می‌دهد (خط ۱۰۲۶-۱۰۳۰).
  3. برای هر دستور سطح بالا به‌جز `FunctionDef/AsyncFunctionDef/ClassDef` (کل statement رد می‌شود؛ «فقط decoratorها و defaultها در import اجرا می‌شوند — آن‌ها مال گیت decoratorاند»، خط ۱۰۳۲-۱۰۳۷): هر نامِ Load بدون تکرار درون دستور؛ اگر در `bound` یا `_BUILTINS` یا الگوی dunder (`__x__`) نیست ⇒ `"name (undefined at module level)"` (خط ۱۰۳۸-۱۰۴۶).
- مصرف‌کننده: `_checkpoint:744` (به‌عنوان `module_ghosts`).

## ۶) پوشش ترتیبی فایل

| خطوط | چه چیزی هست | چرا لازم است |
|---|---|---|
| ۱-۳۸ | docstring ماژول: نقش executor، حلقهٔ assemble→ask→extract→check→write→remember، فیدبک artifacts (اعلامیه→تعریف با همان renderer)، چهار تمایز با for-loop ساده: Extraction / Checking ارزان / Barriers / Resume | قرارداد فلسفی کل ماژول؛ هر تصمیم بعدی به یکی از این چهار اصل برمی‌گردد |
| ۴۰-۴۶ | `from __future__ import annotations` + importهای stdlib (`ast`, `builtins`, `json`, `os`, `re`) | ابزارهای پارس، regex، مسیر و JSON |
| ۴۸-۵۱ | importهای داخلی: `lib, profiles`، `Prompt, assemble`، `Editor, EditorError`، `projects` | اتصال به موتور (پرامپت/دیسک/پروفایل/مدل) و لایهٔ project |
| ۵۳-۶۰ | پنج ثابت وضعیت `PENDING/DONE/FLAWED/FAILED/SKIPPED` با کامنت تمایز flawed/failed | زبان مشترک state در program.json و گزارش‌ها |
| ۶۲-۶۷ | `MAX_ATTEMPTS = 2` با کامنت سقف پرداخت | جلوگیری از سوزاندن کوتا روی فایل همیشه‌شکست‌خورده |
| ۶۹-۷۳ | `_BUILTINS = frozenset(dir(builtins))` با کامنت «کلاس B» | سپرِ نام‌های مجاز برای گیت `_undefined_module_names` |
| ۷۵-۷۷ | کلاس `ExecutionError(RuntimeError)` | خطای مهلک build (ورودی خراب)، قابل‌شکار در session/app |
| ۸۰-۸۶ | سرصفحهٔ بخش Extraction + `_FENCE` | تشخیص بلوک‌های کد fence در پاسخ مدل |
| ۸۸-۱۰۵ | `_STARTERS` (نُه پسوند) | تعیین «اولین خط واقعی فایل» برای برش preamble |
| ۱۰۷-۱۱۴ | `_PROSE` (شامل دو الگوی فارسی) | حذف امن خطوط نثریِ شبه‌استارتر |
| ۱۱۶-۱۱۸ | `_TRIM_LIMIT = 30` | سقف پاک‌سازی خطوط پایانی |
| ۱۲۱-۱۳۰ | `_fenced_blocks`، `_looks_like` | اجزای برش: یافتن fence و شناخت خط کد |
| ۱۳۳-۱۴۱ | `_cut_preamble` | برش بالای فایل (نثر توضیح مدل) |
| ۱۴۴-۱۶۷ | `_parse_error` | پارسر واقعی `.py`/`.json` — جایگزین هر الگوی دستی |
| ۱۷۰-۱۸۶ | `_trim_until_parses` | حذف نثر پایانی با پارسِ پیشوندها |
| ۱۸۹-۲۱۹ | `extract_code` | API عمومی برش پاسخ به فایل (در repair/live_edit/runtime_agent هم مصرف می‌شود) |
| ۲۲۲-۲۲۶ | سرصفحهٔ بخش Checking + امضای `check_file` | شروع بازرسی بدون‌هزینه |
| ۲۲۶-۲۶۹ | `check_file` | تفکیک fatal/soft: پارس + decoratorهای بی‌تعریف + assertions زیررشته‌ای |
| ۲۷۲-۳۲۷ | `_module_level_binds` | مدل دقیق binding ماژول-سطح (import/assign/def/global/walrus/star) |
| ۳۳۰-۳۶۳ | `_undefined_decorators` | گیت ریشهٔ decoratorهای ماژول-سطح |
| ۳۶۶-۳۷۳ | `_CORRECTION` | قالب بلاک تصحیح برای retry |
| ۳۷۶-۳۸۷ | `_severity` | مقایسهٔ دو تلاش (۲/۱/۰) برای انتخاب بهتر |
| ۳۹۰-۴۰۱ | سرصفحهٔ «The executor» + docstring کلاس `Executor` | تزریق `ask` برای تست‌پذیری |
| ۴۰۳-۴۱۵ | `__init__` | سیم‌کشی project/ask/job/editor/blueprint/program/profile/artifacts |
| ۴۱۷-۴۲۴ | `_load` (static) | گاردِ dict بودن blueprint/program با ExecutionError |
| ۴۲۶-۴۲۷ | `_save` | ماندگاری program.json — ستون فقرات resume |
| ۴۲۹-۴۳۷ | `_log`/`_step` | اتصال اختیاری به job (لاگ و نوار پیشرفت) |
| ۴۳۹-۴۵۶ | `_remember` | ثبت متن فایل زیر همهٔ آدرس‌های `fs:`/`ram:` (checkpoint/verified رد) |
| ۴۵۸-۴۶۸ | `_reload_artifacts` | بازسازی artifacts از دیسک برای resume |
| ۴۷۰-۴۹۷ | آغاز `run`: گارد خالی، reload، plan/at، لاگ شمارش | آماده‌سازی حلقه و پیشرفت مطلق «۳۱/۸۱» در resume |
| ۴۹۹-۵۳۷ | بدنهٔ حلقهٔ `run`: skipها، سقف attempts، stopping، dispatch، شکار EditorError/AIError، `_save`، break روی halt | منطق توقف/ادامه/ماندگاری کل build |
| ۵۳۹-۵۴۸ | `_execute` | دیسپاچ سه‌حالتهٔ opcode (CHECKPOINT/VERIFY/نوشتن) |
| ۵۵۰-۵۶۴ | `_prompt_for` و `_budget` | رندر پرامپت و بودجهٔ توکن reply (×۳، کف ۱۵۰۰، سقف ۸۰۰۰) |
| ۵۶۶-۶۱۸ | `_emit` (نیمهٔ اول): skip بدون target، بازسازی پرامپت+correction، کال اول، extract/check، retry با بهترِ دو تلاش | مسیر تولید فایل و تصحیح با نام‌بردن خطا |
| ۶۲۰-۶۳۵ | `_emit` (نیمهٔ دوم): شاخه‌های FAILED/FLAWED/DONE، سیاست pop کردن note/attempts | ثبت وضعیت دقیق بدون باگ retry بی‌نهایت |
| ۶۳۷-۶۶۰ | `_write` | فعل درست دیسک برای هر حالت (EXTEND دووجهی، جایگزینی تلاش قبلی، create) |
| ۶۶۲-۶۸۸ | `_verify` | audit: یک کال، JSON، ثبت در todo، سقف با FLAWED+attempts |
| ۶۹۰-۷۰۷ | `_project_pkg` | ریشهٔ پکیج از فراوانی مسیرها (فیکس کوربودن فایل‌های ریشه) |
| ۷۰۹-۷۵۹ | `_checkpoint` (نیمهٔ اول): section_work + گیت گراف import سه‌گانه + سیاست increments | یافتن `m_` bug / نام بی‌تعریف / کلاس B در نقطهٔ ارزان |
| ۷۶۱-۷۸۶ | `_checkpoint` (نیمهٔ دوم): دسته‌بندی broken/permanently_broken/suspect، وضعیت خود checkpoint، halt reason | تصمیم ایستادن/گذشتن و پیام قابل resume |
| ۷۸۸-۸۰۵ | `_todo` و `_record_audit` | دفتر todo داخل program و سrupرushi به‌روزرسانی/append برای audit |
| ۸۰۷-۸۱۳ | `_note_todo` | ثبت warningهای فایل flawed/failed با fix پیشنهادی |
| ۸۱۵-۸۳۷ | `report` | خروجی نهایی build برای session (کلیدهای سرنوشت‌ساز) |
| ۸۴۰-۸۴۳ | `_target_of` | استخراج فایل هدف از `writes` (سه مصرف داخلی + repair) |
| ۸۴۶-۸۵۴ | سه regex import (نسبی/مطلق/ساده) | ورودی‌های متنی گیت ماژول؛ پوشش فرم `import x.y.z` |
| ۸۵۷-۹۱۷ | `_missing_local_imports` | گیت ماژول: نسبی + مطلقِ هم‌ریشه + سادهٔ هم‌ریشه در برابر دیسک |
| ۹۲۰-۹۳۸ | `_defined_names` | نام‌های تعریف‌شدهٔ سطح‌بالای مقصد import |
| ۹۴۱-۹۴۸ | `_module_target` | نگاشت ماژول هم‌ریشه به مسیر posix؛ None برای بیرونی |
| ۹۵۱-۹۹۸ | `_missing_local_names` | گیت نام‌ها با fallback زیرماژول (`from backend import services`) |
| ۱۰۰۱-۱۰۴۷ | `_undefined_module_names` | گیت «کلاس B»: نام‌های Load ماژول-سطح بدون bind (dunder/builtin معاف) |

## ۷) بازبینی سخت‌گیرانه

۱. **executor.py:۸۸۹-۸۹۲ — false positive گیت نسبی برای from-import پرانتزی.** `from . import (a, b)` توسط `_RELATIVE_IMPORT` می‌گیرد `group(3) = "(a, b)"` و شاخهٔ else آن را با `names.split(",")` می‌شکند ⇒ targetهای `"(a"` و `"b)"` ⇒ `exists("(a.py")` همیشه False ⇒ «missing module» قلابی، FAILED شدن فایل سالم و halt کل بخش در checkpoint. پارس AST در `_missing_local_names` همین سناریو را درست می‌فهمد؛ شاخهٔ regex این خیر. پرهزینه‌ترین یافتهٔ سند.
۲. **executor.py:۸۵۲-۸۵۴ — کوربودن گیت ساده به import چندتایی.** `_PLAIN_IMPORT` به `$` لنگر است و `[\w.]*` کاما نمی‌پذیرد ⇒ `import a.b, c.d` اصلاً match نمی‌شود و از گیت می‌گذرد (همان خانوادهٔ حفره‌ای که خط ۸۵۰-۸۵۱ فیکس‌اش را شرح می‌دهد، برای فرم multi-import باز مانده).
۳. **executor.py:۳۱۳-۳۱۵ — AnnAssign بدون value هم bind حساب می‌شود.** `x: SomeType` (فقط annotation) در زمان اجرا `x` را bind نمی‌کند ولی `_module_level_binds` آن را bound می‌گیرد ⇒ false negative در گیت کلاس B (نامِ مصرف‌شده که فقط annotation-only تعریف «شده» فیلتر می‌شود).
۴. **executor.py:۱۰۳۲-۱۰۴۶ — annotationها و بدنهٔ lambda به‌عنوان بار import-time.** نام‌های Load درون annotation ماژول-سطح و بدنهٔ lambda (که فقط هنگام call ارزیابی می‌شود) گیت می‌شوند؛ با `from __future__ import annotations` در فایل تولیدشده، نامِ فقط-annotationی ⇒ false positive؛ lambda با متغیرِ خارجیِ دیربند ⇒ false positive محافظه‌کار.
۵. **executor.py:۱۰۳۲-۱۰۳۷ — def/class به‌کلی رد می‌شوند.** نام‌های درون آرگومان‌های decorator (`@bp.route(app_settings["path"])`) و مقادیر default (`def f(x=app_settings)`) در import اجرا می‌شوند ولی هیچ گیتی نگاه‌شان نمی‌کند (گیت decorator فقط ریشهٔ `Name` را می‌بیند). کامنت «the decorator gate owns those» فقط نیمی از ماجرا را پوشش می‌دهد.
۶. **executor.py:۹۷۱-۹۷۴ + ۹۴۵-۹۴۷ — نام‌های import نسبیِ ماژول‌دار گیت نمی‌شوند.** `from .services import BlogQueryService` (level=1, module="services") در `_missing_local_names` به `_module_target("services", …)` می‌رسد که ریشه‌اش ≠ `project_pkg` ⇒ None ⇒ رد. گیت نام‌ها در عمل فقط برای import مطلقِ هم‌ریشه فعال است؛ همان حفرهٔ `class Admin` در مسیر نسبی باز است (گیت ماژولِ regexی فقط وجود فایل را می‌بیند).
۷. **executor.py:۸۰۷-۸۱۳ — `_note_todo` بدون dedupe.** هر FAILED/FLAWED در هر resume یک مدخل تازه append می‌کند؛ فایلی که دو بار (دو resume) شکست بخورد دو مدخل همسان در `todo` می‌گذارد و `report()["todo"]` (مصرف session/کاربر) را شلوغ می‌کند. `_record_audit` برعکس با کلید `check` یکتا می‌کند — ناسازگاری دو نویسندهٔ همان دفتر.
۸. **executor.py:۵۷۰-۵۷۲ + ۵۰۱-۵۰۲ — SKIPPED هرگز از حلقه خارج نمی‌شود.** دستور SKIPPED نه DONE است نه مشمول سقف attempts؛ در هر resume دوباره dispatch و دوباره SKIPPED می‌شود (بدون کال مدل، ولی با `_save` و `_step` تکراری) و `note`اش بازنویسی می‌شود. بی‌ضرر ولی کورکمانه؛ `complete` را هم مانع نمی‌شود چون status مخصوص خودش را دارد.
۹. **executor.py:۵۱۷-۵۱۸، ۶۱۴، ۶۶۹، ۷۲۳، ۷۶۱-۷۶۵ — دسترسی مستقیم به کلیدهای قراردادی.** `instruction['addr'/'op'/'label']`، `instruction["section"]` و `i["label"]` با `[]` خوانده می‌شوند؛ program دست‌ساز/ناقص ⇒ `KeyError` بی‌پیچش در `ExecutionError` (تنها گاردها `_load` و `_todo` هستند).
۱۰. **executor.py:۹۴۱ — پارامتر مرده.** `relative` در `_module_target` در بدنه استفاده نمی‌شود (میراث دورانی که ریشهٔ پکیج per-file مشتق می‌شد — همان که `_project_pkg` فیکسش کرد).
۱۱. **executor.py:۸۸۷، ۸۹۲ — ترکیب `os.path.join`/`os.path.dirname` با مسیرهای posixِ program.** روی ویندوز جداکنندهٔ `\` به targetها می‌چسبد و `editor.exists("backend\\x.py")` با مسیرهای `fs:` ناساز می‌شود (در لینوکس بی‌اثر؛ بدهی پرتابل‌پذیری).
۱۲. **executor.py:۱۵۳-۱۵۹، ۳۴۳-۳۴۶، ۹۲۴-۹۲۷، ۱۰۱۶-۱۰۱۹ — شکار ناقص استثناهای پارس.** فقط `SyntaxError`/`ValueError`/`JSONDecodeError` گرفته می‌شوند؛ `RecursionError`/`MemoryError` روی ورودی پاتولوژیک مدل بدون wrap بالا می‌آید و build را به‌صورت خطای غیرمعمول (نه FAILED ثبت‌شده) می‌اندازد.
۱۳. **executor.py:۱۸۲-۱۸۶ — سقف برش ۳۰ خطی.** فایلی که خرابی‌اش عمیق‌تر از ۳۰ خط آخر است، همان‌طورِ خراب برمی‌گردد ⇒ fatal ⇒ retry؛ عمدی ولی ارزش ذکر (هزینهٔ یک کال برای فایل‌های بزرگ خراب).
۱۴. **executor.py:۷۳۲-۷۵۹ — پیش‌فرض ترتیب‌بندی بخش‌ها.** گیت import هر `.py` را فقط در برابر دیسکِ لحظهٔ checkpoint می‌سنجد؛ اگر کامپایلر ماژولی را در بخش بعدی برنامه‌ریزی کرده باشد و فایل فعلی به آن import بزند، false positive می‌گیرد. صحت گیت به تضمین ترتیب وابستگی در `compiler_engine` گره خورده است (در این فایل تضمینی نیست).
۱۵. **executor.py:۲۶۳-۲۶۸ — assertions زیررشته‌ای حساس به حرف/فاصله.** assertion با قالب نقل‌قول/فاصلهٔ متفاوت با کد تولیدی ⇒ FLAWED ناخواسته + یک retry پولی؛ heuristic مستند در docstring ولی ریسک false positive واقعی است.
۱۶. **executor.py:۵۵۶-۵۶۴ — `int(est_tokens)` بدون گارد.** `est_tokens` رشته‌ای غیرعددی ⇒ `ValueError` خارج از قرارداد خطای ماژول (کامپایلر فعلاً int می‌گذارد).
یافت‌های کد مرده/TODO متنی: مورد ۱۰ تنها کدِ مرده است؛ TODO صریح در فایل وجود ندارد (جست‌وجوی `TODO/FIXME/XXX` بی‌نتیجه). ریسک امنیتی: مسیر نوشتن از program.jsonِ کامپایلر می‌آید نه از پاسخ مدل (model فقط محتوا کنترل می‌کند)؛ محتوای مدل verbatim داخل پروژه اجرا خواهد شد که ذات محصول است، نه اشکال این لایه. قفل/همروندی: `run` تک‌نخ‌انداز فرض شده است؛ توقف با pollingِ `job.stopping` بین دستورها (نه وسط یک دستور) — هم‌سو با `jobs.py:21`.

## ۸) اتصال‌ها

**چه کسانی این فایل را import/فراخوانی می‌کنند (Grep در src/ و tests/):**

| مصرف‌کننده | خط | دقیقاً چه |
|---|---|---|
| `src/lazarus/modules/session.py` | ۳۷ | `from . import executor, jobs, live_edit, projects, toolchain` |
| `src/lazarus/modules/session.py` | ۸۹۷ | `report = executor.Executor(project, job=job).run()` در `_start_build`؛ مصرف `report["halted"/"pending"/"failed"/"flawed"]` در ۹۰۳-۹۱۴ |
| `src/lazarus/web/app.py` | ۳۶۶ | `from ..modules.executor import ExecutionError` (ترجمه به خطای دوستانه) |
| `src/lazarus/modules/repair.py` | ۴۰۴ | `from .executor import check_file, extract_code` — اعتبارسنجی rewrite با همان قرارداد نوشتن اول |
| `src/lazarus/modules/repair.py` | ۴۷۶ | `from .executor import _target_of` |
| `src/lazarus/modules/live_edit.py` | ۱۶۶ | `from .executor import extract_code` (برش پاسخ edit) |
| `src/lazarus/modules/runtime_agent.py` | ۱۸۸ | `from .executor import extract_code` |
| `src/lazarus/modules/__init__.py` | ۱۰، ۱۶ | اشارهٔ docstring: «executor — running a compiled program»; هیچ re-exportی نیست |
| `tests/test_executor.py` | ۲۰ | `from lazarus.modules import executor, projects` — تست رفتاری کامل (resume، سقف verify، plan/at، `_target_of`) |
| `tests/test_executor_gates.py` | ۲۱-۲۶ | `_missing_local_imports`، `_missing_local_names`، `_undefined_decorators`، `_undefined_module_names` — هر چهار حفرهٔ تاریخی گیت‌ها با probe |
| `tests/test_extract.py` | ۱۴ | `check_file`، `extract_code` — پوشش برش/بازرسی |
| `tests/test_web.py` | ۸۴۹ | `ExecutionError` (قرارداد T5.4 خطاهای شناخته‌شده) |
| `tests/test_session.py` | ۷۷۷ | `patch.setattr(S.executor, "Executor", Dead)` — تست resume بعد از مرگ executor |
| `tests/conftest.py` | ۲-۱۱۴ | StubModel طراحی‌شده برای حلقهٔ executor (پاسخ‌های چندفرمتی با `_STARTERS`-سازگار) |

**این فایل چه چیزهایی را مصرف می‌کند:**
- `engine.assembler.assemble` (خط ۹۸۴ آن فایل) و کلاس `Prompt` (NamedTuple با override `__len__`، خط ۵۲-۷۵) — در `_prompt_for`/`_emit`.
- `engine.lib`: `ask_ai` (پیش‌فرض `self.ask`)، `AIError` (شکار در `run:526`)، `extract_json` (در `_verify:667`).
- `engine.profiles`: `get` و `DEFAULT` (`engine/profiles/__init__.py:20,33`).
- `engine.editor.Editor`: `create/overwrite/extend/exists/read/read_or_none/files`؛ `EditorError` شکار در `run:522`.
- `modules.projects`: `read_json`/`write_json`.
- قرارداد duck-typed `jobs.Job`: `log`/`step`/`plan`/`at`/`stopping` — بدون import.

## بسته‌شدن CMP-UI-001 (PR #54)

دو مکانیزم تازه: (۱) `_materialize_ui_package` پیش از حلقهٔ دستورها در `run()` پکیج ۳۰فایلی primitiveها را می‌نویسد — idempotent و resume-safe (فایل موجود بازنویسی نمی‌شود؛ پروفایل بدون پکیج no-op)؛ (۲) گیت `_ui_import_gate` در `_checkpoint` — دوقلای jsx گیت import پایتون با همان حسابداری attempts؛ regex `_UI_IMPORT`/`_UI_BARREL` و helper ماژولی `_missing_ui_imports` هر import از پکیج frozen را به فایل واقعی روی دیسک resolve می‌کنند و سوراخ primitive کل سکشن را FAILED می‌کند. شمارش فایل‌های اجرای کامل در `test_executor` از ۶۱ به ۹۱ رفت (۳۰ فایل موتوری).

## بسته‌شدن یافتهٔ RUN-REARM-009 — خودترمیمیِ دستورالعمل‌های stuck در هر build (۲۰۲۶-۱۰-۱۸، commit 0e97722)

`MAX_ATTEMPTS=2` تا دیروز «حکم ابدی» بود: دستورالعملی که در دو build شکست خورده بود (مثلاً gate failure ناشی از 503 ناپایدار پرووایدر) در `run()` برای همیشه skip می‌شد — «failed N times, not attempting again» — و خروجی با حفرهٔ دائمی منتشر می‌شد؛ شاهد میدانی: باندل کاربرِ site-5fb78b8e با ۸ failed + ۲ flawed که هیچ‌وقت retry نشدند و backend غیرقابل‌بوت را تحویل داد. از این commit، `run()` در ابتدای هر build (پس از `_reload_artifacts`، پیش از حلقه) `_rearm_stuck_instructions()` را صدا می‌زند: هر دستور FAILED/FLAWED با attempts≥MAX به 0 برمی‌گردد، شمارش‌شان لاگ می‌شود و program.json همان‌جا ذخیره می‌شود. سمنتیک جدید: **سقف attempts بودجهٔ یک build است، نه محکومیت跨build** — هر build جدید دقیقاً یک attempt تازه به هر stuck می‌دهد؛ درون همان build تغییری نکرده (هزینهٔ هر فایل حداکثر یک attempt) و feed note قبلی در `_emit` به‌عنوان correction به پرامپت می‌رود پس retry باهوش‌تر از تلاش اول است. تست قرارداد قدیمی `test_an_unreadable_audit_counts_toward_the_attempt_cap` به `test_an_unreadable_audit_is_bounded_per_build_and_heals_across_builds` بازنویسی شد (run سوم اکنون دقیقاً len(verifies) صدا می‌زند) و سه پروب جدید در `tests/test_run_rearm_009_selfheal.py` قرارداد را قفل می‌کنند: درمان با build بعدی، یک attempt در هر build حتی در شکست مکرر (الگوی 1→2→re-arm→1)، و دست‌نخوردن وضعیت/attempts بقیهٔ دستورالعمل‌ها. دروازه‌ها: pytest 810 passed/2 skipped، test_runner --offline 221/221 صفر کال API.

## پیوست SELF-HEAL (۲۰۲۶-۱۰-۱۸ · PR #73 · merge d1db6d3cf)

> مکمل مستند بالا پس از رگرسیون SELF-HEAL-011 (rollback بیلد سقط‌شده).

| تغییر | جایگاه | قرارداد |
|---|---|---|
| snapshot پیش از اجرا | `run()` — `prestate` | پیش از حلقه، محتوای `read_or_none` هر target (`_target_of`) در یک dict ذخیره می‌شود؛ بدون کال مدل، هزینهٔ ناچیز. |
| wrap حلقه | `run()` → `_run_loop()` | حلقهٔ دستورالعمل‌ها به `_run_loop` منتقل شد؛ `run` آن را در try/except `lib.AIError` می‌پیچد؛ در سقط: `_rollback_aborted_run(prestate)` → `_save()` → re-raise. |
| rollback | `_rollback_aborted_run()` | فقط فایل‌های دستورالعمل‌های non-DONE که «این اجرا» تغییرشان داده (current != prestate): حذف اگر پیش از اجرا نبوده، overwrite/create اگر بوده؛ `status` پاک می‌شود تا build بعدی دوباره اجرا کند. کار DONE دست‌نخورده می‌ماند (ارزانیِ resume پس از بهبود پرووایدر). خطای Editor در rollback: status حفظ + note «rollback failed» — درخت مشکوک صادقانه علامت می‌خورد. |
| تست‌ها | `tests/test_self_heal_rollback.py` | سقط بدون رهاکردن خرابه؛ resume فایلِ pre-existing را byte-identical برمی‌گرداند؛ build سالم هیچ چیزی را برنمی‌گرداند (flawed عادی سر جایش). |

## savepoint هر-دستورالعمل برای مسیر EditorError — اتحاد SELF-HEAL (PR #75، ۲۰۲۶-۱۰-۱۸)

ادغام دو مکانیزم مکمل: سمت AIError همان rollbackِ prestate سطح run (PR #73)؛ سمت EditorError هر دستورالعمل بین `mark = editor.mark()` و `_revert(mark)` براکتی شد — نوشته‌های نیمه‌تمامِ تلاشی که با EditorError می‌میرد به‌عنوان یک واحد برمی‌گردد («rolled back …» در لاگ) در حالی که حلقه به دستورالعمل بعدی می‌رود. `_revert` best-effort است: شکست rollback خودش (بکاپ پیراسته‌شده) لاگ و note می‌شود، هرگز خطای اصلی را نمی‌پوشاند و نیمه‌برنمی‌گرداند (revert_to همواره واحدِ دستورالعمل است). تست: `tests/test_executor_rollback.py` (۳ پروب).
