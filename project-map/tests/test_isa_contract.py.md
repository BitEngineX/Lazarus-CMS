# مستند کامل فایل `tests/test_isa_contract.py`

> تولیدشده در بازبینی عمیق ۴-عاملی LAZARUS · commit 00c699e · tag v5.13.3 · 2026-10-16

## ۱) شناسنامه

| ویژگی | مقدار |
|---|---|
| مسیر | `tests/test_isa_contract.py` |
| تعداد خطوط | 96 (`wc -l`) |
| حجم | 4860 بایت (`stat -c %s`) |
| نوع فایل | پایتون — ماژول تست pytest |
| جایگاه در پکیج | `tests/` — قراردادسنج لایهٔ ISA در پایپ‌لاین کامپایل |
| نقش یک‌خطی | اثبات اینکه قراردادی که کامپایلر ادعا می‌کند (docstring خودِ فایل: «The ISA contract the compiler claims must be the contract it enforces») همان چیزی است که validator/assembler واقعاً اجبار می‌کنند |

محتوای تستی: **6 تابع تست** + 1 fixture. سه شکاف تاریخی که docstring (1-16) نام می‌برد و این فایل قفل‌شان کرده: (۱) `est_tokens` روی هر دستور صادر می‌شد ولی بیرون از `REQUIRED_FIELDS` بود؛ (۲) بلوک validation لیست `issues` را بی‌اعلام در 200 قطع می‌کرد — حالا `issue_count` و `truncated` کنار لیست می‌آیند و برنامهٔ مردود سوار خودِ `CompileError` است؛ (۳) `EMIT_UTIL` به خلاصهٔ یک‌خطی می‌افتاد در حالی که خواهرش `EMIT_SERVICE` امضاهای متد کلاس را رندر می‌کرد.

## ۲) جایگاه در معماری

این فایل روی دروازهٔ ISA → ASM می‌ایستد: `compiler_engine.compile_blueprint` برنامه را می‌سازد، `isa` قرارداد ساختاری را اجبار می‌کند (`REQUIRED_FIELDS`, `validate_instruction`) و `assembler` هر دستور را به پرامپت سیستم تبدیل می‌کند (`_declaration`). تست‌ها هر سه ضلع را هم‌زمان می‌بندند: فیلدِ الزامیِ هزینه (`est_tokens`)، صداقتِ بلوک اعتبارسنجی (`issue_count`/`truncated`/`_ISSUE_CAP=200`) و ثروت محتوایی پرامپت EMIT_UTIL. ورودی همه‌جا `reference_rom.blueprint()` است (ROM مرجع آفلاین)؛ هیچ کال AI و شبکه‌ای نیست. کسی از `src/` این فایل را صدا نمی‌زند — نقشش خالصانه نگهبان رگرسیون است و ارجاع به آن فقط در اسناد `project-map/` دیده می‌شود (بخش ۸).

## ۳) وابستگی‌ها

| واردشده | از کجا | دقیقاً برای چه |
|---|---|---|
| `copy` | stdlib (خط 18) | `copy.deepcopy` دستور [0] در :43 تا شکستن آن به برنامهٔ اصلی آسیب نزند |
| `pytest` | وابستهٔ dev (خط 20) | `@pytest.fixture` (29) و `pytest.raises(ce.CompileError)` (63) |
| `assembler` | `lazarus.engine` (خط 22) | `assembler._declaration` در :79 و :94 |
| `compiler_engine as ce` | `lazarus.engine` (خط 23) | `compile_blueprint` (:31، :64، :70، :25، :26)، `CompileError` (:63)، `_ISSUE_CAP` (:69)، `save_program/load_program/blank_program` — فقط اولی‌ها |
| `isa` | `lazarus.engine` (خط 24) | `REQUIRED_FIELDS` (:39)، `validate_instruction` (:45)، `describe` (:83، :96) |
| `profiles` | `lazarus.engine` (خط 25) | `profiles.get()` در :80 و :94 (پروفایل پیش‌فرض `flask_react_sqlite`) |
| `reference_rom` | `lazarus.engine` (خط 26) | `reference_rom.blueprint()` (زیرروال منبع واقعیت، reference_rom.py:1131) |

