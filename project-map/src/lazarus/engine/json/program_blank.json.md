# مستند کامل فایل `src/lazarus/engine/json/program_blank.json`

> تولیدشده در بازبینی عمیق ۴-عاملی LAZARUS · commit 00c699e · tag v5.13.3 · 2026-10-16

## ۱) شناسنامه

| ویژگی | مقدار |
|---|---|
| مسیر | `src/lazarus/engine/json/program_blank.json` |
| تعداد خطوط واقعی | ۳۲ (`wc -l`) — بایت: ۵۳۰ |
| نوع فایل | JSON دادهٔ ایستا (قالب خالی؛ بدون کامنت، بدون ترتیب‌حساسیت اجرایی) |
| جایگاه در پکیج | داخل `engine/json/` کنار دو خواهرش `proposal_blank.json` (schema_version 2) و `blueprint_blank.json` (schema_version 1) — هر سه با الگوی مصرف مشترک `paths.template(...)` + تابع `blank_*` |
| نقش یک‌خطی | اسکلت رسمیِ «برنامهٔ ISA خالی»؛ هر program.json تولیدی compiler از deep-fresh-load همین شکل آغاز می‌شود |

## ۲) جایگاه در معماری

این فایل یکی از سه قالب شپیپ‌شدهٔ موتور است که مرز template/artifact آن در `engine/paths.py` کشیده شده (paths.py:26-27: `TEMPLATE_DIR = PACKAGE_DIR/json`). تنها نقطهٔ اتصال کد: `compiler_engine.py:64` — `BLANK_PATH = paths.template("program_blank.json")` — و تابع `blank_program()` (compiler_engine.py:91-93) آن را با `json.load` تازه بار می‌کند؛ چون `json.load` هر بار شیء جدید می‌سازد، جهش‌های بعدی به قالب آسیب نمی‌زند و نیاز به deepcopy منتفی است. `compile()` در خط ۱۷۸۷ با `program = blank_program()` شروع می‌کند و compiler محتویات source/target/overrides/gaps/cycles/synthesized/symbols/instructions/todo/stats/validation را همان‌جا پر می‌کند. در پایپ‌لاین، این فایل ورودگاه لایهٔ ISA است: خروجی مرحلهٔ Blueprint به دست compiler_engine به «برنامهٔ دستورالعمل» تبدیل می‌شود که assembler و executor مصرف می‌کنند؛ وضعیت `validation.status = "not run"` یعنی هنوز `validate_program` روی آن اجرا نشده.

## ۳) وابستگی‌ها

فایل غیر-py است؛ ارجاع‌های مفهومی:

| ارجاع | از کجا | دقیقاً برای چه |
|---|---|---|
| `paths.template("program_blank.json")` → `BLANK_PATH` | `compiler_engine.py:۶۴` | تنها مصرف‌کنندهٔ کد؛ ثابت مسیر قالب |
| `blank_program()` | `compiler_engine.py:۹۱-۹۳` | `open(BLANK_PATH) + json.load` — بازگشت dict تازه |
| `compile()` | `compiler_engine.py:۱۷۸۷` | نقطهٔ آغاز پرکردن program از قالب |
| `_ISSUE_CAP` | `compiler_engine.py:۷۷-۷۹` | معنای `validation.truncated` (فهرست issues بیش از ۲۰۰ بریده می‌شود) |
| `COMPILER_VERSION = 1` | `compiler_engine.py:۶۷` | مقداری که بعداً در `source.compiler_version` می‌نشیند |

## ۴) ثابت‌ها و متغیرهای سطح ماژول (کلیدها)

برای JSON: هر کلید با نوع و معنا. مقدار همهٔ placeholderها «خالی/صفر/null» است و مقصد پرشدن در compile:

