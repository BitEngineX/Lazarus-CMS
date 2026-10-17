# مستند کامل فایل `src/lazarus/engine/proposal_engine.py`

> تولیدشده در بازبینی عمیق ۴-عاملی LAZARUS · commit 00c699e · tag v5.13.3 · 2026-10-16

## ۱) شناسنامه

| ویژگی | مقدار |
|---|---|
| مسیر | `src/lazarus/engine/proposal_engine.py` |
| تعداد خطوط | ۱۴۵۳ خط (`wc -l`؛ سطر آخر `return text` بدون newline تازه است، بنابراین Read آن را خط ۱۴۵۴ نشان می‌دهد) |
| نوع فایل | Python ماژول (فقط توابع سطح ماژول + یک کلاس استثنا؛ هیچ کلاس داده‌ای ندارد) |
| جایگاه در پکیج | `lazarus.engine` — مرحلهٔ دوم پایپ‌لاین، بلافاصله بعد از `intake` و قبل از `blueprint_engine` |
| نقش یک‌خطی | موتور تولید Proposal: تبدیل جملهٔ خام کاربر به سند ۵۸-سؤالیِ ساختارمند با «بریف الزام‌آور» (binding brief) + ۵ مرحلهٔ BRIEF/FILL/GATE/AUDIT/REPAIR + مسیر تک‌کالیِ Fast Mode (`quick`) + اعمال تغییرات (`apply_change`) + رندر Markdown |

## ۲) جایگاه در معماری

این فایل مرحلهٔ Proposal پایپ‌لاین chat → Proposal → Blueprint → ISA → ASM → executor → وب‌سایت را مالکیت می‌کند؛ خروجی آن `proposal.json` در workspace پروژه است که `blueprint_engine` ورودی خودش می‌داند (مستند سربرگ blueprint_engine.py:4 صریحاً همین را می‌گوید). فراخوانِ اصلی و عملیاتی آن `modules/session.py` است که در `_run_proposal` با dispatch روی `build_depth` سه مسیر را صدا می‌زند: `apply_change` برای revisionها، `quick` برای مود quick و پراپوزال تازهٔ quick، و `build_proposal` برای standard (session.py:557-596). لایهٔ گفتگوی CLI یعنی `proposal_runner.py` پوستهٔ نازکی دور همین توابع است. `blueprint_engine` و `blueprint_units` و `blueprint_stages` و `blueprint_runner` هم اجزای پایه‌ای (`iter_items`، `normalize_text`، `_Stopped`، `PROPOSAL_PATH`، `load_proposal`) را از این ماژول برمی‌دارند تا دو خط‌لوله روی یک قرارداد مشترک بایستند. مالکیت داده‌ای فایل: شمای `proposal.json` (schema v2)، الگوی خالی `proposal_blank.json`، پرچم‌های هر آیتم (`answer/sufficient/consistent/issues`)، فیلدهای `project_brief/audit/detected_language/confirmed/quick_mode/quick_degraded`، و رندر `proposal.md` کنار JSON.

## ۳) وابستگی‌ها

| واردشده | از کجا | دقیقاً برای چه |
|---|---|---|
| `from __future__ import annotations` | stdlib | سینتکس تایپ‌هینت مدرن (`dict \| None` و…) در Python قدیمی‌تر |
| `json` | stdlib | `json.load` (خواندن الگو/فایل)، `json.dumps` (بریف در پرامپت‌ها، ذخیرهٔ سند) |
| `os` | stdlib | خواندن env در `MAX_WORKERS`/`MAX_REPAIR_ROUNDS` (سطر ۴۷-۴۸) و `os.path.splitext` در `markdown_path_for` (سطر ۱۳۷) |
| `re` | stdlib | شمارش «or/یا» در gate (سطر ۲۶۳)، تشخیص نام دیتابیس در `cross_check` (سطر ۶۴۴)، توکن‌سازی استک (سطر ۳۰۴ و ۹۵۲)، فشرده‌سازی whitespace در `normalize_text` (سطر ۲۰۱-۲۰۲) |
| `tempfile` | stdlib | **هیچ‌جا استفاده نمی‌شود** — import مرده (تنها وقوع: سطر ۳۳) |
| `unicodedata` | stdlib | `normalize("NFC", …)` در `normalize_text` (سطر ۱۹۷) |
| `Callable` | `collections.abc` | تایپ `should_stop: Callable[[], bool]` |
| `ThreadPoolExecutor`, `as_completed` | `concurrent.futures` | اجرای موازی بخش‌ها در `fill_all`/`repair`/`apply_change` |
| `paths` | `.paths` (همان پکیج engine) | `paths.artifact("proposal.json")` و `paths.artifact("proposal.md")` و `paths.template("proposal_blank.json")` برای سه مسیر ثابت سطر ۴۲-۴۵ |
| `AIError` | `.lib` | نوع خطای لایهٔ API؛ در `build_brief`/`audit`/`_repair_one`/`quick`/`apply_change` گرفته یا پرتاب می‌شود |
| `Budget`, `BudgetExceeded` | `.lib` | مود quick: `Budget.quick()`، `budget.meter("proposal")`، مترِ `charge/count_retry/degrade/stop`؛ `BudgetExceeded` در quick گرفته می‌شود |
| `PLACEHOLDERS` | `.lib` | فهرست عبارات جای‌خالی که `gate_answer` با `contains` جست‌وجو می‌کند (تاریخچه: سابقاً همین‌جا بود؛ lib.py:574) |
| `ask_json` | `.lib` | تک نقطهٔ تماس مدل در `build_brief`/`_fill_section`/`audit`/`_repair_one`/`quick`/`apply_change` |
| `atomic_write` | `.lib` | نوشتن اتمیک `proposal.json` در `save_proposal` و `proposal.md` در `render_markdown` |
| `contains` | `.lib` | جست‌وجوی insensitive زیررشته (placeholderها، `_PAYMENT_WORDS`، `_ECOMMERCE_OUT`، `_AUTH_WORDS`، پاک‌سازی out_of_scope) |
| `detect_language` | `.intake` — **import داخل تابع** در `_quick_fallback_brief` (سطر ۱۱۰۶) | تشخیص زبان بر پایهٔ اسکریپت وقتی مدل در دسترس نیست («script detection is free») |

## ۴) ثابت‌ها و متغیرهای سطح ماژول

| نام | نوع | مقدار/پیش‌فرض | نقش و اثر |
|---|---|---|---|
| `PROPOSAL_PATH` | `str` (سطر ۴۲) | `paths.artifact("proposal.json")` | مسیر پیش‌فرض ذخیره/بارگیری سند در workspace پروژه؛ مقدار پیش‌فرض آرگومان `path` توابع load/save/reset/build/quick |
| `BLANK_PATH` | `str` (سطر ۴۳) | `paths.template("proposal_blank.json")` | الگوی خالی ۵۸-سؤالی داخل پکیج (template، نه artifact)؛ منبع `blank_proposal` و مرجع ارتقای شمای v1→v2 |
| `MARKDOWN_PATH` | `str` (سطر ۴۵) | `paths.artifact("proposal.md")` | مسیر پیش‌فرض رندر Markdown؛ در عمل `save_proposal` همیشه از `markdown_path_for` مسیر کنار JSON می‌سازد و این ثابت فقط پیش‌فرض آرگومان `render_markdown` است (کامنت سطر ۴۴: artifact است نه template) |
| `MAX_WORKERS` | `int` (سطر ۴۷) | `os.environ["LAZARUS_WORKERS"]` یا `6` | عرض استخرِ نخ در `fill_all`/`repair`/`apply_change`؛ در زمان import خوانده می‌شود، نه در زمان اجرا |
| `MAX_REPAIR_ROUNDS` | `int` (سطر ۴۸) | `os.environ["LAZARUS_REPAIR_ROUNDS"]` یا `2` | سقف دورهای REPAIR در `build_proposal` (حلقهٔ سطر ۱۰۱۴) |
| `STAGE_COUNT` | `int` (سطر ۵۳) | `5` | مخرج صادقانهٔ نوار پیشرفت standard («[1/5]»…«[5/5]»)؛ session با `_stage_reporter(job, proposal_engine.STAGE_COUNT, …)` مصرفش می‌کند |
| `QUICK_STAGE_COUNT` | `int` (سطر ۵۹) | `3` | مخرج صادقانهٔ نوار quick (یک کال + اعمال پاسخ‌ها + گیت/ذخیره)؛ قرض‌گرفتن شمارندهٔ standard ممنوع — طبق کامنت سطر ۵۵-۵۸ و worklog نسخهٔ 5.13.2 |
| `MIN_ANSWER_CHARS` | `int` (سطر ۶۱) | `60` | آستانهٔ کوتاهی پاسخ در `gate_answer` (سطر ۲۵۱)؛ همین عدد در پرامپت quick هم وعده داده می‌شود («60+ characters») |
| `_ARABIC_TO_PERSIAN` | `dict[str,str]` (سطر ۱۸۵-۱۸۹) | ۳ نگاشت: `ي`→`ی` (U+064A→U+06CC)، `ك`→`ک` (U+0643→U+06A9)، `ة`→`ه` (U+0629→U+0647) | یکسان‌سازی حروف عربی با فارسی در `normalize_text` |
| `_ARABIC_INDIC` | `dict[str,str]` (سطر ۱۹۰) | ۱۰ نگاشت U+0660–U+0669 → U+06F0–U+06F9 | تبدیل ارقام عربی به ارقام فارسی در `normalize_text` |
| `_DECISION_REQUIRED` | `set[str]` (سطر ۲۱۹) | `{ts1, ts2, ts3, ts4, ts6, ui2, ui4, dm1}` — ۸ عضو | سؤال‌هایی که پاسخشان باید به یک گزینه متعهد باشد؛ در gate، ≥۲ مورد «or/یا» = تخلف (سطر ۲۶۲-۲۶۵) |
| `_LANG_THRESHOLD` | `dict[str,float]` (سطر ۲۲۲) | `{"data_model": 0.10, "technology_stack": 0.18}` | آستانهٔ نسبت اسکریپت عربی برای بخش‌هایی که محتوای لاتینِ شناسه‌ای قانونی دارند |
| `_LANG_DEFAULT` | `float` (سطر ۲۲۳) | `0.30` | آستانهٔ پیش‌فرض بقیهٔ بخش‌ها وقتی `content_language` فارسی/عربی است |
| `_PAYMENT_WORDS` | `list[str]` (سطر ۲۲۵-۲۲۹) | ۱۳ عبارت: ۷ انگلیسی (`payment gateway`, `stripe`, `paypal`, `zarinpal`, `checkout`, `shopping cart`, `credit card`) + ۶ فارسی (`درگاه پرداخت`, `زرین‌پال`, `زرین پال`, `سبد خرید`, `پرداخت آنلاین`, `تسویه حساب`) | اگر بریف `has_payments=False` گفته باشد، هر پاسخِ حاوی این‌ها در gate تخلف پرداخت می‌گیرد |
| `_ECOMMERCE_OUT` | `list[str]` (سطر ۲۳۰-۲۳۵) | ۹ عبارت: ۶ انگلیسی (`e-commerce functionality`, `ecommerce functionality`, `no e-commerce`, `not e-commerce`, `e-commerce is out of scope`, `ecommerce is out of scope`) + ۳ فارسی (`بدون فروشگاه`, `فروشگاه اینترنتی خارج از`, `تجارت الکترونیک خارج از`) | دو کاربرد: (۱) تخلف con4 وقتی بریف پرداخت دارد، (۲) پاک‌سازی `explicitly_out_of_scope` در `_normalize_brief` و `apply_change` تا ناسازگاری «پرداخت داریم ولی فروشگاه خارج از scope» از بین برود |
| `_AUTH_WORDS` | `list[str]` (سطر ۲۳۶-۲۳۹) | ۱۱ عبارت: ۶ انگلیسی (`login`, `sign in`, `sign-in`, `authentication`, `user account`, `register`) + ۵ فارسی (`ورود کاربر`, `احراز هویت`, `ثبت نام`, `ثبت‌نام`, `حساب کاربری`) | اگر بریف `has_user_accounts=False` گفته باشد، پاسخ sec1/sec2 که حساب کاربر عادی توصیف کند (مگر «admin»/«مدیر») تخلف می‌گیرد |
| `_BRIEF_KEYS` | `dict[str, Any]` (سطر ۳۲۸-۳۴۷) | ۱۸ کلید با پیش‌فرض: `project_name="Untitled Project"`, `project_type="website"`, `one_liner=""`, `target_audience=""`, `content_language="English"`, `ui_language="English"`, `ui_direction="ltr"`, `core_features=[]`, `explicitly_out_of_scope=[]`, `has_payments=False`, `has_user_accounts=False`, `has_admin_panel=True`, `is_multilingual=False`, `stack={}`, `scale={}`, `budget_band=""`, `timeline=""`, `assumptions=[]` | قرارداد کامل بریف؛ `_normalize_brief` هر خروجی مدل را روی این شکل قفل می‌کند (نوع هر پیش‌فرض، نوعِ فیلد را دیکته می‌کند)؛ `apply_change` merge را به همین کلیدها محدود می‌کند؛ `_quick_fallback_brief` از آن skeleton می‌سازد |
| `_SECTION_GUIDANCE` | `dict[str,str]` (سطر ۴۶۱-۴۶۸) | ۶ بخش: `technology_stack` (فقط تکنولوژی‌های brief.stack)، `data_model` (نام واقعی جدول/ستون انگلیسی)، `timeline_and_budget` (عدد/تاریخ/ارز مشخص)، `constraints` (تکرار explicitly_out_of_scope بدون تناقض)، `references` (محصول واقعی، نه «none provided»)، `security` (تطابق auth با has_user_accounts/has_admin_panel) | راهنمای هر بخش در پرامپت `_fill_section`؛ در quick هم کل مقادیر با « \| » به هم چسبیده داخل پرامپت یک‌کالی می‌رود (سطر ۱۰۴۷) |
| `_PRIMARY_DATABASES` | `list[str]` (سطر ۶۰۵-۶۰۸) | ۱۲ نام: `PostgreSQL, Postgres, MySQL, MariaDB, MongoDB, SQLite, DynamoDB, Firestore, Supabase, CockroachDB, SQL Server, Oracle` | دیتابیس‌های اولیه برای کشف تناقض در `cross_check`؛ کش/جست‌وجو عمداً حذف شده (کامنت سطر ۶۰۲-۶۰۴) |
| `_DB_ALIASES` | `dict[str,str]` (سطر ۶۰۹) | `{"postgres": "postgresql"}` | یکسان‌سازی املای Postgres با PostgreSQL در `_canonical_db` تا املای غیررسمیِ همان دیتابیسِ اعلام‌شده تناقض حساب نشود |
| `_AUDIT_IDS` | `list[str]` (سطر ۶۱۴-۶۱۷) | ۱۴ شناسه: `ov4, fr1, fr3, nfr3, ts1, ts2, ts3, ts4, ts6, dm1, sec1, sec2, tb2, con4` | فقط پاسخ‌های تصمیم‌ساز به پاسِ مدلِ audit می‌روند تا خروجی JSON قابل‌پارس بماند (کامنت سطر ۶۱۱-۶۱۳) |
| `_QUICK_MAX_TOKENS` | `int` (سطر ۱۰۳۸) | `8000` | سقف توکن پاسخِ کالِ یک‌جای quick (سطر ۱۱۶۵ و ۱۱۷۹) |