## ۴) ثابت‌ها و متغیرهای سطح ماژول

فایل **هیچ** ثابت یا متغیر قابل‌تغییری در سطح ماژول تعریف نمی‌کند؛ جدول زیر قراردادهای بیرونی است که تست‌ها مستقیماً لمس می‌کنند (برای مرجع):

| نام بیرونی | محل تعریف | مقدار/قرارداد | لمس در تست |
|---|---|---|---|
| `REQUIRED_FIELDS` | isa.py:280-282 | تاپل ۸ فیلدی: `addr, op, label, section, operands, reads, writes, depends_on, prompt_plan, test, est_tokens, status` (تاپل چندسطری؛ `est_tokens` در سطر دوم) | :39 |
| `_ISSUE_CAP` | compiler_engine.py:79 | `200` | :69 |
| `CompileError.program` | compiler_engine.py:1824-1826 | برنامهٔ مردود سوار روی استثنا | :66 |

## ۵) کلاس‌ها و توابع

### ۵.۱) fixture

#### `@pytest.fixture def program() -> dict` — خطوط 29-31
- **سناریو:** یک برنامهٔ کامل واقعی از ROM مرجع.
- **گام‌ها:** فراخوانی `ce.compile_blueprint(reference_rom.blueprint())` (31).
- **نکته:** scope پیش‌فرض (function) است؛ یعنی هر یک از 4 تستِ مصرف‌کننده (:42، :49، :59، :76) یک کامپایل کامل تازه می‌پردازد. `tests/conftest.py:107-118` یک fixture جلسه‌ای `reference` با همان محتوا دارد که اینجا **استفاده نمی‌شود** — ناسازگاری کوچک اما واقعی (بخش ۷).

### ۵.۲) تست‌ها — قالب: «نام | سناریو | گام‌ها | assertهای کلیدی | چه قراردادی قفل می‌شود»

| نام (خط) | سناریو | گام‌ها | assertهای کلیدی | قرارداد قفل‌شده |
|---|---|---|---|---|
| `test_the_estimate_is_a_required_field` (38-39) | شکاف ۱ — خودِ لیست فیلدها | جست‌وجوی عضویت | `"est_tokens" in isa.REQUIRED_FIELDS` | تخمین هزینه بخشی از قرارداد ساختاری دستور است، نه فیلد جایزه |
| `test_an_instruction_without_its_estimate_is_illegal(program)` (42-46) | شکاف ۱ — سمت اجبار | `deepcopy` دستور [0]؛ `pop("est_tokens")`؛ فراخوانی `isa.validate_instruction(broken)` | `"missing field 'est_tokens'" in problems` (عضویت در لیست رشته‌ای مشکلات) | validator واقعاً حذف est_tokens را illegal اعلام می‌کند — ادعا و اجرا یکی |
| `test_the_validation_block_tells_the_whole_truth(program)` (49-52) | صداقت بلوک validation | خواندن `program["validation"]` | `validation["issue_count"] == len(validation["issues"])`؛ `validation["truncated"] is (len(issues) < issue_count)` | در برنامهٔ سالم: شمارنده == طول لیست و `truncated` دقیقاً false است |
| `test_a_flood_of_problems_is_reported_truncated_not_hidden(program, monkeypatch)` (59-69) | شکاف ۲ — کلاهک 200 باید خودش را اعلام کند | `monkeypatch.setattr(ce.isa, "validate_program", lambda insts: [f"problem {i}" for i in range(250)])` (61-62)؛ `pytest.raises(ce.CompileError)` دور `ce.compile_blueprint(reference_rom.blueprint())` (63-64) | `raised.value.program["validation"]["issue_count"] == 250`؛ `truncated is True`؛ `len(issues) == ce._ISSUE_CAP` (66-69) | لیست در 200 بریده می‌شود، شمار کل 250 و پرچم `truncated` صادق می‌ماند و برنامهٔ مردود روی خود استثنا سوار است (compiler_engine.py:1814-1826) |
| `test_a_util_class_renders_its_method_signatures(program)` (76-83) | شکاف ۳ — EMIT_UTIL هم‌تراز EMIT_SERVICE | یافتن اولین دستور با `op=="EMIT_UTIL"` با `next(...)` (78)؛ فراخوانی `assembler._declaration(util, reference_rom.blueprint(), program["symbols"], profiles.get())` (79-80) | `"class SlugMaker:" in text`؛ `"slugify" in text`؛ `isa.describe("EMIT_UTIL") not in text` (81-83) | پرامپت util امضاهای کلاسِ اعلام‌شده در بلوپرینت را می‌بیند، نه خلاصهٔ یک‌خطی |
| `test_a_util_the_blueprint_does_not_declare_does_not_fabricate_a_class()` (86-96) | ضد-ساختگی: util اعلام‌نشده نباید کلاس از خود بسازد | ساخت دستور دستی `{"op": "EMIT_UTIL", "label": "backend.util.enums", "section": "backend", "addr": 0, "operands": {}, "reads": [], "writes": [], "depends_on": [], "prompt_plan": {}, "test": {}, "est_tokens": 0, "status": "pending"}` (89-93)؛ فراخوانی `_declaration` با blueprint و symbols **خالی** (94) | `"class enums" not in text`؛ `isa.describe("EMIT_UTIL") in text` (95-96) | برای utilی که بلوپرینت کلاسی برایش اعلام نکرده، فقط ثابت‌ها/خلاصهٔ واقعی نوشته می‌شود — سرنخ گمراه‌کنندهٔ `class enums:` ممنوع |