| کلید | نوع | مقدار در قالب | معنا و اثر |
|---|---|---|---|
| `schema_version` | `int` | `1` | نسخهٔ شمای program؛ خواهر Proposal نسخهٔ ۲ دارد (proposal_blank.json:2) — دو شمای مستقل، نه drift |
| `source` | `object` | `{...}` | مبدأ برنامه |
| `source.blueprint_path` | `null` → `str` | `null` | مسیر blueprint ورودی که برنامه از آن کامپایل شد |
| `source.project_name` | `null` → `str` | `null` | نام پروژه |
| `source.compiler_version` | `null` → `int` | `null` | نسخهٔ کامپایلر (`COMPILER_VERSION=1`) هنگام تولید |
| `target` | `object` | `{...}` | پروفایل هدف |
| `target.profile` | `null` → `str` | `null` | نام پروفایل (مثلاً `flask_react_sqlite_quick`) — `assembler.py:1000/1176` با آن `profiles.get` می‌کند |
| `target.stack` | `object` | `{}` | توضیح استک از `profile.describe()["stack"]` |
| `target.frozen` | `array` | `[]` | فایل‌های frozen پروفایل (TOKENS_FILE/UI_CONTRACT_FILE) |
| `overrides` | `array` | `[]` | ریمپ‌های ثبت‌شده (مثل remap نوع‌ها) — «overrideی که کسی نبیند از باگ تفکیک‌ناپذیر است» (فلسفهٔ پروفایل) |
| `gaps` | `array` | `[]` | شکاف‌های تشخیص‌داده‌شدهٔ blueprint هنگام کامپایل |
| `cycles` | `array` | `[]` | وابستگی‌های چرخه‌ای یافته‌شده |
| `synthesized` | `array` | `[]` | اعضای ساختِ کامپایلر (بدون معادل مستقیم در blueprint) |
| `symbols` | `object` | `{}` | جدول نمادها (map نام → تعریف) |
| `instructions` | `array` | `[]` | **بدنهٔ اصلی**: فهرست دستورالعمل‌های ISA (op/args/checks) |
| `todo` | `array` | `[]` | موارد TODO ثبت‌شدهٔ برنامه |
| `stats` | `object` | `{...}` | شمارنده‌های خلاصه |
| `stats.instructions` | `int` | `0` | تعداد دستورالعمل‌ها (بعداً `len(instructions)`) |
| `stats.files` | `int` | `0` | تعداد فایل‌های هدف |
| `stats.checks` | `int` | `0` | تعداد checkها |
| `stats.est_tokens` | `int` | `0` | تخمین توکن prompt (بعداً جمع `est_tokens` دستورها — compiler_engine.py:۱۸۱۲؛ `_estimate` ذی‌نقش در split) |
| `validation` | `object` | `{...}` | بلوک اعتبارسنجی |
| `validation.status` | `str` | `"not run"` | وضعیت اجرای `validate_program`؛ رشتهٔ جادویی مشترک با دو قالب دیگر |
| `validation.issues` | `array` | `[]` | فهرست مشکل‌ها (با سقف `_ISSUE_CAP=200`) |
| `validation.issue_count` | `int` | `0` | شمار واقعی مشکل‌ها حتی پس از برش (compiler_engine.py:۱۸۱۷) |
| `validation.truncated` | `bool` | `false` | آیا فهرست issues بریده شد (compiler_engine.py:۱۸۱۸: `len(problems) > _ISSUE_CAP`) |

## ۵) کلاس‌ها و توابع

ندارد — فایل دادهٔ ایستاست. (گزارش‌دهی اجباری بند قالب: هیچ کلاس/تابعی درون JSON تعریف نمی‌شود؛ رفتار مصرف آن در `blank_program()`/`compile()` compiler_engine.py است.)

## ۶) پوشش ترتیبی فایل

| خطوط | چه چیزی هست | چرا لازم است |
|---|---|---|
| ۱ | `{` | آغاز شیء ریشه |
| ۲ | `"schema_version": 1` | نسخهٔ شمای program (سمت‌خوان: load_program فقط «dict با instructions» را چک می‌کند — compiler_engine.py:۹۶-۱۰۱) |
| ۳-۷ | `source` با سه null | مبدأ: blueprint_path / project_name / compiler_version — ثبت ردیابی به عقب |
| ۸-۱۲ | `target` با profile/stack/frozen | پروفایل هدف؛ مصرف assembler برای انتخاب قواعد |
| ۱۳-۱۶ | `overrides`, `gaps`, `cycles`, `synthesized` | چهار فهرست شفافیتِ تغییرات کامپایلر نسبت به blueprint |
| ۱۷ | `symbols: {}` | جدول نمادها |
| ۱۸ | `instructions: []` | بدنهٔ ISA — جای دستورالعمل‌ها |
| ۱۹ | `todo: []` | TODOهای ثبت‌شده |
| ۲۰-۲۵ | `stats` با چهار صفر | شمارنده‌ها: instructions/files/checks/est_tokens |
| ۲۶-۳۱ | `validation` با status/issues/issue_count/truncated | بلوک اعتبارسنجی با پیش‌فرض «اجرا نشده» |
| ۳۲ | `}` (و newline) | بستن ریشه |