## ۵) کلاس‌ها و توابع

### `blank_proposal() -> dict` — خطوط ۶۹-۷۱
- ورودی: هیچ. خروجی: نسخهٔ تازهٔ `dict` از `BLANK_PATH`. raises: `FileNotFoundError`/`json.JSONDecodeError` دست‌نخورده به بالا می‌رود.
- منطق: باز کردن الگوی خالی با encoding utf-8 و `json.load`. هر فراخوانی یک دیکشنری تازه می‌دهد (بدون اشتراک وضعیت).

### `_keep_broken_copy(path: str) -> None` — خطوط ۷۴-۸۵
- ورودی: مسیر فایل خراب. خروجی/بازگشت: هیچ. raises: داخلی خوابانده می‌شود (`except OSError: pass`).
- منطق: (۱) خواندن کامل متن فایل؛ (۲) نوشتن آن در `path + ".broken"`. هدف طبق docstring: سند خراب سندِ کاربر است (پاسخ‌ها، پرچم تأیید، پاسِ پرداختی مدل) — قبل از بازنویسی با الگوی خالی باید کنار فایل readable بماند، همان سبک `config.py`.

### `load_proposal(path: str = PROPOSAL_PATH) -> dict` — خطوط ۸۸-۱۲۲
- ورودی: مسیر proposal. خروجی: سند کامل (dict). raises: `AttributeError` ممکن اگر JSON معتبر ولی `project_proposal` آن dict نباشد (سطر ۱۰۶ روی `.get`؛ بررسی شکل فقط «کلید وجود دارد» است — رجوع به بخش ۷).
- منطق گام‌به‌گام:
  1. خط ۹۰-۹۲: تلاش برای `json.load`. `FileNotFoundError` → برگرداندن `blank_proposal()`.
  2. خط ۹۵-۹۷: `JSONDecodeError` یا `OSError` → `_keep_broken_copy` و الگوی خالی.
  3. خط ۹۹-۱۰۱: اگر dict نبود یا کلید `project_proposal` نداشت → همان رفتار خراب-محور.
  4. خط ۱۰۳-۱۱۵: ارتقای شمای v1 درجا — برای هر بخشِ الگو، آیتم‌های فعلی فایل با دو ایندکس `by_question` و `by_id` (فقط dictها) تطبیق می‌یابند؛ `answer/sufficient/consistent/issues` از آیتم منبع کپی و `issues` پیش‌فرض `[]` می‌شود؛ نتیجه جایگزین بخشِ فایل می‌شود. یعنی فایل v1 پس از load، ساختار و ترتیبِ الگو را می‌گیرد ولی پاسخ‌های کاربر حفظ می‌شوند.
  5. خط ۱۱۷-۱۲۰: `setdefault(None)` برای `detected_language/user_description/project_brief/audit` و `setdefault(False)` برای `confirmed/user_confirmed`.
  6. خط ۱۲۱: `data["schema_version"] = 2` و بازگشت.

### `markdown_path_for(path: str) -> str` — خطوط ۱۲۵-۱۳۸
- ورودی: مسیر JSON. خروجی: مسیر هم‌نام با پسوند `.md`. raises: هیچ.
- منطق: `os.path.splitext` → `root + ".md"`. docstring سه انگیزهٔ تاریخی را ثبت می‌کند: مسیر ثابت داخل پکیج باعث (۱) بازنویسی یک فایل توسط همهٔ پروژه‌ها، (۲) شکست بی‌سروصدا روی `site-packages` فقط‌خواندنی (چون caller سراغ `OSError` را می‌خواباند)، (۳) نقض فلسفهٔ `paths.py` می‌شد؛ مشتق از مسیر JSON هر سه را می‌بندد.

### `save_proposal(data: dict, path: str = PROPOSAL_PATH, markdown: bool = True) -> None` — خطوط ۱۴۱-۱۴۷
- ورودی: سند، مسیر، پرچم markdown. خروجی: هیچ (فایل می‌نویسد). raises: خطاهای `atomic_write` عبور می‌کنند؛ `OSError` رندر Markdown خوابانده می‌شود.
- منطق: (۱) `atomic_write(path, json.dumps(data, indent=2, ensure_ascii=False))`؛ (۲) اگر `markdown`، رندر به `markdown_path_for(path)` با خواباندن `OSError` — نوشتن Markdown هرگز ذخیرهٔ JSON را نمی‌شکند.

### `reset_proposal(path: str = PROPOSAL_PATH) -> dict` — خطوط ۱۵۰-۱۵۴
- ورودی: مسیر. خروجی: سند الگوی خالی. raises: همان‌های `save_proposal`.
- منطق: `blank_proposal()` → `save_proposal(data, path)` → بازگشت data. docstring: ریست از الگو به‌جای null-کردن دستی فیلدها.

### `iter_items(data: dict)` — خطوط ۱۶۲-۱۶۵ (generator)
- ورودی: سند. خروجی: `(section, item)` برای هر آیتم هر بخش. raises: `KeyError` اگر `project_proposal` نباشد یا مقدار بخش iterable نباشد.
- منطق: دو حلقهٔ تودرتو با `yield`. پایهٔ تکرار در تقریباً همهٔ توابع دیگر.

### `item_by_id(data: dict, item_id: str)` — خطوط ۱۶۸-۱۷۲
- ورودی: سند + شناسهٔ سؤال (مثل `"ts3"`). خروجی: dict آیتم یا `None`.
- منطق: جست‌وجوی خطی روی `iter_items` با `item.get("id") == item_id`؛ اولین تطبیق بازگردانده می‌شود.

### `count_questions(data: dict) -> int` — خطوط ۱۷۵-۱۷۶
- جمع `len(v)` برای همهٔ بخش‌ها. در quick برای محاسبهٔ `missing` (سطر ۱۲۰۴) و در `quality_report` برای مخرج نمره.

### `count_unanswered(data: dict) -> int` — خطوط ۱۷۹-۱۸۲
- شمارش آیتم‌هایی که `str(answer or "").strip()` خالی است. تعریف «پاسخ‌داده» = رشتهٔ غیرخالی پس از strip.

### `normalize_text(text: str) -> str` — خطوط ۱۹۳-۲۰۳
- ورودی: متن خام مدل. خروجی: متن تمیزشده. raises: هیچ.
- منطق گام‌به‌گام (سطر ۱۹۶-۲۰۳): (۱) ورودی falsy → `""`؛ (۲) NFC-normalize؛ (۳) اعمال ۱۳ نگاشت `_ARABIC_TO_PERSIAN` + `_ARABIC_INDIC` با یک `replace` برای هر جفت؛ (۴) حذف U+200F (RLM) و U+200E (LRM)؛ (۵) فشردن فاصله/تب چندگانه به یک فاصله؛ (۶) فشردن ۳+ خط خالی به یک خط خالی؛ (۷) `strip`. تقریباً هر پاسخی که از مدل می‌آید (`_fill_section`، `_repair_one`، quick غیرمستقیم) از این می‌گذرد.