**helper/کلاس کمکی دیگری وجود ندارد** — فایل عمداً بدون بذر ساختگی است و همه‌جا به ROM مرجع تکیه می‌کند (استثنا: دستور دستی :89-93 که خودش بذر منفی است).

## ۶) پوشش ترتیبی فایل

| خطوط | چه چیزی هست | چرا لازم است |
|---|---|---|
| 1-16 | docstring: بیانیهٔ مأموریت + فهرست سه شکاف قفل‌شده (est_tokens، کلاهک 200، EMIT_UTIL) | زمینهٔ هر شش تست؛ هر پاراگراف به یکی از گروه‌های بنردار نگاشت است |
| 18-26 | importها (`copy`, `pytest`, پنج ماژول `lazarus.engine`) | دسترسی به تولیدکننده (ce)، اجبارکننده (isa)، رندرکننده (assembler)، پروفایل و ROM |
| 29-31 | fixture `program` | برنامهٔ واقعی از `reference_rom.blueprint()` برای 4 تست |
| 34-36 | بنر «est_tokens is part of the contract, not a bonus field» | سرفصل شکاف ۱ |
| 38-39 | `test_the_estimate_is_a_required_field` | عضویت در REQUIRED_FIELDS |
| 42-46 | `test_an_instruction_without_its_estimate_is_illegal` | اجبار در validate_instruction |
| 49-52 | `test_the_validation_block_tells_the_whole_truth` | صداقت بلوک در حالت سالم |
| 55-57 | بنر «The 200-issue cap admits itself» | سرفصل شکاف ۲ |
| 59-69 | `test_a_flood_of_problems_is_reported_truncated_not_hidden` | کلاهک + truncated + program روی CompileError |
| 72-74 | بنر «EMIT_UTIL declares what the blueprint declares» | سرفصل شکاف ۳ |
| 76-83 | `test_a_util_class_renders_its_method_signatures` | امضاها در پرامپت util |
| 86-96 | `test_a_util_the_blueprint_does_not_declare_does_not_fabricate_a_class` | ضد-ساختگی کلاس |

پوشش از خط 1 تا 96 بدون شکاف.

## ۷) بازبینی سخت‌گیرانه

