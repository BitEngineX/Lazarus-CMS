# مستند کامل فایل `tests/test_extract.py`

> تولیدشده در بازبینی عمیق ۴-عاملی LAZARUS · commit 00c699e · tag v5.13.3 · 2026-10-16

## ۱) شناسنامه

| ویژگی | مقدار |
|---|---|
| مسیر نسبی | `tests/test_extract.py` |
| تعداد خطوط واقعی | ۱۵۱ خط (`wc -l`) / آخرین سطر ۱۵۱ |
| حجم | ۵۹۲۹ بایت (`stat -c %s`) |
| نوع فایل | Python — ماژول pytest (تست) |
| جایگاه در پکیج | ریشهٔ `tests/`؛ تست واحد لایهٔ استخراج/بازرسی پاسخ مدل در `src/lazarus/modules/executor.py` |
| نقش یک‌خطی | قفل‌کردن قرارداد `extract_code` («پاسخ مدل دقیقاً یک فایل می‌شود») و `check_file` (تفکیک fatal/suspect) — جایگزین `test_tools.py` قدیمی که فقط سه نوع هاردکد demo را می‌آزمود. |

## ۲) جایگاه در معماری

`extract_code` و `check_file` اولین ایستگاه پس از بازگشت کال مدل در `executor.Executor` هستند: متن خام → یک فایلِ قابل‌نوشتن (`extract_code`) → قضاوت بدون‌هزینه دربارهٔ سلامت آن فایل (`check_file`)؛ خروجی هر دو مستقیماً «راite to disk verbatim» را تعیین می‌کند و شکستشان مسیر retry را می‌سازد. docstring خط ۱–۱۱ دلیل هستیِ فایل را شفاف می‌کند: موتور ۵۸ فایل در ۸ پسوند می‌نویسد؛ سؤال دیگر «این HTML است؟» نیست، بلکه «یک `.py` از کجا شروع می‌شود و کجا تمام» است؛ حالت خرابی ثابت است — یک جملهٔ انگلیسی بالای `import` یعنی سینتکس‌ارور که «شصت کال بعد» در `pip install` دیده می‌شود (همان عبارت در docstring چک‌کننده، executor.py:235). صدا زننده: فقط runner pytest. مالکیت: **قرارداد اولویت استخراج (fence > tag > بزرگ‌ترین بلاک > extension > parser) و جداسازی مسئولیت «استخراج حفظ‌کننده» از «بازرسی قاطع»**.

## ۳) وابستگی‌ها

| واردشده | از کجا | دقیقاً برای چه |
|---|---|---|
| `pytest` | pytest | خط ۵۳/۱۰۶: دو `@pytest.mark.parametrize` |
| `extract_code`, `check_file` | `lazarus.modules.executor` | خط ۱۴: تنها دو نماد تست‌شده |
| `json` | stdlib — **داخل بدنهٔ تست** `test_trailing_prose_is_trimmed_until_json_parses` خط ۸۸ | `json.loads` برای اثبات parse-pذیری JSON بعد از حذف prose |

نکته: import داخل تابع (خط ۸۸) فقط برای تست JSON است؛ خلاف الگوی بقیهٔ فایل ولی بی‌اثر از نظر رفتاری.

## ۴) ثابت‌ها و متغیرهای سطح ماژول

| نام | نوع | مقدار/پیش‌فرض | نقش و اثر |
|---|---|---|---|
| `PY` | str (خط ۱۶) | `"import os\n\n\ndef main():\n    return True\n"` | نمونهٔ فایل پایتون سالم؛ برای فنس/بدون‌فنس/حذف prose بالایی و پایینی |
| `JSX` | str (خط ۱۷) | `"import React from 'react'\n\nexport default function App(){return null}\n"` | نمونهٔ JSX؛ برای `.jsx` در پارامتری بدون‌فنس و تست بدون-parser در `check_file` |

## ۵) کلاس‌ها و توابع

بخش‌بندی کامنت‌های فایل: `# ===== fences =====` (خط ۲۰)، `# ===== no fence: the extension decides =====` (خط ۵۱)، `# ===== trailing prose: the parser decides =====` (خط ۷۶)، `# ===== junk =====` (خط ۱۰۴)، `# ===== check_file =====` (خط ۱۲۴).

### ۵.۱) `test_fenced_python()` — خط ۲۲–۲۷