### `_script_ratio(text: str) -> float` — خطوط ۲۰۶-۲۱۱
- نسبت نویسه‌های اسکریپت عربی (U+0600–U+06FF) به کل نویسه‌های الفبایی (عربی + لاتین ascii). اگر هیچ الفبایی نباشد `0.0`. ورودیِ گیتِ زبان (سطر ۲۷۱) و selftest (`test_runner.py:1479-1480` آن را `_script_share` می‌نامد).

### `gate_answer(section: str, item: dict, brief: dict) -> list[str]` — خطوط ۲۴۲-۳۰۸
- ورودی: نام بخش، آیتم (نیاز به `answer` و ترجیحاً `id`)، بریف. خروجی: فهرست رشته‌های مشکل؛ خالی = سالم. raises: هیچ (ورودی ناقص → `"empty answer"`).
- منطق گام‌به‌گام (همه قطعی و بدون API):
  1. سطر ۲۴۴-۲۴۹: پاسخ خالی → `["empty answer"]` و پایان.
  2. سطر ۲۵۱-۲۵۲: `len < MIN_ANSWER_CHARS(60)` → «too short (N chars, need 60+)».
  3. سطر ۲۵۴-۲۵۶: `contains(answer, PLACEHOLDERS)` → عبارت جای‌خالی.
  4. سطر ۲۵۸-۲۵۹: پایان با `?` → «پاسخ از کاربر سؤال پرسیده». (فقط علامت سؤال ASCII؛ «؟» فارسی U+061F پوشش داده نمی‌شود — بخش ۷)
  5. سطر ۲۶۲-۲۶۵: اگر `qid ∈ _DECISION_REQUIRED`، شمارش `re.findall(r"\bor\b", re.I)` + `count(" یا ")`؛ ≥۲ → «چند گزینه به‌جای تعهد».
  6. سطر ۲۶۸-۲۷۴: اگر `content_language` شامل `persia`/`farsi`/`arab` باشد، `_script_ratio` با آستانهٔ `_LANG_THRESHOLD[section]` یا `_LANG_DEFAULT` سنجیده می‌شود؛ پایین‌تر از آستانه → «wrong language».
  7. سطر ۲۷۷-۲۸۲: `has_payments is False` و برخورد با `_PAYMENT_WORDS` → تخلف «پرداخت می‌گوید ولی بریف می‌گوید هیچ».
  8. سطر ۲۸۳-۲۸۸: `has_payments is True` و `qid == "con4"` و برخورد با `_ECOMMERCE_OUT` → تخلاف «e-commerce خارج از scope».
  9. سطر ۲۸۹-۲۹۴: `has_user_accounts is False` و `qid ∈ {sec1, sec2}` و برخورد با `_AUTH_WORDS` مگر `"admin"` در متن لاتین‌کوچک یا `"مدیر"` در متن → تخلف «حساب کاربر عادی».
  10. سطر ۲۹۷-۳۰۶: بازتاب استک بریف — `expected` برای `ts2/ts3/ts4` از `stack.frontend/database/hosting`؛ توکن اول با split روی `[\s/,(]` گرفته می‌شود؛ اگر `len(token) > 2` و (case-insensitive) در پاسخ نبود → «contradicts the brief's stack decision».
  11. سطر ۳۰۸: بازگشت فهرست.

### `run_gates(data: dict) -> dict` — خطوط ۳۱۱-۳۲۱
- ورودی: سند. خروجی: `{item_id: [issues]}` فقط برای آیتم‌های مردود. raises: هیچ.
- منطق: بریف را از `data.get("project_brief") or {}` می‌گیرد؛ برای هر آیتم `gate_answer` را اجرا و **درجا** `item["issues"]` و `item["sufficient"] = not issues` را می‌نویسد (اثر جانبی روی سند)؛ مردودها را در dict برمی‌گرداند. کلید dict همان `item["id"]` است (اگر آیتم id نداشته باشد `KeyError` در سطر ۳۲۰).

### `build_brief(description: str, language: str = "") -> dict` — خطوط ۳۵۰-۴۰۹
- ورودی: متن توصیف کاربر + زبان تشخیص‌داده‌شدهٔ intake. خروجی: بریف نرمال‌شده. raises: `AIError` (از `ask_json` یا سطر ۴۰۸).
- منطق:
  1. سطر ۳۶۱-۳۹۹: پرامپت ثابت «senior software consultant» — متن کاربر بین `"""`؛ قانون‌ها: `content_language` زبان انسانیِ متنِ مشتری است، `stack` دقیقاً یک تکنولوژی برای هر جایگاه، `has_payments` فقط اگر پول واقعاً جابه‌جا شود، `core_features` و `explicitly_out_of_scope` هرگز همپوشان نباشند، ابهام → تفسیر متعارف + ثبت در `assumptions`. خواسته: فقط یک JSON با شکل کامل ۱۸-فیلدی (شامل `stack` چهار-جایگاهی و `scale` دوجایگاهی).
  2. سطر ۴۰۱-۴۰۶: `ask_json(prompt, "You are a decisive technical consultant…", want="object", temperature=0.35)`.
  3. سطر ۴۰۷-۴۰۸: پاسخ غیر-dict → `raise AIError("brief was not a JSON object")`.
  4. سطر ۴۰۹: `_normalize_brief(raw, language)`.
- docstring (سطر ۳۵۲-۳۶۰) قرارداد `language` را قفل می‌کند: تشخیص اسکریپتِ intake از حدس مدل **بالاتر** است؛ یک بریف کوتاه فارسی («یه وب لاگ شخصی میخوام») قبلاً English برچسب می‌خورد و چون همهٔ بخش‌های بعدی به `content_language` نوشته می‌شد، کل سند و UI سایت به زبان غلط می‌رفت.

### `_normalize_brief(raw: dict, language: str = "") -> dict` — خطوط ۴۱۲-۴۵۰
- ورودی: بریف خام مدل + زبان intake. خروجی: بریف کاملِ قفل‌شده. raises: هیچ (ورودی بد → پیش‌فرض).
- منطق گام‌به‌گام:
  1. سطر ۴۱۸-۴۲۷: برای هر کلید `_BRIEF_KEYS` مقدار `raw.get(key, default)`؛ اجبار نوع مطابق نوعِ پیش‌فرض: list نبود → `[str(value)]` یا `[]`؛ dict نبود → `{}`؛ bool نبود → `str(value).strip().lower() in ("true","yes","1")`.
  2. سطر ۴۲۹: `project_name` → `normalize_text` + برش ۱۲۰ نویسه + پیش‌فرض «Untitled Project» اگر خالی.
  3. سطر ۴۳۰: `content_language` خالی → "English".
  4. سطر ۴۳۱-۴۳۹: اگر `language` داده شده: `content_language = language` (تشخیص اسکریپت بر مدل مقدم)؛ `ui_language` خالی → همان language؛ اگر language فارسی/عربی → `ui_direction = "rtl"`.
  5. سطر ۴۴۰: `_bind_stack_to_profile(brief)`.
  6. سطر ۴۴۳-۴۴۴: تضمین ناپیوستگی: از `explicitly_out_of_scope` (lowercase) حذفِ هر feature از `core_features`.
  7. سطر ۴۴۵-۴۴۹: اگر `has_payments`، از out_of_scope هر چیزی که با `_ECOMMERCE_OUT + ["e-commerce","ecommerce","payment"]` برخورد کند حذف می‌شود («invariant the gates rely on»).
- docstring: مشترک بین `build_brief` (standard) و `quick` تا دو ورودیِ مسیر از هم واگرا نشوند.

### `_brief_block(brief: dict) -> str` — خطوط ۴۵۳-۴۵۴
- یک‌لایه‌روی `json.dumps(brief, ensure_ascii=False, indent=2)`؛ بلوک JSON بریف که در پرامپت‌های `_fill_section`، `_repair_one`، `apply_change` تزریق می‌شود.

### `_fill_section(section: str, items: list[dict], brief: dict, description: str) -> dict` — خطوط ۴۷۱-۵۲۲
- ورودی: نام بخش، آیتم‌های آن، بریف، توصیف کاربر. خروجی: `{item_id: متن پاسخ}` (فقط پاسخ‌های غیرخالیِ نرمال‌شده). raises: `AIError` از `ask_json`.
- منطق گام‌به‌گام:
  1. سطر ۴۷۲: فهرست `- id "X": question` برای همهٔ سؤال‌های بخش.
  2. سطر ۴۷۳: `guidance = _SECTION_GUIDANCE.get(section, "")` (بخش‌های بدون راهنما → رشتهٔ خالی).
  3. سطر ۴۷۶-۵۰۴: پرامپت شامل بلوک بریف الزام‌آور، متن اصلی مشتری، سؤال‌ها، راهنمای بخش، و ۶ قانون سخت: هر پاسخ «تصمیم» است (بدون or/maybe/depends)، هرگز «not mentioned/unknown/TBD/please provide» نه، بدون پایان سؤالی، متن به `content_language` (شناسه‌های فنی انگلیسی می‌مانند)، ۲ تا ۵ جملهٔ مشخص، سازگاری با بریف. خروجی خواسته: `{"answers":[{"id","answer"}]}`.
  4. سطر ۵۰۶-۵۱۲: `ask_json(…, want="object", temperature=0.35, max_tokens=6000)`.
  5. سطر ۵۱۴-۵۲۲: اگر payload dict بود `answers` از `payload.get("answers")` وگرنه خود payload (تحمل دو شکل خروجی)؛ هر entryِ dictِ دارای `id` با پاسخ `normalize_text`-شدهٔ غیرخالی وارد نتیجه می‌شود.

### `class _Stopped(Exception)` — خطوط ۵۲۵-۵۳۲
- استثنای داخلیِ سیگنال توقف: توسط wrapper کارگر (`guarded_section` در `fill_all`، `guarded_repair` در `apply_change`) پرتاب می‌شود وقتی **قبل از شروع واحد** توقف خواسته شده. docstring صریح است: نه `AIError` است نه شکست — واحد به مدل نرسیده، نباید attempt/loss حساب شود؛ rerun آن را نو می‌گیرد؛ حلقهٔ `as_completed` آن را می‌بلعد. همین کلاس در `blueprint_engine.py:67` و `blueprint_units.py:22` به‌عنوان قرارداد سطحی (noqa: F401) برمی‌برده می‌شود.

### `fill_all(data: dict, description: str, progress=None, should_stop: Callable[[], bool] | None = None) -> int` — خطوط ۵۳۵-۵۹۴
- ورودی: سند (باید `project_brief` داشته باشد)، توصیف، callback پیشرفت، سیگنال توقف. خروجی: تعداد پاسخ‌های نوشته‌شده. raises: هیچ (خطای هر بخش خوابانده/گزارش می‌شود).
- منطق گام‌به‌گام:
  1. سطر ۵۴۵: `sections = list(data["project_proposal"].items())` — ترتیب الگو.
  2. سطر ۵۴۸-۵۵۶: `stopped()` و `guarded_section`: قبل از اجرای هر بخشِ صف‌شده دوباره poll می‌شود (کامنت: همان «airtightness» blueprint — استخر می‌تواند بین لحظهٔ توقف و sweep لغو، یک بخش صف‌شده را شروع کند)؛ توقف → `raise _Stopped`.
  3. سطر ۵۵۸-۵۶۳: `ThreadPoolExecutor(max_workers=MAX_WORKERS)`؛ submitting تا وقتی `stopped()` نشده (break وسط submitting).
  4. سطر ۵۶۵-۵۶۷: اگر بعد از submitting توقف بود، لغو همهٔ futureها.
  5. سطر ۵۶۹-۵۸۲: حلقهٔ `as_completed` — future لغوشده → skip؛ در حین حلقه اگر توقف بود دوباره لغو باقی؛ `_Stopped` → continue (نه شکست)؛ `AIError` → پیام `section 'X' failed: …` روی progress و continue.
  6. سطر ۵۸۴-۵۹۰: برای هر آیتم بخش، پاسخِ تطبیقی از dict answers؛ اگر بود → `item["answer"]`، `sufficient=None`، `consistent=None` (پرچم‌های قبلی معتبر نمی‌مانند)، `filled += 1`.
  7. سطر ۵۹۱-۵۹۲: progress: `name: k/n`.