1. **:30-31 — fixture function-scoped در برابر `reference` جلسه‌ای.** 4 تست `program` را می‌خواهند → 4 کامپایل کامل تکراری در هر اجرا؛ `tests/conftest.py:107-118` دقیقاً برای همین «پرداخت یک‌بار، deep-copy در هر تست» نوشته شده و این فایل از آن استفاده نمی‌کند. هزینه کم (per conftest docstring ~0.1s) ولی ناسازگاری الگو با بقیهٔ سوئیت.
2. **:61-62 — monkeypatch از مسیر `ce.isa.validate_program`.** این پچ فقط وقتی اثر دارد که `compiler_engine` در نقطهٔ فراخوانی از صفت ماژول `isa` استفاده کند (`isa.validate_program(insts)`)؛ اگر روزی به `from .isa import validate_program` ریفکتور شود، پچ بی‌اثر می‌شود، validator واقعی روی برنامهٔ سالم `[]` برمی‌گرداند و `pytest.raises` با شکست آشکار می‌میرد — یعنی تست به‌طور ضمنی «سبک فراخوانی» را هم قفل می‌کند (شکنندگی قراردادی آگاهانه، اما نامستند).
3. **:69 — وابستگی به ثابت خصوصی `ce._ISSUE_CAP`.** طول لیست را با همان ثابتی می‌سنجد که تولید می‌کند؛ اگر کلاهک بدون تغییر این ثابت هاردکد شود، تست کور می‌شود (اقتضا: به‌جای 200 literal، خود ثابت خوانده می‌شود — بدهی کم).
4. **:78 — `next(...)` بدون default.** اگر ROM مرجع روزی دستور `EMIT_UTIL` نداشته باشد، تست با `StopIteration` (بازنمایی بی‌پیام pytest) می‌میرد نه با assert معنادار.
5. **:83 — assert منفی مبتنی بر واژگان.** `isa.describe("EMIT_UTIL") not in text` فقط تا جایی معتبر است که جملهٔ خلاصه با متن امضاها اشتراک کافی نداشته باشد؛ تغییر صرفِ واژگان `describe` می‌تواند این گیت را بی‌اثر یا کاذب‌مثبت کند.
6. **:89-93 — دیکشنری دستیِ دستور، رونوشتِ ساختارِ `REQUIRED_FIELDS`.** اگر `_declaration` روزی فیلد تازه‌ای را بخواند (مثلاً `prompt_plan` عمیق‌تر)، این بذر `KeyError` می‌دهد؛ تست اجبار REQUIRED_FIELDS را روی این بذر اعمال نمی‌کند چون `validate_instruction` صدا نمی‌شود — پوشش شکاف ۱ فقط با بذرِ واقعی (:43) است.
7. **پوشش‌نمایده:** هیچ تستی `issue_count`/`truncated` را در حالتِ **مردودِ واقعی** (بدون پچ validator) نمی‌سنجد؛ سناریوی flood فقط با جایگزینی کامل validator شبیه‌سازی می‌شود و مسیر `problems` واقعیِ بلند (که از :1805 به بعد ساخته می‌شود) پوشش ندارد.

## ۸) اتصال‌ها

**این فایل چه می‌خواند/فرا می‌خواند:**
- `lazarus.engine.compiler_engine` — `compile_blueprint` (:1692، امضای `bp, *, profile_name=profiles.DEFAULT`)، `CompileError` (:82، حمل `program` در :1824-1826)، `_ISSUE_CAP` (:79)، بلوک validation (:1814-1819).
- `lazarus.engine.isa` — `REQUIRED_FIELDS` (:280-282)، `validate_instruction` (:285)، `describe` (:569).
- `lazarus.engine.assembler` — `_declaration(instruction, blueprint, symbols, profile)` (:689).
- `lazarus.engine.profiles` — `get()` (`profiles/__init__.py:33`) و `DEFAULT` (:20 = `flask_react_sqlite.NAME`).
- `lazarus.engine.reference_rom` — `blueprint()` (:1131).
- `tests/conftest.py` — فقط هم‌نشینی الگویی؛ fixture `reference` آن مصرف نمی‌شود.

**چه کسانی این فایل را مصرف می‌کنند:**
- در `src/`: هیچ (طبیعی برای تست).
- در `tests/`: هیچ import مستقیمی از این فایل وجود ندارد.
- ارجاع متنی: فقط اسناد همین بازبینی — `project-map/src/lazarus/engine/isa.py.md`، `project-map/src/lazarus/engine/assembler.py.md`، `project-map/src/lazarus/engine/reference_rom.py.md` (و `projects.py.md` به یکی از دو فایل قراردادی ارجاع دارد). اجرای آن از طریق جمع‌کنندهٔ pytest و CI انجام می‌شود.