| نام | سناریو | گام‌ها | assertهای کلیدی | چه قراردادی قفل می‌شود |
|---|---|---|---|---|
| `test_fenced_python` | پاسخ با فنس ```python دور فایل، حاشیهٔ متنی بالا و پایین | ۱) reply = `"Here you go:\n```python\n{PY}```\nHope that helps!"`. ۲) `extract_code(reply, "backend/app.py")`. | ① `code.startswith("import os")` ② `"Here you go" not in code` ③ `"Hope that helps" not in code` | فنس قوی‌ترین سیگنال است و بلاکِ کامل را بی‌حاشیه برمی‌گرداند (executor.py:203–213). |

### ۵.۲) `test_unclosed_fence_still_yields_the_file()` — خط ۳۰–۳۲

| نام | سناریو | گام‌ها | assertهای کلیدی | چه قراردادی قفل می‌شود |
|---|---|---|---|---|
| `test_unclosed_fence_still_yields_the_file` | پاسخ که در سقف توکن قطع شده و فنس را نبسته | ۱) `extract_code("```python\n{PY}", "app.py")` | `.startswith("import os")` | فنس باز‌نشده هم فایل می‌دهد (regex `_FENCE` بسته‌بودن را الزامی نمی‌کند / رفتار برای cutoff). |

### ۵.۳) `test_largest_block_wins_over_a_quoted_snippet()` — خط ۳۵–۴۰

| نام | سناریو | گام‌ها | assertهای کلیدی | چه قراردادی قفل می‌شود |
|---|---|---|---|---|
| `test_largest_block_wins_over_a_quoted_snippet` | مدل اول snippet دوسطری نقل می‌کند بعد فایل واقعی را — هر دو با تگ python | ۱) reply با دو بلاک python: `"import os\n```"` سپس `{PY}` (خط ۳۷–۳۸). ۲) `extract_code(reply, "backend/app.py")`. | `"def main" in code` | قاعدهٔ «بزرگ‌ترین بلاک می‌برد» — `max(tagged or blocks, key=len(b[1]))` (executor.py:212) نه اولین بلاک. |

### ۵.۴) `test_language_tag_picks_the_right_block()` — خط ۴۳–۴۸

| نام | سناریو | گام‌ها | assertهای کلیدی | چه قراردادی قفل می‌شود |
|---|---|---|---|---|
| `test_language_tag_picks_the_right_block` | یک بلاک `bash` (pip install) کنار بلاک `python` (فایل) در یک reply | ۱) reply با بلاک bash بزرگ و بلاک python (خط ۴۵–۴۷). ۲) `extract_code(reply, "backend/app.py")`. | `.startswith("import os")` | تگ زبان بر بزرگ‌بودن مقدم است: بلاک bash بزرگ‌تر است ولی `want[".py"]={"python","py"}` فقط بلاک python را eligible می‌کند (executor.py:207–211). |

### ۵.۵) پارامتری `test_prose_above_the_file_is_dropped(target, body, first)` — خط ۵۳–۶۲

| نام | سناریو | گام‌ها | assertهای کلیدی | چه قراردادی قفل می‌شود |
|---|---|---|---|---|
| `test_prose_above_the_file_is_dropped` (۵ کیس) | بدون هیچ فنسی؛ جملهٔ خودپسند بالای فایل حذف شود و فایل از «خط آغازین نوع خودش» شروع شود | ۱) reply = `"Sure! Here is the file.\n\n{body}"`. ۲) `extract_code(reply, target)` برای ۵ جفت: `.py`→`import os`، `.jsx`→`import React`، `.json`→`{`، `.html`→`<!doctype`، `.css`→`:root` (خط ۵۴–۵۸). | `.startswith(first)` برای هر ۵ پسوند | مسیر بدون‌فنس: `_cut_preamble` با `_STARTERS` (executor.py:90–105) و regexهای آغازین هر نوع (پارامترهای دقیق در جدول ثابت‌های executor: `.html` شامل `<!doctype`، `.css` شامل `:root`). |

### ۵.۶) `test_persian_prose_above_the_file_is_dropped()` — خط ۶۵–۶۷

| نام | سناریو | گام‌ها | assertهای کلیدی | چه قراردادی قفل می‌شود |
|---|---|---|---|---|
| `test_persian_prose_above_the_file_is_dropped` | prose فارسی بالای فایل | ۱) reply = `"این فایل مدل کاربر است:\n\n{PY}"` ۲) target `backend/models/user.py`. | `.startswith("import os")` | regex `_PROSE` (executor.py:109–114) صریحاً `اینجا` و `این فایل` را prose می‌شناسد — پشتیبانی فارسیِ لایهٔ استخراج قفل می‌شود. |

### ۵.۷) `test_a_comment_is_a_file_and_not_prose()` — خط ۷۰–۷۳

| نام | سناریو | گام‌ها | assertهای کلیدی | چه قراردادی قفل می‌شود |
|---|---|---|---|---|
| `test_a_comment_is_a_file_and_not_prose` | فایل پایتون که با کامنت `# user model` شروع می‌شود | ۱) reply = `"# user model\nimport os\n"` (بدون فنس). ۲) `extract_code(reply, "backend/models/user.py")`. | `.startswith("# user model")` | ضد-حذف-بی‌مورد: خط کامنتی که `_looks_like(".py")` را پاس می‌کند (الگوی `import\s` نمی‌خورد ولی کامنت با شروع‌گرهای py؟ — مطابق starterهای `.py` که `#\s?` را می‌پذیرد) فایل است؛ docstring تست: «Cutting it would lose a line». |

### ۵.۸) `test_trailing_prose_is_trimmed_until_python_parses()` — خط ۷۸–۸۲

| نام | سناریو | گام‌ها | assertهای کلیدی | چه قراردادی قفل می‌شود |
|---|---|---|---|---|
| `test_trailing_prose_is_trimmed_until_python_parses` | prose پایانی بعد از فایل پایتون | ۱) reply = `PY + "\nThat completes the application factory.\n"` ۲) `extract_code(reply, "backend/app.py")`. | ① `"That completes" not in code` ② `code.rstrip().endswith("return True")` | `_trim_until_parses` (executor.py:170، سقف `_TRIM_LIMIT=30` سطر) prose پایانی را تا سالم‌شدن parse می‌تراشد. |