- نکتهٔ docstring (سطر ۵۳۹-۵۴۳): توقف اجازهٔ تمام‌شدن بخش‌های در پرواز را می‌دهد و فقط بخش‌های شروع‌نشده را لغو می‌کند — «توقف در یک موج کال فرود می‌آید».

### `_canonical_db(name: str) -> str` — خطوط ۶۲۰-۶۲۲
- lowercase + اعمال `_DB_ALIASES`؛ یکانچه‌سازی نام دیتابیس برای مقایسه.

### `cross_check(data: dict) -> list[dict]` — خطوط ۶۲۵-۶۵۶
- ورودی: سند. خروجی: فهرست تناقض‌های `{ids, fix_id, issue}`. raises: هیچ. قطعی/محلی/رایگان.
- منطق گام‌به‌گام:
  1. سطر ۶۳۴: `declared = _canonical_db(stack.database)`؛ اگر بریف دیتابیس ندارد، کل بررسی بی‌اثر.
  2. سطر ۶۳۶-۶۴۴: برای هر آیتمِ پاسخ‌دار، برای هر نام از `_PRIMARY_DATABASES`: اگر canonicalِ نام == declared → skip (همان دیتابیسِ خودِ سند)؛ وگرنه `re.search(rf"\b{re.escape(candidate)}\b", answer, re.I)` → تناقض.
  3. سطر ۶۴۵-۶۵۵: ثبت `{ids: [item_id, "ts3"], fix_id: item_id, issue: "names X as the datastore while the rest of the proposal uses Y"}` و `break` (حداکثر یک تناقض دیتابیس برای هر آیتم).

### `audit(data: dict, progress=None) -> dict` — خطوط ۶۵۹-۷۵۲
- ورودی: سند + progress. خروجی: `{"status", "ai", "contradictions"}`. raises: هیچ (خطای مدل درون گرفته می‌شود). اثر جانبی: `item["consistent"]` آیتم‌های پاسخ‌دار set می‌شود.
- منطق گام‌به‌گام:
  1. سطر ۶۷۴-۶۷۶: هیچ پاسخی نیست → `{"status":"empty","ai":"skipped","contradictions":[]}`.
  2. سطر ۶۷۸: لایهٔ ۱ — `cross_check(data)` همیشه اجرا می‌شود.
  3. سطر ۶۸۰-۶۸۴: ساخت digest: برای هر id از `_AUDIT_IDS` که پاسخ غیرخالی دارد → `"{id}: {answer[:160]}"`.
  4. سطر ۶۸۶-۶۹۴: اگر digest خالی نبود، `facts` = دیتابیس/فرانت‌اند/has_payments/has_user_accounts/زبان از بریف.
  5. سطر ۶۹۵-۷۰۵: پرامپت: تصمیم‌های توافق‌شده + digest؛ فقط تناقض‌های روشن؛ خروجی JSON `{"contradictions":[{"fix_id","issue"}]}`.
  6. سطر ۷۰۷-۷۳۷: `ask_json(…, temperature=0.0, max_tokens=5000)` — کامنت سطر ۷۱۳-۷۱۸: مدل reasoning در همین بودجه فکر می‌کند؛ ۲۰۰۰ توکن پاسخ را خالی-بریده برمی‌گرداند و audit روی مدلی که درست کار می‌کرد می‌شکست؛ blueprint_engine و intake این درس را آموخته بودند و audit جا مانده بود؛ `ask_ai` در صورت لزوم باز هم بودجه را بزرگ می‌کند. موفقیت → `ai_status="ok"`؛ هر entry dict با `fix_id` جدیدِ موجود در سند (و غیرتکراری نسبت به `seen` که از تناقض‌های cross_check پر شده) اضافه می‌شود.
  7. سطر ۷۳۸-۷۴۲: `AIError` → `ai_status = "unavailable: …"[:120]` + پیام progress «model consistency pass unavailable, deterministic cross-check still applied». یعنی fail-closed: status هرگز به «همه‌چیز خوب» ارتقا نمی‌یابد.
  8. سطر ۷۴۴-۷۴۶: `flagged` = همهٔ `fix_id`ها؛ برای هر آیتم پاسخ‌دار `consistent = (id not in flagged)`.
  9. سطر ۷۴۸-۷۵۲: `status = "ok"` فقط اگر `ai == "ok"`، وگرنه `"partial"`.
- docstring (سطر ۶۶۲-۶۷۱): دو لایه به این دلیل که تکیه بر مدل تنها نامطمئن بود — مدل پرگو می‌تواند کل بودجهٔ توکن را استدلال کند و هرگز JSON صادر نکند و سند بی‌صدا بدون audit بماند.

### `_repair_one(item: dict, section: str, reasons: list[str], brief: dict, description: str, context: str) -> str | None` — خطوط ۷۶۰-۸۰۰
- ورودی: آیتم معیوب + دلایل + بریف + متن مشتری + پاسخ‌های هم‌بافت. خروجی: متن جایگزین نرمال‌شده یا `None`. raises: هیچ (`AIError` → `None`).
- منطق:
  1. سطر ۷۶۳-۷۸۴: پرامپت «یک پاسخ معیوب است، بازنویسی‌اش کن» با بریف الزام‌آور، سؤال، پاسخ فعلی (یا `(empty)`)، فهرست `- reason`، هم‌بافت (`context or "(none)"`) و الزام: تصمیم قاطع، ۲-۵ جمله، به زبان content_language، بدون گزینه‌دادن/سؤال‌پرسیدن/placeholder. خروجی: `{"answer": "…"}`.
  2. سطر ۷۸۶-۷۹۵: `ask_json(…, temperature=0.3, max_tokens=1500)`؛ `AIError` → `None`.
  3. سطر ۷۹۷-۸۰۰: dict بود → `normalize_text(payload["answer"])`؛ خالی → `None`.

### `_context_for(data: dict, ids: list[str], skip: str) -> str` — خطوط ۸۰۳-۸۱۱
- برای هر id (جز خود `skip`) که پاسخ دارد: `"{id}: {answer[:220]}"`؛ join با newline. هم‌بافتی که به `_repair_one` می‌رسد تا پاسخ ترمیم‌شده با بقیهٔ تناقض گره نخورد.

### `repair(data: dict, description: str, gate_failures: dict, audit_result: dict, progress=None) -> int` — خطوط ۸۱۴-۸۵۷
- ورودی: سند، توصیف، خروجی `run_gates`، خروجی `audit`. خروجی: تعداد بازنویسی موفق. raises: هیچ. اثر جانبی: `answer` و `issues` آیتم‌ها عوض می‌شود.
- منطق گام‌به‌گام:
  1. سطر ۸۱۸: `todo = {k: list(v) …}` — کپی سطح‌دوم gate_failures (کپی list تا list اصلی آلوده نشود).
  2. سطر ۸۲۰-۸۲۱: هر تناقض audit → `todo.setdefault(fix_id, []).append(issue)` — دلایل گیت و audit برای یک آیتم تجمیع می‌شوند.
  3. سطر ۸۲۳-۸۲۴: todo خالی → 0 (بدون هیچ کال).
  4. سطر ۸۲۶-۸۳۰: `sections` (id→نام بخش) و `contexts` (fix_id→هم‌بافت) از تناقض‌ها؛ آیتم‌های gate-only هم‌بافت `""` می‌گیرند.
  5. سطر ۸۳۳-۸۴۴: استخر `MAX_WORKERS`؛ برای هر idِ موجود در سند `_repair_one` submit می‌شود (id ناموجود → skip در سطر ۸۳۷-۸۳۸).
  6. سطر ۸۴۶-۸۵۳: هر نتیجهٔ غیر-None → `target["answer"]`، `target["issues"] = []`، `repaired += 1`. توجه: `consistent`/`sufficient` اینجا دست نمی‌خورند — refresh بعدی با `run_gates`/`audit` انجام می‌شود.
  7. سطر ۸۵۵-۸۵۷: progress: `rewrote k/n answers`.

### `quality_report(data: dict) -> dict` — خطوط ۸۶۵-۸۹۸
- ورودی: سند. خروجی: `{"total","answered","gate_passed","contradictions","audit_status","avg_answer_chars","score"}`. raises: هیچ.
- منطق: `total = count_questions`؛ `answered = total - count_unanswered`؛ `gate_ok` = آیتم‌های truthy-`sufficient`؛ `consistent` فقط پاسخ‌دارهایی که `consistent is True` (کامنت سطر ۸۶۹-۸۷۰: پاسخِ بررسی‌نشده هرگز نباید مثل قبول‌شده نمره بگیرد — fail-closed در نمره)؛ `contradictions` از `data["audit"]`؛ `avg_len` روی همهٔ پاسخ‌ها (شامل خالی‌ها) با مخرج `max(len,1)`؛ `score` = `(0.40·answered/total + 0.35·gate_ok/total + 0.25·consistent/total) × 100` فقط اگر `total > 0`. `audit_status` پیش‌فرض `"not run"`.

### `_bind_stack_to_profile(brief: dict) -> None` — خطوط ۹۰۱-۹۴۶
- ورودی/خروجی: بریف (in-place). raises: هیچ.
- منطق گام‌به‌گام:
  1. سطر ۹۱۸-۹۲۳: `profile_stack` یکتا: `backend="Flask"`, `frontend="React (Vite)"`, `database="SQLite"`, `hosting="self-hosted (single process)"`.
  2. سطر ۹۲۴-۹۲۶: `stack` غیر-dict → `{}`.
  3. سطر ۹۲۸-۹۳۵: برای هر جایگاه: مقدار اعلام‌شده اگر با واقعی `_same_technology` بود → دست نمی‌خورد؛ اگر متفاوت/خالی → اگر اعلام‌شده‌ای بود `changed.append("slot: declared -> real")` و جایگاه به مقدار پروفایل بازنویسی می‌شود.
  4. سطر ۹۳۸-۹۴۶: اگر تغییری بود، به `assumptions` (اجبار به list) یک جملهٔ انگلیسی append می‌شود: «The build target is the Flask + React + SQLite profile, so the stack was bound to it (…).» — یعنی تعویض «ثبت» می‌شود، نه «قایم».
- docstring (سطر ۹۰۲-۹۱۷) هزینهٔ نکردن این کار را شرح می‌دهد: سندی که Postgres قول می‌دهد و سندی که `.sqlite` تحویل می‌دهد دو داستان متفاوت‌اند.