## ۷) بازبینی سخت‌گیرانه

1. **program_blank.json:۲۷ — رشتهٔ جادویی `"not run"` بدون ثابت مشترک.** همان پیش‌فرض در `blueprint_blank.json:35` تکرار شده و در کد با fallback خام خوانده می‌شود: `blueprint_engine.py:121` (`validation.get("status", "not run")`)، `compiler_runner.py:307` (`... or "not run"`) و بازتولید در `test_runner.py:356` و `reference_rom.py:1163` — پنج مبدأ literal؛ یک تایپو در یکی از آن‌ها بی‌صدا status را معنای دیگری می‌دهد.
2. **program_blank.json:۲ در برابر proposal_blank.json:۲ — ناهم‌خوانی شمارهٔ schema (1 در برابر 2).** drift نیست (شمای Proposal جداگانه ارتقا یافته) اما هیچ مستند مشترکی نسخه‌بندی سه قالب را کنار هم نگه نمی‌دارد؛ خواننده ممکن است «1» را کهنگی بپندارد.
3. **program_blank.json:۹-۱۲ — قرارداد null-in/-out نامتقارن.** `target.profile: null` و `target.stack: {}` در قالبند، اما مصرف‌کنندهٔ assembler (`:1000`) با `(program.get("target") or {}).get("profile")` از برنامهٔ خالی `None` می‌گیرد و به `profiles.get(None)` می‌رسد که KeyError با پیام «unknown profile None» می‌دهد — مسیر خطای کم‌کیفیت اگر کسی program نیمه‌کاره را اسمبل کند (قالب عمداً خالی است؛ ریسک در مسیر misuse).
4. **program_blank.json:۲۴ — `est_tokens` بدون واحد/سقف در قالب.** معنای واقعی‌اش فقط در کد روشن است (`_estimate`، سقف split؛ compiler_engine.py:۳۳۴ «biased high on purpose»)؛ قالب هیچ اثرگذاری ندارد، صرفاً placeholder.
5. **یکپارچگی با load_program:** `load_program` (compiler_engine.py:۹۶-۱۰۱) فقط «dict بودن + داشتن کلید instructions» را می‌پذیرد؛ پس هیچ تضمین schema_version/validation برای programهای واردشده از بیرون نیست — قالبِ خالی، حداقلِ قرارداد است نه گارد.
6. **TODO/FIXME: صفر** (فایل داده است).

## ۸) اتصال‌ها

**چه چیزهایی این فایل را مصرف/ارجاع می‌کنند:**

| مصرف‌کننده | خط | چه چیزی |
|---|---|---|
| `engine/compiler_engine.py` | ۶۴ | `BLANK_PATH = paths.template("program_blank.json")` — تنها اتصال کد |
| `engine/compiler_engine.py` | ۹۱-۹۳ | `blank_program()` → `json.load(BLANK_PATH)` (dict تازه هر بار) |
| `engine/compiler_engine.py` | ۱۷۸۷ | `compile()`: `program = blank_program()` و پرکردن کلیدها |
| `engine/paths.py` | ۲۶-۲۷، ۷۴-۷۷ | تأمین `TEMPLATE_DIR`/`template()` — مسیر قالب از همین‌جا |
| `engine/assembler.py` | ۱۰۰۰، ۱۱۷۶ | خوانندهٔ `target.profile`/`target.stack` پرشده‌شده از این قالب (خود فایل را نمی‌خواند) |
| خواهران | — | `proposal_blank.json` (schema_version 2) و `blueprint_blank.json` (schema_version 1، `"not run"` در خط ۳۵) — الگوی مشترک `*_blank.json` |
| مستندات project-map | — | `compiler_engine.py.md` (BLANK_PATH و code-dead WORKBENCH کنارش) و `blueprint_blank.json.md` (الگوی مشترک BLANK_PATH/blank_*) |

**این فایل چه چیزهایی را می‌خواند:** هیچ — دادهٔ ایستا. Grep در src/ و tests/ نشان داد هیچ تستی مستقیماً به نام `program_blank` ارجاع نمی‌دهد؛ پوشش رفتاری از مسیر `blank_program()`/`compile()` در تست‌های compiler انجام می‌شود.