### ۵.۹) `test_trailing_prose_is_trimmed_until_json_parses()` — خط ۸۵–۸۹

| نام | سناریو | گام‌ها | assertهای کلیدی | چه قراردادی قفل می‌شود |
|---|---|---|---|---|
| `test_trailing_prose_is_trimmed_until_json_parses` | prose پایانی بعد از JSON | ۱) reply = `'{\n  "name": "app"\n}\nLet me know if you need scripts added.\n'` ۲) `extract_code(reply, "frontend/package.json")` ۳) `json.loads(code)`. | `json.loads(code)["name"] == "app"` | parse معیار پایان تراش JSON هم هست (parser دوم stdlib: `_parse_error` executor.py:161–164). |

### ۵.۱۰) `test_an_unparseable_file_is_returned_rather_than_shredded()` — خط ۹۲–۱۰۱

| نام | سناریو | گام‌ها | assertهای کلیدی | چه قراردادی قفل می‌شود |
|---|---|---|---|---|
| `test_an_unparseable_file_is_returned_rather_than_shredded` | فایل با خطای سینتکس **در میانه** (بدون prose واقعی) | ۱) `broken = "def main(:\n    pass\n"` ۲) `extract_code(broken, "app.py")`. | `extract_code(broken, "app.py").strip() == broken.strip()` | توقف تراش وقتی کمکی نمی‌کند (docstring خط ۹۴–۹۸): «خط‌بریدن تا ته» ممنوع؛ کار قضاوت به `check_file` می‌رسد که فقط به متنِ سالم‌رسیده می‌تواند دلیل بدهد. (سقف `_TRIM_LIMIT` هم نقش دارد.) |

### ۵.۱۱) پارامتری `test_empty_replies_yield_nothing(reply)` — خط ۱۰۶–۱۰۸

| نام | سناریو | گام‌ها | assertهای کلیدی | چه قراردادی قفل می‌شود |
|---|---|---|---|---|
| `test_empty_replies_yield_nothing` (۳ کیس) | پاسخ خالی، `None`، فقط whitespace | `extract_code(reply, "app.py")` برای `["", None, "   \n  \n"]`. | `== ""` در هر سه | گارد خط ۱۹۹–۲۰۰ executor (`if not reply: return ""`) + پاک‌سازی whitespace صرف (خط ۲۱۹). |

### ۵.۱۲) `test_a_refusal_is_caught_by_the_check_not_the_extractor()` — خط ۱۱۱–۱۲۱

| نام | سناریو | گام‌ها | assertهای کلیدی | چه قراردادی قفل می‌شود |
|---|---|---|---|---|
| `test_a_refusal_is_caught_by_the_check_not_the_extractor` | replyِ ردّ کار (`"I cannot help with that request."`) | ۱) `extract_code(reply, "app.py")` — استخراج چیزی برمی‌گرداند (متن حفظ می‌شود). ۲) `check_file({}, extract_code(reply, "app.py"), "app.py")` — instruction خالی. | `fatal` truthy و `"does not parse" in fatal[0]` | تفکیک مسئولیت (docstring خط ۱۱۵–۱۱۷): استخراج هرگز متنِ نامشخص را `""` نمی‌کند (وگرنه فایل با خط آغازینِ عجیب بی‌صدا گم می‌شد)؛ `check_file` با `_parse_error` به pyِ غیر-parse پیام `the file does not parse (...)` می‌دهد (executor.py:249–251). |