### `_same_technology(declared: str, real: str) -> bool` — خطوط ۹۴۹-۹۵۵
- توکن‌های `real.lower()` با split روی `[^a-z0-9+]+`؛ اگر توکنی به طول >۲ به‌صورت زیررشته در `declared.lower()` باشد → True. مثال تست‌شده (test_brief_guarantees.py:144-147): `"React with Vite and TypeScript"` ≡ `"React (Vite)"` و `"sqlite3 file on disk"` ≡ `"SQLite"`؛ ولی `"PostgreSQL"` ≠ `"SQLite"` و `"Vue"` ≠ `"React (Vite)"`.

### `build_proposal(description: str, data: dict | None = None, progress=None, save: bool = True, path: str = PROPOSAL_PATH, language: str = "", should_stop: Callable[[], bool] | None = None) -> dict` — خطوط ۹۵۸-۱۰۳۱
- ورودی: توصیف کاربر (+ سند پایه اختیاری). خروجی: سند کامل. raises: `AIError` از `build_brief` به بالا نشت می‌کند (caller آن را می‌گیرد)؛ `Audit`/`repair`/`fill_all` خودشان آرام‌اند.
- قرارداد docstring (سطر ۹۶۶-۹۷۱): `should_stop` بین گام‌های شماره‌دار و قبل از هر دور ترمیم poll می‌شود؛ توقف → بازگشت همان‌وضعِ سند **بدون ذخیره** — سند روی دیسک دست‌نخورده و توضیح به کاربر با caller؛ دانه‌بندی «گام» است نه «کالِ تکی».
- منطق گام‌به‌گام:
  1. سطر ۹۷۳-۹۸۱: `say`/`stopped` داخلی؛ `data = data or blank_proposal()`؛ `data["user_description"] = description`.
  2. سطر ۹۸۳-۹۸۷: `[1/5] building the binding brief...` → `build_brief(description, language)`؛ `project_brief` و `detected_language` ثبت؛ پیام `name | type | language`.
  3. سطر ۹۸۹-۹۹۱: توقف → پیام `! stop requested - proposal not saved` و بازگشت.
  4. سطر ۹۹۳-۹۹۴: `[2/5]` → `fill_all(data, description, progress=say, should_stop=…)`؛ سپس همان بررسی توقف.
  5. سطر ۱۰۰۰-۱۰۰۲: `[3/5]` → `run_gates` → پیام تعداد پرچم‌خورده.
  6. سطر ۱۰۰۸-۱۰۱۲: `[4/5]` → `audit(data, progress=say)`؛ `data["audit"]` ثبت؛ پیام status و تعداد تناقض.
  7. سطر ۱۰۱۴-۱۰۲۶: حلقهٔ REPAIR تا `MAX_REPAIR_ROUNDS`: اگر نه failures بود نه contradictions → break؛ اگر توقف → بازگشت بدون ذخیره؛ `[5/5] repair round N` → `repair(...)` → `run_gates` دوباره → اگر هنوز failures، پیام «still flagged» → `audit(data)` دوباره و ثبت در `data["audit"]`.
  8. سطر ۱۰۲۸: پس از حلقه یک `run_gates` نهایی (refresh `issues/sufficient`) — بدون audit نهایی پس از آن.
  9. سطر ۱۰۲۹-۱۰۳۱: اگر `save` → `save_proposal(data, path)`؛ بازگشت data.
- توجه: برخلاف `quick`، اینجا `data["mode"]` ست نمی‌شود و کلیدهای `quick_mode/quick_degraded` پاک نمی‌شوند (بخش ۷).

### `_quick_prompt(description: str, language: str) -> str` — خطوط ۱۰۴۱-۱۰۹۴
- ورودی: توصیف + زبان. خروجی: متن کامل پرامپت تک‌کالی. raises: `FileNotFoundError` از `blank_proposal()` اگر الگو نباشد (داخل `try` خودِ `quick` ولی خارج از `except (AIError, BudgetExceeded)` — بخش ۷).
- منطق: (۱) سطر ۱۰۴۲-۱۰۴۶: inventory کامل سؤال‌ها از دیسک — `- "id" [section] question`؛ (۲) سطر ۱۰۴۷: همهٔ مقادیر `_SECTION_GUIDANCE` با « \| » چسبیده؛ (۳) پرامپت: «FAST proposal»، تولید بریف + همهٔ پاسخ‌ها در یک پاس، قوانین همان زبان/استک/طول («2-4 decisive sentences (60+ characters)»)، و شکل JSON خواسته‌شده: `{"brief": {…۱۸ فیلد…}, "answers": {"ov1": "…", …}}`.

### `_quick_fallback_brief(description: str, language: str) -> dict` — خطوط ۱۰۹۷-۱۱۲۳
- ورودی: توصیف + زبان. خروجی: بریف قاعده‌محور. raises: `ImportError` نظری از import داخل تابع.
- منطق: (۱) سطر ۱۱۰۶-۱۱۰۸: `detect_language` از `.intake` **به‌صورت محلی import** می‌شود (کامنت: script detection رایگان است)؛ `detected = language or detect_language(description)`؛ (۲) سطر ۱۱۰۹: خط اول توصیف نرمال‌شده؛ (۳) سطر ۱۱۱۰-۱۱۲۱: `dict(_BRIEF_KEYS)` + به‌روزرسانی: `project_name` = ۶۰ نویسهٔ خط اول یا «Quick Site»، `one_liner` = ۲۰۰ نویسهٔ اول توصیف، `content_language`/`ui_language` = detected، `ui_direction` = rtl برای Persian/Arabic، و یک assumption صادقانه: «quick mode fallback: the brief was not model-built; answer the flagged questions via the edit chat before relying on them»؛ (۴) سطر ۱۱۲۲: `_bind_stack_to_profile` تا quick build بتواند از روی قالب‌ها ادامه دهد. هیچ پاسخی جعل نمی‌شود — فیلدهای خاموش به پیش‌فرض `_BRIEF_KEYS` می‌مانند و `quick_degraded` را consumerها می‌بینند.

### `quick(description: str, *, data: dict | None = None, progress=None, save: bool = True, path: str = PROPOSAL_PATH, language: str = "", should_stop=None, budget: Budget | None = None) -> dict` — خطوط ۱۱۲۶-۱۲۲۳
- ورودی: توصیف + keyword-onlyها. خروجی: سند کامل (بعد از ذخیرهٔ اختیاری). raises: طبق docstring «quick never fails with a raw exception to the user (spec §3.3)» — با استثناهای بخش ۷ (missing template / meter).
- قرارداد docstring (سطر ۱۱۲۹-۱۱۴۱): standard حدود ۱۰-۲۰ کال در ۵ مرحله خرج می‌کند؛ quick همه را با «یک کال ساختاریافته + گیت‌های محلیِ رایگان» جایگزین می‌کند و audit مدل و repair را کلاً رد می‌کند. خرابی parse/schema فقط یک retry اصلاحی می‌گیرد (`ask_json` attempts=2) — محتوا هرگز بازنویسی نمی‌شود. endpoint مرده یا بودجهٔ تمام → اسکلت قاعده‌محور با پرچم `quick_degraded`. هر هزینه روی متر «proposal» و تل‌متری با سند ذخیره می‌شود.
- منطق گام‌به‌گام:
  1. سطر ۱۱۴۲-۱۱۴۷: `say`؛ `budget = budget or Budget.quick()`؛ `meter = budget.meter("proposal").start()`.
  2. سطر ۱۱۴۹-۱۱۵۱: `data = data or blank_proposal()`؛ `user_description`؛ `data["mode"] = "quick"`.
  3. سطر ۱۱۵۳-۱۱۵۷: کامنت قرارداد برچسب‌های شماره‌دار مثل `build_blueprint` — session خطوط «[n/m] label» را به شمارنده و برچسب نوار تبدیل می‌کند؛ بدون آن نوار فقط اسم مرحله را نشان می‌دهد و مالک فکر می‌کند کار دیگر گزارش نمی‌دهد (ریشهٔ باگ 5.13.2). `say("[1/3] drafting the proposal (one call)...")`.
  4. سطر ۱۱۵۹-۱۱۸۴: بلوک تلاش: `meter.charge()` (یک کال منطقی، retry شمایی داخلش) → `ask_json(_quick_prompt(...), …, want="object", attempts=2, max_tokens=_QUICK_MAX_TOKENS)`؛ اگر `raw["brief"]` dict نبود → `meter.count_retry()` و دقیقاً یک retry اصلاحیِ سطح شِما با پیوند پیام «missing the required "brief" object» و `attempts=1`؛ باز هم نبود → `raise AIError("quick proposal: 'brief' was not a JSON object")`. سپس `answers = raw.get("answers")` و `brief = _normalize_brief(brief_raw, language)`؛ `answers` غیر-dict → `{}`.
  5. سطر ۱۱۸۸-۱۱۹۲: `except (AIError, BudgetExceeded)` → `meter.degrade(f"one-call proposal unavailable: {exc}")` + پیام `[quick] model unavailable - writing the rule-based skeleton` + `brief = _quick_fallback_brief(...)` و `answers = {}`.
  6. سطر ۱۱۹۴-۱۱۹۵: `project_brief` و `detected_language` ثبت.
  7. سطر ۱۱۹۷-۱۲۰۵: `[2/3] applying the answers to the document...` — حلقهٔ `iter_items`: اگر پاسخی برای `item["id"]` در answers بود → `item["answer"] = answer` و `filled += 1` (توجه: فقط `answer`؛ `sufficient/consistent` دست نمی‌خورد چون هنوز گیت اجرا نشده)؛ `missing = count_questions - filled`؛ پیام `[quick] N answers in one call, M left for the edit chat`.
  8. سطر ۱۲۰۹-۱۲۱۴: `[3/3] local gates and save...` — `run_gates(data)` (رایگان) و `data["audit"] = {"status": "local_only_quick", "contradictions": cross_check(data)}` — پاسِ مدلِ audit انجام نمی‌شود (این دیگر نقطهٔ quick است).
  9. سطر ۱۲۱۶-۱۲۱۷: `data["quick_mode"] = True` و `data["quick_degraded"] = meter.degraded`.
  10. سطر ۱۲۱۹-۱۲۲۳: `meter.stop()`؛ `budget.save()`؛ اگر `save` → `save_proposal(data, path)`؛ بازگشت.
- نکته: `should_stop` در امضا پذیرفته می‌شود ولی **در بدنه هیچ‌جا poll نمی‌شود** — نیت مستند در session.py:584-588: quick از طراحی سند کامل ذخیره می‌کند حتی در مسیر degrade، پس توقف وسط کال چیزی برای بازگشت ندارد (بخش ۷).

### `apply_change(data: dict, request: str, progress=None, should_stop: Callable[[], bool] | None = None) -> dict` — خطوط ۱۲۳۱-۱۳۸۸
- ورودی: سند موجود + درخواست تغییر متنی. خروجی: گزارش `{"ok", "updated", "affected"?, "summary"?}` یا `{"ok": False, "error"/"stopped", "updated"}`. raises: هیچ. اثر جانبی: بریف/پاسخ‌های درون `data` و `data["audit"]` عوض می‌شود؛ ذخیره با caller است.
- قرارداد docstring (سطر ۱۲۳۶-۱۲۴۴): توقف قبل از موج بازنویسی یا در حین submitting → `{"ok": False, "stopped": True}` با `data` فقط در حافظهٔ caller نیمه‌به‌روز — دیسک دست‌نخورده و retry کل تغییر را تمیز replay می‌کند. نسخهٔ اولیه بعد از اینکه کاربر گفته بود چه می‌خواهد دوباره می‌پرسید و ۱-۲ پاسخ را وصله می‌کرد و ۵۶ پاسخِ دیگر سندِ قدیم را توصیف می‌کردند؛ اینجا اول بریف به‌روز، بعد بازتولید هر پاسخِ تحت‌تأثیر.
- منطق گام‌به‌گام:
  1. سطر ۱۲۵۰-۱۲۵۶: بریف و توصیف موجود؛ inventory همهٔ سؤال‌ها `"{id} [{section}] {question}"`.
  2. سطر ۱۲۵۸-۱۲۷۷: پرامپت دو-وظیفه‌ای: (۱) بریف کاملِ به‌روز با اعمال تغییر — هر فیلد بماند، فقط متأثرها عوض، core_features و explicitly_out_of_scope ناپیوسته و سازگار با has_payments؛ (۲) فهرست idهای همهٔ پاسخ‌های بازنویسی‌شدنی شامل اثرهای دومینویی («تغییر پرداخت، scope و data model و security و feature list را هم می‌گیرد»). خروجی: `{"brief": {…}, "affected_ids": [...], "summary": "one sentence"}`.
  3. سطر ۱۲۷۹-۱۲۹۱: `ask_json(…, temperature=0.2, max_tokens=4000)`؛ `AIError` → `{"ok": False, "error": str(exc), "updated": 0}` (سند دست‌نخورده)؛ payload غیر-dict → همان با پیام «change plan was not a JSON object».
  4. سطر ۱۲۹۳-۱۳۰۳: اگر `payload["brief"]` dict بود: merge محافظه‌کارانه — `dict(brief)` پایه و فقط کلیدهای عضو `_BRIEF_KEYS` از بریف جدید overwrite؛ اگر `has_payments` شد true، عناصر e-commerce از `explicitly_out_of_scope` حذف (همان invariant `_normalize_brief`)؛ `data["project_brief"] = merged` و `brief = merged`. توجه: این merge حتی وقتی بعداً «no answers matched» شود برمی‌گردد (بخش ۷).
  5. سطر ۱۳۰۵-۱۳۱۰: `affected` = idهای معتبر در سند؛ خالی → `{"ok": False, "error": "no answers matched the request", "updated": 0}`.
  6. سطر ۱۳۱۲-۱۳۱۵: پیام `N answers affected`؛ `reason = "the client changed the project: {request}"`؛ نقشهٔ id→بخش.
  7. سطر ۱۳۱۸-۱۳۲۸: `stopped()` و `guarded_repair` (poll قبل از کال → `_Stopped`)؛ poll اولیه → `{"ok": False, "stopped": True, "error": "stopped by request", "updated": 0}`.
  8. سطر ۱۳۳۰-۱۳۶۶: همان الگوی `fill_all`: استخر `MAX_WORKERS`، submit برای هر idِ موجود با `[reason, "must match the updated brief exactly"]`، لغو در حین submitting/حلقه، `_Stopped` → continue، نتیجهٔ غیرخالی → `answer` + `issues=[]` + `sufficient=None` + `consistent=None` و `updated += 1`.
  9. سطر ۱۳۶۸-۱۳۷۰: توقف پس از موج → `{"ok": False, "stopped": True, "error": "stopped by request", "updated": updated}` (سند نیمه‌به‌روز فقط در حافظه).
  10. سطر ۱۳۷۲-۱۳۷۸: `run_gates` + `audit(data)` + ثبت audit؛ اگر failures یا contradictions ماند → `repair(...)` → `run_gates` دوباره → `data["audit"] = audit(data)`.
  11. سطر ۱۳۸۰-۱۳۸۱: `data["confirmed"] = False` و `data["user_confirmed"] = False` (تغییر، تأیید قبلی را باطل می‌کند).
  12. سطر ۱۳۸۳-۱۳۸۸: بازگشت `{"ok": True, "updated": updated, "affected": affected, "summary": str(payload.get("summary") or "")}`.

### `render_markdown(data: dict, path: str = MARKDOWN_PATH) -> str` — خطوط ۱۳۹۶-۱۴۵۳
- ورودی: سند + مسیر خروجی. خروجی: متن Markdown نوشته‌شده (بازگشت متن هم می‌شود). raises: `OSError` از `atomic_write` (caller در `save_proposal` می‌خواباندش)؛ `KeyError` نظری اگر `project_proposal` نباشد (سطر ۱۴۳۶).
- منطق گام‌به‌گام:
  1. سطر ۱۳۹۷-۱۴۰۳: عنوان `# {project_name}` (پیش‌فرض «Project Proposal») + blockquote `one_liner`.
  2. سطر ۱۴۰۵-۱۴۲۴: اگر بریف هست: جدول `| Field | Value |` برای Type/Audience/Language/Payments(User accounts yes-no)/Stack(join "k: v")/Timeline/Budget — فقط سطرهای غیر-falsy؛ سپس دو سطر **In scope:** و **Out of scope:** اگر موجود.
  3. سطر ۱۴۲۶-۱۴۳۴: بخش `## Quality` با چهار بولت از `quality_report`: Answered k/n، Passed local checks k/n، Audit: status (c contradictions)، Score: x/100.
  4. سطر ۱۴۳۶-۱۴۴۹: برای هر بخش `## {Section Title}` و برای هر آیتم `### {question}` + پاسخ (یا `_Not answered yet_`)؛ وضعیت: `OK` اگر `sufficient` و `consistent is not False`؛ `EMPTY` اگر پاسخ خالی؛ وگرنه `NEEDS WORK`؛ اگر وضعیت != OK، خط `` `STATUS` - detail `` با detail = join `issues` یا «flagged by audit».
  5. سطر ۱۴۵۱-۱۴۵۳: `text = "\n".join(out)`؛ `atomic_write(path, text)`؛ بازگشت text.

## ۶) پوشش ترتیبی فایل

| خطوط | چه چیزی هست | چرا لازم است |
|---|---|---|
| ۱-۲۶ | Docstring ماژول | ثبت علت وجودی: نسخهٔ قدیم ۵-سؤالیِ بی‌حافظه سندهای متناقض می‌ساخت؛ نقشهٔ ۵ مرحله‌ای BRIEF/FILL/GATE/AUDIT/REPAIR قرارداد فکری کل فایل است |
| ۲۸-۳۶ | importهای stdlib | ابزارهای پایه (json/os/re/tempfile/unicodedata/Callable/ThreadPool) |
| ۳۸-۴۰ | importهای نسبی `paths` و `lib` | اتصال به زیرساخت مسیر و لایهٔ AI/بودجه |
| ۴۲-۴۵ | `PROPOSAL_PATH`/`BLANK_PATH`/`MARKDOWN_PATH` | سه مسیر بند‌های IO ماژول؛ تفکیک template از artifact طبق فلسفهٔ paths.py |
| ۴۷-۴۸ | `MAX_WORKERS`/`MAX_REPAIR_ROUNDS` | تیون‌پذیری از env بدون تغییر کد |
| ۵۰-۵۹ | `STAGE_COUNT=5` و `QUICK_STAGE_COUNT=3` + کامنت‌ها | قرارداد نوار پیشرفت صادقانه؛ جلوگیری از «قرض گرفتن» پیشرفت مرحله‌ای که اجرا نمی‌شود |
| ۶۱ | `MIN_ANSWER_CHARS = 60` | آستانهٔ واحد کیفیت پاسخ |
| ۶۴-۶۶ | بنر `# Storage` | مرزبندی خوانایی بخش ذخیره‌سازی |
| ۶۹-۷۱ | `blank_proposal` | منبع واحد الگوی خالی |
| ۷۴-۸۵ | `_keep_broken_copy` | حفظ سند خراب کاربر به‌صورت `.broken` |
| ۸۸-۱۲۲ | `load_proposal` | بارگیری مقاوم + ارتقای شمای v1→v2 درجا |
| ۱۲۵-۱۳۸ | `markdown_path_for` | مشتق مسیر md از JSON به‌جای مسیر ثابت پکیج |
| ۱۴۱-۱۴۷ | `save_proposal` | ذخیرهٔ اتمیک JSON + رندر md با شکست خاموش |
| ۱۵۰-۱۵۴ | `reset_proposal` | ریست تمیز از الگو |
| ۱۵۷-۱۵۹ | بنر `# Helpers` | مرزبندی |
| ۱۶۲-۱۸۲ | `iter_items`/`item_by_id`/`count_questions`/`count_unanswered` | ابزارهای پیمایش مشترک همهٔ مراحل (همچنین مورد استفادهٔ blueprint و session) |
| ۱۸۵-۱۹۰ | `_ARABIC_TO_PERSIAN`/`_ARABIC_INDIC` | جدول‌های نرمال‌سازی حروف/ارقام |
| ۱۹۳-۲۰۳ | `normalize_text` | تمیزکاری خروجی مدل (NFC، حروف عربی، RLM/LRM، فاصله‌ها) |
| ۲۰۶-۲۱۱ | `_script_ratio` | سنجش نسبت اسکریپت برای گیت زبان |
| ۲۱۴-۲۳۹ | بنر Stage 3 + `_DECISION_REQUIRED`/`_LANG_THRESHOLD`/`_LANG_DEFAULT`/`_PAYMENT_WORDS`/`_ECOMMERCE_OUT`/`_AUTH_WORDS` | دادهٔ گیت‌های قطعی |
| ۲۴۲-۳۰۸ | `gate_answer` | قضاوت تک‌پاسخ بدون هیچ API |
| ۳۱۱-۳۲۱ | `run_gates` | اجرای گیت روی همهٔ پاسخ‌ها + ثبت `issues/sufficient` |
| ۳۲۴-۳۴۷ | بنر Stage 1 + `_BRIEF_KEYS` | قرارداد ۱۸-فیلدی بریف با پیش‌فرض‌ها |
| ۳۵۰-۴۰۹ | `build_brief` + پرامپت | کال یک‌گانهٔ بریف الزام‌آور |
| ۴۱۲-۴۵۰ | `_normalize_brief` | قفل نوع/پیش‌فرض + مقدم‌بودن تشخیص اسکریپت + اتصال استک به پروفایل + ناپیوستگی scope |
| ۴۵۳-۴۵۴ | `_brief_block` | رندر JSON بریف برای پرامپت‌ها |
| ۴۵۷-۴۶۸ | بنر Stage 2 + `_SECTION_GUIDANCE` | راهنمای ۶ بخش تخصصی |
| ۴۷۱-۵۲۲ | `_fill_section` | کال پاسخ‌دهی یک بخش با بریف الزام‌آور |
| ۵۲۵-۵۳۲ | `class _Stopped` | استثنای سیگنال توقف (قرارداد مشترک با blueprint) |
| ۵۳۵-۵۹۴ | `fill_all` | پر کردن موازی همهٔ بخش‌ها با توقف‌پذیری موج‌محور |
| ۵۹۷-۶۱۷ | بنر Stage 4 + `_PRIMARY_DATABASES`/`_DB_ALIASES`/`_AUDIT_IDS` | دادهٔ audit محلی و محدودهٔ پاسِ مدل |
| ۶۲۰-۶۲۲ | `_canonical_db` | یکانچه‌سازی نام دیتابیس |
| ۶۲۵-۶۵۶ | `cross_check` | کشف قطعی تناقض دیتابیس در کل سند |
| ۶۵۹-۷۵۲ | `audit` | لایهٔ ۱ قطعی + لایهٔ ۲ مدلِ باریک، fail-closed |
| ۷۵۵-۸۰۰ | بنر Stage 5 + `_repair_one` | بازنویسی هدفمند یک پاسخ معیوب |
| ۸۰۳-۸۱۱ | `_context_for` | هم‌بافت پاسخ‌های مرتبط برای ترمیم |
| ۸۱۴-۸۵۷ | `repair` | موج موازیٔ ترمیم فقط برای مردودها |
| ۸۶۰-۸۹۸ | بنر Orchestration + `quality_report` | نمرهٔ ۰-۱۰۰ و گزارش کیفی (مصرف proposal_runner و render_markdown) |
| ۹۰۱-۹۵۵ | `_bind_stack_to_profile`/`_same_technology` | چسباندن بریف به پروفایل ساخت واقعی با ثبت فرض |
| ۹۵۸-۱۰۳۱ | `build_proposal` | رهبر ۵ مرحله‌ای با توقف‌پذیری گام‌محور و ذخیرهٔ اختیاری |
| ۱۰۳۴-۱۰۳۸ | بنر Fast Mode + `_QUICK_MAX_TOKENS` | آستانهٔ توکن مسیر تک‌کالی |
| ۱۰۴۱-۱۰۹۴ | `_quick_prompt` | پرامپت یک‌جای بریف+پاسخ‌ها با inventory کامل سؤال‌ها |
| ۱۰۹۷-۱۱۲۳ | `_quick_fallback_brief` | اسکلت قاعده‌محور صادقانه برای عدم دسترسی مدل |
| ۱۱۲۶-۱۲۲۳ | `quick` | کل سند در یک کال + گیت محلی + برچسب‌های [n/3] + بودجه/متر/تله‌متری + degrade |
| ۱۲۲۶-۱۲۲۸ | بنر `# Change requests` | مرزبندی |
| ۱۲۳۱-۱۳۸۸ | `apply_change` | به‌روزرسانی بریف + بازتولید پاسخ‌های متأثر + توقف‌پذیری + تأییدمجدد |
| ۱۳۹۱-۱۴۵۳ | بنر Markdown + `render_markdown` | نسخهٔ انسانی‌خوان سند کنار JSON |