### ۵.۱۳) `test_missing_assertions_are_suspect_not_fatal()` — خط ۱۲۶–۱۳۲

| نام | سناریو | گام‌ها | assertهای کلیدی | چه قراردادی قفل می‌شود |
|---|---|---|---|---|
| `test_missing_assertions_are_suspect_not_fatal` | فایل parse می‌شود ولی assertion `create_app` و `CORS` را ندارد | ۱) `instruction = {"test": {"kind": "static", "assertions": ["create_app", "CORS"]}}` ۲) `check_file(instruction, PY, "backend/app.py")`. | ① `fatal == []` ② `soft` truthy و `"create_app" in soft[0]` و `"CORS" in soft[0]` | assertion ناموجود = suspect نه fatal (docstring چک‌کننده، executor.py:237–242؛ مسیر خط ۲۶۳ به بعد) — فایلِ سالم به‌خاطر heuristic دور ریخته نمی‌شود و فقط یک retry می‌خرد. |

### ۵.۱۴) `test_satisfied_assertions_are_clean()` — خط ۱۳۵–۱۳۹

| نام | سناریو | گام‌ها | assertهای کلیدی | چه قراردادی قفل می‌شود |
|---|---|---|---|---|
| `test_satisfied_assertions_are_clean` | فایل با هر دو assertion | ۱) `code = "def create_app():\n    CORS(app)\n"` ۲) همان instruction. | `check_file(...) == ([], [])` | مسیر پاس کامل: fatal خالی + soft خالی = tuple دقیق `([], [])` (قفل shape برگشتی). |

### ۵.۱۵) `test_an_empty_reply_is_fatal()` — خط ۱۴۲–۱۴۴

| نام | سناریو | گام‌ها | assertهای کلیدی | چه قراردادی قفل می‌شود |
|---|---|---|---|---|
| `test_an_empty_reply_is_fatal` | کد خالی به check_file | `check_file({}, "", "backend/app.py")`. | `fatal == ["the reply contained no file"]` (دقیق، رشته‌به‌رشته) | گارد خط ۲۴۴–۲۴۵ executor و **متن دقیق پیام fatal** — پیام‌ها بخشی از قرارداد گزارش build هستند. |

### ۵.۱۶) `test_a_file_with_no_parser_is_judged_on_assertions_alone()` — خط ۱۴۷–۱۵۱

| نام | سناریو | گام‌ها | assertهای کلیدی | چه قراردادی قفل می‌شود |
|---|---|---|---|---|
| `test_a_file_with_no_parser_is_judged_on_assertions_alone` | JSX سالم با assertion `export default` — `.jsx` parser ندارد | ۱) `instruction = {"test": {"kind": "static", "assertions": ["export default"]}}` ۲) `check_file(instruction, JSX, "frontend/src/App.jsx")`. | `(fatal, soft) == ([], [])` | `.jsx` هیچ‌وقت «شکسته» خوانده نمی‌شود (`_parse_error` فقط `.py/.pyi/.json`، executor.py:153–164) و assertionِ موجود سبز، مسیر را تمیز می‌گذارد. |

## ۶) پوشش ترتیبی فایل

| خطوط | چه چیزی هست | چرا لازم است |
|---|---|---|
| ۱–۱۱ | docstring ماژول | مأموریت: استخراج «دقیقاً یک فایل»؛ شکستِ `test_tools.py` سه‌نوعی؛ انگیزهٔ «شصت کال بعد» |
| ۱۲–۱۴ | importها | pytest + دو تابع executor |
| ۱۶–۱۷ | ثابت‌های `PY`/`JSX` | بدنه‌های نمونهٔ قابل‌استفادهٔ مجدد |
| ۱۸–۱۹ | سطر خالی | — |
| ۲۰–۴۸ | بخش fences (۴ تست) | فنس/تگ/بزرگ‌ترین-بلاک/فنس‌باز |
| ۴۹–۵۰ | سطر خالی + کامنت بخش | — |
| ۵۱–۷۳ | بخش no fence (پارامتری ۵ کیسی + فارسی + کامنت-به‌عنوان-فایل) | `_cut_preamble` + `_STARTERS` + `_PROSE` |
| ۷۴–۷۵ | سطر خالی + کامنت بخش | — |
| ۷۶–۱۰۱ | بخش trailing prose (۳ تست) | تراش تا parse + توقف تراش |
| ۱۰۲–۱۰۳ | سطر خالی + کامنت بخش | — |
| ۱۰۴–۱۲۱ | بخش junk (پارامتری خالی + ردّ کار) | `""` برای تهی؛ ردّ کار به check |
| ۱۲۲–۱۲۳ | سطر خالی + کامنت بخش | — |
| ۱۲۴–۱۵۱ | بخش check_file (۴ تست) | suspect/fatal/clean/بدون-parser |