## ۷) بازبینی سخت‌گیرانه

1. **Import مرده — خط ۳۳:** `tempfile` وارد می‌شود و در هیچ سطری استفاده نمی‌شود (تنها وقوع در کل فایل همان خط import است). بدهی آرایشی.
2. **`quick` پارامتر `should_stop` را می‌پذیرد و هرگز poll نمی‌کند — خط ۱۱۲۸ در برابر ۱۱۲۶-۱۲۲۳:** session آن را پاس می‌دهد (session.py:583) ولی بدنهٔ quick هیچ `stopped()`/`should_stop()` ندارد؛ نتیجه: درخواست توقف در طول کالِ یک‌جابه کل کال تا انتها می‌رود و سند ذخیره می‌شود. با کامنت session.py:584-588 و worklog 5.13.2 (فرود صادقانه روی review) **نیت‌مند** است، اما در سطح API یک پارامتر بی‌اثر است و امضای تابع قراردادی را که اجرا نمی‌کند وعده می‌دهد.
3. **شِکاف fail-safe در quick با الگوی گم‌شده — خط ۱۱۶۲:** `_quick_prompt` به `blank_proposal()` (دیسک) تکیه دارد؛ اگر `proposal_blank.json` غایب باشد `FileNotFoundError` پیش از `ask_json` بالا می‌آید و چون `except` سطر ۱۱۸۸ فقط `(AIError, BudgetExceeded)` است، وعدهٔ docstring «quick never fails with a raw exception (spec §3.3)» در این سناریو نقض می‌شود.
4. **load_proposal روی شکل بدِ JSON ممکن است کرش کند — خط ۱۰۶:** نگهبان سطر ۹۹ فقط «وجود کلید» را می‌بیند؛ اگر `project_proposal` مقدار غیر-dict (مثلاً list) باشد، `.get(section, [])` در حلقهٔ ارتقای شما `AttributeError` می‌دهد و به‌جای fallback به الگو، استثنا به caller می‌رود (مصرف‌کنندهٔ اصلی session.py:560).
5. **علامت سؤال فارسی در گیت نادیده گرفته می‌شود — خط ۲۵۸:** فقط `endswith("?")` (ASCII) بررسی می‌شود؛ پاسخ فارسی که با «؟» (U+061F) تمام شود «پاسخ‌سؤالی» حساب نمی‌شود — برای محصولی که زبان فارسی شهروند درجه‌یک است، یک لبهٔ واقعی گیت.
6. **گیت‌های keyword-محور دو-زبانه ناقص‌اند — خطوط ۲۲۵-۲۳۹، ۲۷۷-۲۹۴:** `_ECOMMERCE_OUT` فقط ۳ عبارت فارسی دارد و عبارت‌هایی مثل «فروشگاه ساخته نمی‌شود» یا «پرداختی در کار نیست» را نمی‌گیرد؛ به همین شکل استثنای «admin/مدیر» در سطر ۲۹۱ هر پاسخِ دارای کلمهٔ مدیر (حتی برای کاربر عادی) را معاف می‌کند. پوشش مثبت، پوشش منفی سوراخ است — ریسک پذیرفته‌شدهٔ طراحی ولی ارزش ثبت.
7. **`apply_change` بریف را قبل از اطمینان از matched بودن پاسخ‌ها به‌روز می‌کند — خطوط ۱۲۹۳-۱۳۱۰:** اگر `affected_ids` خالی دربیاید تابع `ok: False` برمی‌گرداند، ولی `data["project_brief"]` همین حالا merge شده؛ چون session.py:572 بدون نگاه به `ok` ذخیره می‌کند، می‌توان سندی روی دیسک داشت که بریفش جدید و هر ۵۸ پاسخش قدیمی/پرچم‌دار نشده‌اند و `confirmed` هم ریست نشده. تعامل cross-file (proposal_engine.py:1296-1310 + session.py:561-572).
8. **`_same_technology` زیررشته‌ای است و می‌تواند هم‌خانواده‌های غیرمعادل را یکی بگیرد — خطوط ۹۴۹-۹۵۵:** `_same_technology("React Native", "React (Vite)")` → True (توکن «react» در هر دو)؛ یعنی اگر مدل React Native اعلام کند، `_bind_stack_to_profile` آن را «همان پروفایل» می‌داند و سند می‌تواند React Native وعده دهد در حالی که artifact وبِ React است. لبهٔ نادر ولی مفهومی.
9. **اجبار bool با set بسته — خط ۴۲۶:** `"true"/"yes"/"1"` فقط accepted؛ خروجی‌هایی مثل `"true (client confirmed)"` یا `"Yes, payments"` → False. سکوتِ نادرستِ هم‌جهت با fail-safe (پرداخت را کور می‌کند) ولی می‌تواند scope را با متن سند ناسازگار کند.
10. **`fill_all` پاسخ بخش‌های در-پرواز را حتی با درخواست توقف می‌نویسد — خطوط ۵۶۹-۵۹۰:** مستندِ docstring است (توقف در یک موج فرود می‌آید) و چون `build_proposal` در مسیر توقف ذخیره نمی‌کند بی‌ضرر است؛ فقط حافظهٔ caller آلوده می‌شود. همین الگو در `apply_change` اما با رفتار متفاوت است: آنجا اگر پس از موج توقف رسیده باشد `updated` گزارش می‌شود و caller نباید ذخیره کند — session رعایت می‌کند (session.py:564-571).
11. **عدم تقارن quick/standard در برچسب سند — خط ۱۱۵۱ در برابر غیابش در build_proposal:** `quick` سطر `data["mode"] = "quick"` می‌نویسد ولی `build_proposal` هیچ `mode`/پاک‌سازی `quick_mode`/`quick_degraded` ندارد؛ سند quick که بعداً با standard بازتولید شود (بدون reset) همچنان `quick_mode: true` حمل می‌کند. ناسازگاری شمایی خفیف.
12. **`audit` quick بدون کلید `ai` — خطوط ۱۲۱۱-۱۲۱۴:** مستند `quality_report` به `status` و `contradictions` اکتفا می‌کند، ولی هر consumer آینده‌ای که `data["audit"]["ai"]` را بخواند روی سند quick با `KeyError` می‌خورد (سند standard همیشه `ai` دارد).
13. **آخرین `run_gates` بعد از حلقهٔ repair بدون audit پس از آن — خط ۱۰۲۸:** اگر دور آخر ترمیم، contradictions را حل کرده باشد ولی گیت جدیدی خراب کند، `data["audit"]` از `audit()` پیشین می‌ماند و `consistent` آیتم‌ها ممکن است با وضعیت نهایی گیت‌ها هم‌زمان نباشد؛ اثر عملی کم (سند ذخیره‌شده فقط گزارش کیفی کمی stale).
14. **`avg_answer_chars` خالی‌ها را هم میانگین می‌گیرد — خط ۸۷۹-۸۸۰:** «میانگین طول پاسخ» در واقع میانگین طول *فیلد پاسخ* است؛ سند نیمه‌پر عدد را پایین می‌کشد. صرفاً دلالت معنایی.
15. **قفل env در زمان import — خطوط ۴۷-۴۸:** مقدار غیرعددی در `LAZARUS_WORKERS`/`LAZARUS_REPAIR_ROUNDS` کل ماژول را در import با `ValueError` می‌اندازد (نه در زمان اجرا). selftest و تست‌ها پوشش نمی‌دهند.
16. **TODO/کد مرده:** هیچ TODO/FIXME/XXX در فایل نیست (بررسی شد). کد مردهٔ صریح فقط import `tempfile` است. `MARKDOWN_PATH` به‌عنوان پیش‌فرض آرگومان فقط برای سازگاری API نگه داشته شده (نه مسیر عملیاتی، سطر ۱۴۱-۱۴۵).
17. **امنیت/کارایی:** پرامپت‌ها متن خام کاربر را بین `"""` تزریق می‌کنند (خطوط ۳۶۴، ۴۸۲، ۷۶۸، ۱۰۵۱، ۱۲۶۰) — از آنجا که خروجی فقط به سند proposal می‌رود و اجرای کدی در میان نیست، سطح حمله محدود است؛ ولی درخواست کاربر می‌تواند مستقیماً جهت‌گیری مدل را عوض کند (طبیعت محصول). از نظر کارایی: همهٔ IO دیسک اتمیک و کال‌ها موازی با سقف `MAX_WORKERS`؛ `_quick_prompt` هر بار الگو را از دیسک می‌خواند (سطر ۱۰۴۴) — هزینهٔ ناچیز.

## ۸) اتصال‌ها

### چه کسانی این فایل را import/فراخوانی می‌کنند (Grep در src/ و tests/)

**در `src/`:**
| مصرف‌کننده | دقیقاً چه می‌برد |
|---|---|
| `modules/session.py` (import در سطر ۳۵-۳۶) | `load_proposal` (۵۶۰، ۶۶۷)، `STAGE_COUNT` (۵۵۸، ۵۹۳)، `apply_change` (۵۶۱)، `quick` (۵۷۷)، `QUICK_STAGE_COUNT` (۵۸۰)، `build_proposal` (۵۹۰)، `save_proposal` (۵۷۲)، `iter_items` (۱۲۸۱)؛ تست‌ها نیز `S.proposal_engine` را monkeypatch می‌کنند |
| `engine/proposal_runner.py:37-47` | `PROPOSAL_PATH, apply_change, build_proposal, iter_items, load_proposal, markdown_path_for, quality_report, reset_proposal, save_proposal` — پوستهٔ گفتگوی CLI |
| `engine/blueprint_engine.py:67-68` | `_Stopped` (قرارداد سطحی، noqa: F401), `iter_items`, `normalize_text` |
| `engine/blueprint_units.py:22` | `_Stopped`, `normalize_text` |
| `engine/blueprint_stages.py:17` | `iter_items` |
| `engine/blueprint_runner.py:49` | `PROPOSAL_PATH`, `load_proposal` — ورودی blueprint همین proposal.json است |
| `engine/test_runner.py:71-75, 1479-1483, 1545, 1627-1630` | selftest: `blank_proposal, count_questions, count_unanswered, gate_answer, item_by_id, load_proposal, normalize_text, quality_report, render_markdown, save_proposal, _script_ratio, build_proposal, iter_items, _LANG_DEFAULT, _LANG_THRESHOLD, apply_change` |
| `modules/executor.py:5`, `engine/__init__.py:7`, `engine/lib.py:574` | فقط ارجاع مستندی (docstring/comment: جایگاه پایپ‌لاین و مهاجرت `PLACEHOLDERS` به lib) |

**در `tests/`:**
| تست | چه قراردادی را قفل می‌کند |
|---|---|
| `test_artifacts.py` | `blank_proposal/save_proposal/load_proposal/markdown_path_for/PROPOSAL_PATH/BLANK_PATH/MARKDOWN_PATH` — ذخیرهٔ دو مسیر جدا، بازنویسی، پوشش `.broken`، جاافتادن md با `render_markdown` خراب |
| `test_proposal_gates.py` | `gate_answer/run_gates/audit/cross_check/apply_change/render_markdown/iter_items/item_by_id` — گیت‌های قطعی، fail-closed بودن audit، merge تغییر |
| `test_quick_mode.py` | `quick` (پاس کردن همهٔ idها در یک کال، degrade، رفتار زبان فارسی) و `_normalize_brief` |
| `test_stop_signal.py` | توقف از طریق session روی `load_proposal/build_proposal/apply_change/save_proposal` |
| `test_brief_guarantees.py` | `build_brief` (زبان فارسی/عربی → rtl و …)، `_bind_stack_to_profile`، `_same_technology` |
| `test_shared_tools.py:43` | برابری `PLACEHOLDERS` بین proposal_engine و blueprint_engine (یک منبع در lib) |
| `test_quick_stage_notes.py` | برچسب‌های `[n/3]` و `[n/5]` و dispatch سشن به `quick`/`build_proposal` |
| `test_session.py`, `test_retry_visibility.py`, `test_runner_hygiene.py` | monkeypatch `load_proposal` و استفادهٔ عمومی `pe` در hygiene |
| `tests/test_quick_mode.py:288` | import مستقیم `_normalize_brief` (سمت خصوصی) |

### این فایل چه چیزهایی را مصرف می‌کند
- `paths.artifact` / `paths.template` — تعیین سه مسیر در سطر ۴۲-۴۵ (کارکرد زمان import).
- `lib.ask_json` — تنها نقطهٔ تماس مدل: `build_brief` (۴۰۱)، `_fill_section` (۵۰۶)، `audit` (۷۰۸)، `_repair_one` (۷۸۷)، `quick` (۱۱۶۱ و ۱۱۷۲)، `apply_change` (۱۲۸۰).
- `lib.Budget/BudgetExceeded` — فقط در `quick`: `Budget.quick()`، `meter("proposal").start()`، `charge/count_retry/degrade/stop`، `budget.save()`، `meter.degraded`.
- `lib.AIError` — سیگنال شکست لایهٔ مدل که در `audit`/`_repair_one`/`quick`/`apply_change` گرفته و در `build_brief`/`_fill_section` رها می‌شود.
- `lib.atomic_write` — نوشتن JSON (۱۴۲) و Markdown (۱۴۵۲).
- `lib.contains` / `lib.PLACEHOLDERS` — گیت‌ها و پاک‌سازی out_of_scope (۲۵۴، ۲۷۸، ۲۸۴، ۲۹۰، ۴۴۸، ۱۳۰۰).
- `.intake.detect_language` — فقط در مسیر fallback quick (۱۱۰۶).
- مصرف‌کنندهٔ فیزیکی خروجی: `proposal.json` و `proposal.md` در workspace پروژه (`paths.workspace()`).

---

## به‌روزرسانی STATE — کارت ۰: رزرو اتمی در quick() (2026-10-16)

> نویسنده: عامل STATE · PR: agent/state/budget-contract

`quick()` (بخش «the spend و API در 1153-1206 فعلی») به‌جای `meter.charge()` اکنون `budget.reserve_call("proposal")` می‌سازد — رزرو اتمی پیش از هر send (CORE-PERSIST-005) — و آن را با `lib.set_call_reservation()` روی thread می‌گذارد؛ هر دو `ask_json` (اصلی و schema-retry) درون همان رزرو در `try/finally` اجرا می‌شوند و `clear_call_reservation()` همیشه پاک می‌کند. اثر: هر تلاش فیزیکی (parse retry و transport retry) پیش از send گیت می‌شود (total cap تمام → صفر HTTP و مسیر skeleton)، در `attempts`/`retries` متر صادقانه شمرده می‌شود و timeout HTTP به زمان باقی‌مانده محدود است. شمارش دستی `count_retry()` schema-retry حذف شد — شمارش توسط رزرو انجام می‌شود و دیگر مضاعف نمی‌شود. سمت لغو (polling should_stop در همین تابع) در PR جداگانهٔ PB-10 می‌آید.
## به‌روزرسانی STATE — PB-02: اتمی‌شدن apply_change (2026-10-16)

> نویسنده: عامل STATE · PR: agent/state/pb02-atomic-apply-change

`apply_change()` کل بازنویسی (merge brief، موج پاسخ، گیت‌ها، audit، repair) را روی `copy.deepcopy(data)` اجرا می‌کند و تنها نقطهٔ commit، `source.clear(); source.update(data)` درست قبل از بازگشت `ok:True` است. مسیرهای خطا (AIError، payload غیر-dict، affected_ids تهی، stop پیش/حین موج) بدون هیچ commit برگشت می‌خورند — سند caller بایت‌به‌بایت دست‌نخورده می‌ماند و `confirmed`/`user_confirmed` فقط در موفقیت باطل می‌شوند. docstring به قرارداد تازه به‌روز شد. (قبلاً merge در ۱۳۰۲ پیش از validate انجام می‌شد و session.py نتیجهٔ ok:false را persist می‌کرد.)
## به‌روزرسانی STATE — PB-05: گیت ساختاری load_proposal (2026-10-16)

> نویسنده: عامل STATE · PR: agent/state/pb05-loader-gates

شرط load_proposal از «وجود کلید project_proposal» به «project_proposal باید dict باشد» سخت‌گیرانه شد؛ `{"project_proposal": []}` که قبلاً در حلقهٔ ارتقای schema با AttributeError می‌مرد، اکنون مثل JSON خراب قرنطینهٔ `.broken` می‌شود و blank template برمی‌گردد. مسیر syntax-خراب (`_keep_broken_copy`) دست‌نخورده است.
## به‌روزرسانی STATE — PB-10: polling لغو در quick() (2026-10-16)

> نویسنده: عامل STATE · PR: agent/state/pb10-quick-stop

`quick()` اکنون `should_stop` را در هر مرزی که هزینه یا mutation دارد poll می‌کند: **پیش از charge** (stop از پیش ثبت‌شده → هیچ کال، هیچ ذخیره، بازگشت با `quick_stopped: True`)، **پس از بازگشت کال** (بدون schema-retry، بدون گیت‌ها، بدون persist)، و **پیش از persist** (آخرین گیت قبل از نوشتن دیسک). قرارداد: ران متوقف‌شده هیچ چیز روی دیسک نمی‌نویسد و نشان `quick_stopped` را برمی‌گرداند؛ stop پس از persist نشان ندارد و سند کامل روی دیسک همان فرود عادی صادق است. مصرف‌کننده: session.py (شاخهٔ quick عمق) نشان را می‌بیند و به IDLE + پیام retry می‌نشیند. (سیم‌کشی رزرو اتمی بودجه در PR جداگانهٔ کارت ۰ می‌آید و با این تغییر تداخل متنی جزئی دارد.)

## بسته‌شدن PB-09 (PR #67)

پنجرهٔ نفی محدود: `_negation_cancels` (۴۰ نویسه پیش از hit؛ no/not/without/excluded/out of scope + بدون/نباید/فاقد/جز) و `_denial_hit` (اولین ذکر مثبت) در گیت payments/auth و در cross_check پایگاه‌داده — «no payments» و «does not use MySQL» انکارند نه ذکر؛ نفی دوردست حاکم نیست و ذکر مثبت همچنان تضاد است. تست قدیمی proposal_gates که رفتار باگ‌دار را قفل کرده بود به هر دو نیمهٔ صادق بازنویسی شد. پروب‌ها: `tests/test_pb09_negation.py`.

## به‌روزرسانی STATE — STANDARD-CAPS-012: سقف سخت مراحل پروپوزال استاندارد (2026-10-18)

> نویسنده: عامل A · PR: #74 (feat/standard-proposal-caps)

`build_proposal()` اکنون پارامتر `budget` دارد (پیش‌فرض `Budget.standard()` کپ‌دار) و هر مرحله سنجهٔ خودش را start/stop می‌کند: brief → `meter("brief")`، fill → `meter("fill")`، audit → `meter("audit")` و یک سنجهٔ `meter("repair")` روی کل فاز repair (نه هر دور). کال brief و audit روی thread ارکستراتور رزرو می‌شوند؛ `_fill_section` و `_repair_one` چون روی worker thread اجرا می‌شوند، رزرو را **داخل خود worker** نصب می‌کنند (seam رزرو thread-local است؛ تست اختصاصی `test_fill_workers_route_sends_through_the_reservation` میز attempts متر را قفل می‌کند). قرارداد دگریـد به‌جای مرگ: شکست/اتمام بودجهٔ brief → `_fallback_brief` قاعده‌محور مشترک با پرچم `brief_degraded: True` (سند کامل به session می‌رسد، نه استثنای خام)؛ `fill_all` سکشن‌های BudgetExceeded را مثل AIError با خط «section unavailable» رد می‌کند؛ audit پس از BudgetExceeded وضعیت `partial` صادق می‌دهد و cross-check قطعی همچنان اجرا شده؛ دورهای repair با بودجهٔ سوخته صفر بازنویسی و بدون استثنا تمام می‌شوند. `budget.save()` تلهمتری مراحل را کنار سند می‌نویسد. تست‌ها: `tests/test_standard_proposal_caps.py` (۸ پروب)؛ دو قرارداد قدیمی به‌روز شدند (`test_standard_budget_has_no_caps` → `test_standard_budget_caps_the_proposal_stages`، stubهای stop_signal به امضای **k).