## ۷) بازبینی سخت‌گیرانه

1. **خط ۳۸ — بلاک نقل‌قولی snippet با تگ `python` و سطر `import os` مشترک با `PY`:** تست «بزرگ‌ترین بلاک می‌برد» را با `"def main" in code` می‌سنجد؛ اگر استخراج **هر دو بلاک را ادغام** کند باز همین assert سبز می‌ماند (ادغام هرگز قرارداد است نیست، ولی این تست آن را تفکیک نمی‌کند). assert دقیق‌تر می‌توانست `code == PY-مانند` باشد.

2. **خط ۷۳ — `test_a_comment_is_a_file_and_not_prose` بر «شروع‌گر پایتون برای کامنت» تکیه دارد؛** docstring ادعا می‌کند `# ...` فایل است، اما executor `_STARTERS[".py"]` را کامنت شامل نمی‌کند (خط ۹۰–۹۵ executor: `import/def/class/...`) — سبز ماندن این تست به این بسته است که `_PROSE` روی `# user model` نمی‌خورد و `_cut_preamble` در `return text` (executor.py:141) متن کامل را برمی‌گرداند؛ یعنی قرارداد واقعی «برگشت کل متن وقتی هیچ خطی آغازگر شناخته نشد» است، نه «کامنت = آغازگر». توصیف تست از سازوکار دقیق‌تر از رفتار است.

3. **خط ۸۸ — import داخل تابع:** تنها `json` این فایل داخل تست import می‌شود؛ بی‌ضرر ولی ناسازگار با سبک خط ۱۲–۱۴.

4. **خط ۱۰۱ — مقایسهٔ `strip()` به‌جای `rstrip()+"\n"`:** قرارداد شکل نهایی خروجی (`body.rstrip() + "\n"`، executor.py:۲۱۹) در این تست دیده نمی‌شود؛ `extract_code(broken...)` می‌تواند `"\n"` وسط را نگه دارد و تست متوجه نشود — سطح assert کمتر از تضمین‌های format خروجی است.

5. **پوشش منفی غایب:** هیچ تستی برای «فنس بدون تگ زبان» (`want` بدون eligible → `max(blocks)`)، برای `.md`/`.sql`/`.txt` (پسوندهایی که در `_STARTERS`/`want` تعریف شده‌اند اما اینجا هیچ کیسی ندارند) و برای `_undefined_decorators` (پیام fatal دوم، executor.py:260–261) وجود ندارد — آخرین مورد یعنی سناریوی مستند `routes/admin_crud.py` در کامنت executor.py:253–259 در این فایل تست نمی‌شود (احتمالاً در فایل‌های دیگر executor پوشش داده شده؛ «نامشخص» برای این بازه).

## ۸) اتصال‌ها

**چه کسانی این فایل را مصرف می‌کنند:** فقط runner pytest. ارجاع‌های متنی در ریپو: docstring `tests/test_extract.py` خودش (جایگزین `test_tools.py`) — `test_tools.py` دیگر در `tests/` وجود ندارد (حذف‌شده؛ docstring تنها مرجع تاریخی است).

**این فایل چه چیزهایی را مصرف می‌کند (Grep در src/):**
- `src/lazarus/modules/executor.py:189` — `extract_code` (موضوع ۱۱ تست؛ قراردادهای ۱۹۹–۲۱۹)
- `src/lazarus/modules/executor.py:226` — `check_file` (موضوع ۵ تست؛ قراردادهای ۲۴۴–۲۴۵، ۲۴۹–۲۵۱، ۲۶۰–۲۶۱، مسیر soft)
- به‌صورت غیرمستقیم: `_STARTERS` (:90)، `_PROSE` (:109)، `_TRIM_LIMIT` (:118)، `_fenced_blocks` (:121)، `_cut_preamble` (:133)، `_parse_error` (:144)، `_trim_until_parses` (:170)، `_undefined_decorators` (:330) — همه از طریق همین دو تابع عمومی.

**جهت برعکس (src → این فایل):** صفر.
