# مستند کامل فایل `src/lazarus/engine/test_runner.py`

> تولیدشده در بازبینی عمیق ۴-عاملی LAZARUS · commit 00c699e · tag v5.13.3 · 2026-10-16

## ۱) شناسنامه

| ویژگی | مقدار |
|---|---|
| مسیر | `src/lazarus/engine/test_runner.py` |
| تعداد خطوط واقعی | ۱۷۶۶ (`wc -l`) · حجم ۹۱٬۲۲۰ بایت |
| نوع فایل | Python 3 (ماژول اجرایی CLI، با shebang `#!/usr/bin/env python3` در خط ۱) |
| جایگاه در پکیج | `lazarus.engine` — کنار موتورهای proposal/blueprint/compiler/assembler/editor/intake |
| نقش یک‌خطی | خودآزمون (self-test) موتور LAZARUS: ۲۲۱ چک آفلاین قطعی بدون هیچ کال API + ۱۲ سناریوی سرتاسری با شبکه + یک سناریوی change flow؛ اجرا با `python -m lazarus.engine.test_runner` |

ماژول دو لایه دارد که هر دو در docstring خط ۲–۲۴ اعلام شده‌اند:
- **OFFLINE**: چک‌های قطعی parsing/ذخیره‌سازی/گیت‌های کیفیت/کامپایلر/پرامپت/ویرایشگر/intake — «کمتر از یک ثانیه، بدون API» (خط ۷–۸). این لایه «همان‌جایی است که تست‌سوت CMS پوشش نمی‌دهد» (خط ۲۱–۲۳).
- **SCENARIOS**: ۱۲ درخواست کاربر که سرتاسر از پایپ‌لاین واقعی عبور داده می‌شوند و برای خطاهای موتور قدیم بازرسی می‌گردند: سؤال بی‌پاسخ، عبارت placeholder، ترکیب زبان‌ها، تناقض scope و رانش stack (خط ۱۰–۱۳).

## ۲) جایگاه در معماری

این فایل نقطهٔ ورود مستقلِ «سبزی موتور» است و هیچ ماژولی از src آن را import نمی‌کند؛ از بیرون به‌صورت `python -m lazarus.engine.test_runner` اجرا می‌شود (خط ۱۵–۱۹). CI آن را به‌عنوان step جداگانه «Engine self-test (offline, no API calls)» اجرا می‌کند (`.github/workflows/ci.yml:29-30`، با توضیح «۲۲۱ چک» در خط ۲۵) و چک‌لیست PR هم آن را دروازهٔ دستی اعلام کرده است (`.github/pull_request_template.md:18`). علاوه بر CI، تست‌سوت pytest آن را دوبل‌پوشش می‌کند: `tests/test_engine_selftest.py:20` شش لایهٔ آفلاین را پارامتریزه‌شده اجرا و `tests/test_runner_hygiene.py:22` بهداشت خود هارنس (OUTPUT_DIR، فرمول اسکریپت، برچسب AI-DEPENDENT) را قفل می‌کند. مالکیت محتوایی آن کل موتور است: از `proposal_engine` و `blueprint_engine` تا `compiler_engine`، `assembler`، `editor` و `intake` — یعنی یکتا‌جایی است که همهٔ لایه‌ها را با هم و بدون API می‌آزماید. خروجی نهایی یک جدول جمع‌بندی و کد خروج ۰/۱ است که مستقیم به CI گره خورده (خط ۱۷۶۲).

## ۳) وابستگی‌ها

| واردشده | از کجا | دقیقاً برای چه |
|---|---|---|
| `argparse` | stdlib (خط ۲۸) | ساخت CLI با `--offline`، `--only`، `--skip-change` در `main` (خط ۱۷۰۳–۱۷۰۷) |
| `json` | stdlib (خط ۲۹) | نوشتن/خواندن schema قدیمی در تست migration (خط ۲۲۰)، `_canonical` (خط ۶۷۶)، خواندن فایل سناریو (خط ۱۵۸۵)، deep-copy دستی یک instruction (خط ۱۰۷۳) |
| `os` | stdlib (خط ۳۰) | `os.path/makedirs/remove/rmdir-مسیرها`، `os.symlink`، `os.environ` غیرمستقیم |
| `sys` | stdlib (خط ۳۱) | `sys.exit(1 if failed else 0)` در خط ۱۷۶۲ |
| `tempfile` | stdlib (خط ۳۲) | `OUTPUT_DIR = os.path.join(tempfile.gettempdir(), "lazarus_engine_test_output")` خط ۴۴ |
| `time` | stdlib (خط ۳۳) | زمان‌گیری سناریوها: `started = time.time()` خط ۱۴۹۱ و `elapsed` خط ۱۵۰۳ |
| `lib.utf8_console()` | `.lib` (خط ۳۷–۳۹، import-time) | اجبار UTF-8 کنسول ویندوز پیش از هر print فارسی |
| `lib.extract_json, extract_json_array` | `.lib` (خط ۷۰، داخل `test_offline`) | چک‌های استخراج JSON |
| `lib.STATS` | `.lib` (خط ۱۷۵۶، داخل `main`) | گزارش calls/retries/failures |
| `blank_proposal, count_questions, count_unanswered, gate_answer, item_by_id, load_proposal, normalize_text, quality_report, render_markdown, save_proposal` | `.proposal_engine` (خط ۷۱–۷۵، داخل `test_offline`) | چک‌های schema/نرمال‌سازی/گیت/ذخیره‌سازی/markdown |
| `proposal_engine` (ماژول) | `.proposal_engine` (خط ۱۱۱، داخل `test_offline`) | `iter_items` برای یکتایی idها |
| `blueprint_engine as bp` | `.blueprint_engine` (خط ۳۶۳، داخل `test_blueprint_offline`) | `blank_blueprint/validate/mark_done/save_blueprint/load_blueprint/is_done/_run_units/Budget/mark_failed/attempts_on/_is_quota_error/QUOTA_WALL/MAX_WORKERS/remaining_units/_type_names/errors_of/entity_classes/AIError` |
| `blueprint_engine as be` | (خط ۶۸۹، داخل `test_compiler_offline`) | `validate`، `entity_classes` |
| `compiler_engine as ce` | (خط ۶۹۰، داخل `test_compiler_offline`) | `compile_blueprint/save_program/load_program/disassemble/CompileError/_SECTION_CHECKS` |
| `isa` | (خط ۶۹۱، داخل `test_compiler_offline`) | `isa.validate_program` روی برنامهٔ بازخوانده (خط ۹۰۶) |
| `reference_rom` | (خط ۶۹۲ و ۹۴۲) | `reference_rom.blueprint()` — بلوپرینت مرجع تازه‌نسخ |
| `assembler` | (خط ۹۳۹، داخل `test_assembler_offline`) | `assemble_program/assemble/_component_contract/AssemblyError` و NamedTuple `Prompt` |
| `shutil` | stdlib (خط ۱۱۰۱، داخل `test_editor_offline`) | `rmtree` پوشهٔ ریشهٔ ویرایشگر (خط ۱۱۱۰ و ۱۲۴۷) |
| `MAX_FILE_BYTES, Editor, EditorError` | `.editor` (خط ۱۱۰۳) | محصورسازی/سقف حجم/چرخهٔ undo |
| `MAX_USELESS, IntakeSession, detect_language, local_readiness, screen_message` | `.intake` (خط ۱۲۶۷–۱۲۷۰) | چک‌های گیت intake با `use_model=False` |
| `classify_intent` | `.proposal_runner` (خط ۱۴۲۰، داخل `test_intake_offline`) | چک‌های حلقهٔ review |
| `_script_ratio as _script_share, blank_proposal, build_proposal, count_questions, count_unanswered, gate_answer, iter_items, load_proposal, quality_report` | `.proposal_engine` (خط ۱۴۷۹–۱۴۸۳، داخل `run_scenario`) | اجرای پایپ‌لاین واقعی و بازرسی خروجی |
| `_LANG_DEFAULT, _LANG_THRESHOLD` | `.proposal_engine` (خط ۱۵۴۵) | آستانهٔ سهم اسکریپت per-section برای چک زبان |
| `apply_change, blank_proposal, build_proposal, gate_answer, item_by_id, iter_items, save_proposal` | `.proposal_engine` (خط ۱۶۲۷–۱۶۳۰، داخل `test_change_flow`) | سناریوی افزودن پرداخت و انتشار تغییر |

## ۴) ثابت‌ها و متغیرهای سطح ماژول

| نام | نوع | مقدار/پیش‌فرض | نقش و اثر |
|---|---|---|---|
| `OUTPUT_DIR` | `str` | خط ۴۴: `os.path.join(tempfile.gettempdir(), "lazarus_engine_test_output")` | پوشهٔ scratch همهٔ آرتیفکت‌های هارنس. کامنت خط ۴۱–۴۳: قبلاً داخل پکیج بود و `src/` (و site-packages نصب‌شده) را آشغال می‌کرد؛ tempdir بیرون از هر دو جهان است. `tests/test_engine_selftest.py:37` آن را با monkeypatch به tmp_path هدایت می‌کند و `test_runner_hygiene.py:93-98` می‌قفلد که داخل پکیج نباشد. |
| `results` | `list[tuple[str, bool, str]]` | خط ۴۶: `[]` | انباشتگر سراسری همهٔ `record()`ها (نام، گذراندن، جزئیات)؛ در پایان `main` شمارش/گزارش/exit code از همین ساخته می‌شود (خط ۱۷۴۶–۱۷۵۳). در حالت pytest، `test_engine_selftest.py:39-45` قبل/بعد هر لایه `tr.results.clear()` می‌کند. |
| `_MISSING` | `object` (sentinel) | خط ۶۴۲: `object()` | نشانهٔ «pointer نیافت» برای `_resolve`؛ جدا از `None` تا گرهٔ واقعیِ null از miss تمیز داده شود. |
| `SCENARIOS` | `list[tuple[int, str, str, str]]` | خط ۱۴۳۹–۱۴۷۵ | ۱۲ سناریوی شبکه‌دار. کلیدهای درونی: ۱ «Minimal English» /"I want a personal blog"/English · ۲ «Detailed e-commerce» فروشگاه کیسهٔ چرمی با سبد خرید، Stripe و داشبورد سفارش/English · ۳ «Persian corporate» «یک وبسایت شرکتی برای کسب و کارم بساز»/Persian · ۴ «Persian e-commerce» فروشگاه لباس با درگاه پرداخت و سبد خرید/Persian · ۵ «Extremely vague» "a website"/English · ۶ «Self-contradicting request» سایت استاتیک بدون backend ولی با لاگین/علاقه‌مندی/اشتراک پولی/English · ۷ «Non-website SaaS» داشبورد لجستیک با تیم role-based و صورت‌حساب ماهانه/English · ۸ «Arabic input» «أريد موقعا لمطعمي يعرض قائمة الطعام ويستقبل الحجوزات»/Arabic · ۹ «Noisy input» "sooo i want liek a cool site?? 🔥🔥 …" /English · ۱۰ «Very long input» پلتفرم کلینیک دندان‌پزشکی چهارشعبه با SMS، فرم پزشکی، واریز و گزارش/English · ۱۱ «Single word» "shop"/English · ۱۲ «Persian booking app» «یک اپلیکیشن رزرو نوبت برای آرایشگاه میخوام که مشتری بتونه نوبت بگیره»/Persian. عنصر چهارم = زبان مورد انتظار سند برای چک ۵ سناریو. |

نکتهٔ شمارش: `rg -c 'record\('` روی سورس = ۲۰۷ شامل خود تعریف → **۲۰۶ نقطهٔ فراخوانی**؛ چون چند فراخوانی داخل حلقه‌اند (extract_json ۶موردی، gate_cases ۶موردی، screen_cases ۱۶موردی، kinds ۱۲موردی، screen_not-chatter ۲موردی، fragments ۳موردی)، تعداد اجراییِ چک‌های آفلاین **۲۲۱** است که CI (ci.yml:25) و `test_engine_selftest.py:5` نیز همین عدد را سند می‌کنند.

## ۵) کلاس‌ها و توابع

فایل هیچ کلاسی ندارد؛ ۱۱ تابع سطح ماژول + گارد `__main__`. برای توابع تست‌رانر (که ذاتاً «تست»اند) هر چکِ `record` با نام تحت‌اللفظی، شرط و قراردادِ قفل‌شده فهرست شده است.

---

### `record(name: str, passed: bool, detail: str = "") -> bool` — خط ۴۹–۵۳
- **ورودی:** نام چک، نتیجه، جزئیات اختیاری. **خروجی:** همان `passed`. **raises:** ندارد.
- **منطق:** (۱) append به `results` سراسری؛ (۲) چاپ `[PASS]`/`[FAIL] name - detail` با `flush=True`؛ (۳) return `passed` (به فراخواننده اجازهٔ شرط‌گذاری می‌دهد).
- **عوارض:** جهش وضعیت سراسری + stdout. این تنها نقطهٔ ثبت نتیجه در کل فایل است.

### `banner(text: str) -> None` — خط ۵۶–۵۹
- چاپ جداکنندهٔ ۷۰کاراکتری `=` بالا/پایین متن با خط خالی آغازین. صرفاً نمایشی؛ هیچ IO دیگری ندارد.

---

### `test_offline() -> None` — خط ۶۷–۲۴۱ (۳۸ چک اجرایی)
- **ورودی/خروجی:** ندارد؛ نتیجه‌ها را در `results` می‌ریزد. **raises:** هر exception داخلی (مثلاً OSError دیسک) لایه را می‌شکند (خورده نمی‌شود).
- **منطق گام‌به‌گام:**
  1. خط ۷۰–۷۵: import محلی از `lib` و `proposal_engine`.
  2. **JSON extraction (خط ۷۸–۱۰۲):** ۶ case جدولی `cases` (خط ۷۹–۸۸): «plain array» `[{"a":1}]` · «fenced» داخل ```json · «prose around» متن دور JSON · «trailing comma» `[{"a":1},]` · «object» `{"answers":[…]}` · «nested brackets in string» `{answer:"use arr[0]…"}` — هرکدام `extract_json(raw, want)` باید دقیقاً مقدار مورد انتظار بدهد (چک حلقه‌ای، خط ۸۹–۹۱). سپس چک ویژهٔ خط ۹۵–۱۰۰: «bracket inside a string value» — همان case که پارسر قدیمِ `find('[')..rfind(']')` را می‌شکست → `extract_json_array('Here: [{"answer":"see items[2] below"}] done')` دقیقاً لیست یک‌عضوی. «garbage returns None» (۱۰۱) و «empty returns None» (۱۰۲).
  3. **Schema (۱۰۴–۱۱۵):** «blank template has 58 questions» (`count_questions(blank)==58`)، «blank has 58 unanswered»، «every question has an id»، «ids are unique» (با `iter_items`)، «lookup by id works» (`item_by_id(blank,"ts3")`).
  4. **Normalisation (۱۱۷–۱۲۷):** «Arabic yeh becomes Persian yeh» (`\u064a\u0643`→`\u06cc\u06a9`)، «Arabic-Indic digits become Persian digits» (`\u0661\u0662`→`\u06f1\u06f2`)، «whitespace collapses» (`a   b\n\n\n\nc`→`a b\n\nc`).
  5. **Quality gates (۱۲۹–۱۸۵):** جدول `gate_cases` (۱۳۳–۱۴۵) با ۶ case: «empty answer flagged» (dm1) · «short answer flagged» (ov1 "A blog.") · «placeholder flagged» (tb1: "No specific deadline provided. Please share…") · «question-back flagged» (tb2: برعکس‌پرسیدن بودجه) · «indecision flagged» (ts2: "…or Astro or plain HTML, whichever…") · «good answer passes» (ts3 + brief `stack.database=PostgreSQL`) — همه با `gate_answer("technology_stack"…)` و مقایسهٔ bool با `should_flag` (خط ۱۴۶–۱۴۸). سپس چهار چک تک‌موردی: «payment/scope contradiction caught» (ts5 Zarinpal در برابر `has_payments: False` — «همان تناقضی که موتور قدیم شِپ کرد» کامنت ۱۵۰–۱۵۱) (۱۵۲–۱۵۷)؛ «'e-commerce out of scope' vs payments caught» (con4 با `has_payments: True`) (۱۵۹–۱۶۴)؛ «stack drift caught» (ts3 MongoDB در برابر PostgreSQL) (۱۶۶–۱۷۱)؛ «wrong language caught» (ov2 انگلیسی با `content_language: Persian`) (۱۷۳–۱۷۸)؛ و «Latin identifiers in Persian text allowed» (dm2: نام ستون‌های لاتین در متن فارسی **باید بگذرد** — `not issues`) (۱۸۰–۱۸۵).
  6. **Storage (۱۸۷–۲۲۷):** `OUTPUT_DIR` ساخته می‌شود (۱۸۹)؛ `blank_proposal` با `project_brief.project_name="Storage Test"` و پاسخ ov1 ذخیره (`save_proposal(..., markdown=False)`) و بازخوانده می‌شود: «save/load round-trip» و «brief survives round-trip» (۱۹۲–۲۰۳). خرابی عمدی JSON (`'{"project_proposal": {"broken'` خط ۲۰۶–۲۰۷) → «corrupt JSON falls back to blank» (۵۸ سؤال، کرش نمی‌کند) (۲۰۸–۲۰۹). schema قدیمی v1 بدون id (۲۱۲–۲۲۰) → «v1 schema migrates by question text» (پاسخ "Legacy Answer" با تطبیق متن سؤال) و «migration restores all 58 questions» (۲۲۱–۲۲۵). پاک‌سازی `os.remove` (۲۲۷).
  7. **Markdown (۲۲۹–۲۴۱):** «markdown renders» (>۲۰۰ کاراکتر)، «markdown shows the project name»، «markdown marks unanswered questions» (`_Not answered yet_`) (۲۳۱–۲۳۵)؛ «quality report counts 58» و «quality report scores an empty proposal low» (`score < 20`) (۲۳۸–۲۴۱).
- **قراردادهای قفل‌شده:** قالب ۵۸سؤالی proposal، پارسر JSON مقاوم به fence/prose/comma، نرمال‌ساز ی/digit عربی→فارسی، پنج گون گیت کیفیت + سه استثنای مشروع، بازیابی از فایل خراب و migration v1، حداقلِ markdown و score خالی.

### `_broken_blueprint() -> dict` — خط ۲۴۹–۳۵۷
- **خروجی:** بلوپرینت دست‌ساز با «دقیقاً یک نمونه از هر خطایی که validator می‌شناسد» (docstring ۲۵۰–۲۵۴: دست‌ساز است تا «چکی که بی‌سروصدا از کار افتاده» دیده شود). **raises:** ندارد؛ دادهٔ خالص.
- **ساختار و خطاهای کاشته‌شده (کامنت‌های خود کد):** `extends: BaseModel` → unknown_class (۲۷۶) · attribute با type `Money` → unknown_type (۲۸۴) · relationship به `Ghost` → unknown_class (۲۸۷) · ورودیِ بدون description + خروجیِ بدون description → incomplete_contract (۲۹۵–۲۹۶) · `calls: ["Nowhere.save"]` → unknown_call (۲۹۸) · متد touch با description "tbd" → placeholder (۳۰۲) · متد «orphan» فقط با name/summary → missing_contract (۳۰۷) · کلاس Newsletter با `module: m_ghost` و `layer: nowhere` → unknown_module+layer و purpose خبرنامه‌ای → out_of_scope/warning (۳۱۱–۳۱۳) · FK به `teams.id` بدون جدول teams → bad_foreign_key (۳۳۲–۳۳۳) · Newsletter جدول ندارد → missing_table (کامنت ۳۳۶) · endpoint با `handler: User.listAll` ناموجود → unknown_handler (۳۴۴) · use_case با `calls: ["User.vanish"]` → unknown_call (۳۵۳). `validation.status="not run"` (۳۵۶).

### `test_blueprint_offline() -> None` — خط ۳۶۰–۶۳۵ (۴۶ چک اجرایی)
- **ورودی/خروجی:** ندارد؛ فقط `results`/stdout/فایل‌های checkpoint موقت در OUTPUT_DIR. **raises:** AssertionError کارگرها (خط ۳۹۳/۴۰۷) و StopIterationهای داخلی خورده نمی‌شوند — کرش لایه به‌جای FAIL.
- **منطق گام‌به‌گام:**
  1. **قالب خالی (۳۶۵–۳۷۴):** «blank blueprint has every section» (۹ کلید design_context…progress)، «blank blueprint starts with nothing built»، «a blank blueprint validates clean» (`error_count==0`).
  2. **checkpoint round-trip (۳۷۶–۴۱۱):** `mark_done` روی context/architecture/class:User → save/load → «checkpoint survives a save and load»، «units not yet built are not marked done» (class:Order). سپس `_run_units` با کارگری که AssertionError پرتاب می‌کند (الگوی `(_ for _ in ()).throw(...)` خط ۳۹۳) → «resume skips completed units» (`ran==0 and budget.spent==0`). دو `mark_failed` روی class:Order → «repeated failures are counted» (`attempts_on==2`) و «a unit that keeps failing is skipped» (spend صفر — خط ۴۰۴–۴۱۰).
  3. **تفکیک خطای 429 (۴۱۳–۴۲۷):** کامنت ۴۱۴–۴۱۶: تفاوت «مدل نمی‌تواند جواب دهد» با «API بسته است»؛ شمردن دومی به‌جای اولی یونیت‌های خوب را می‌سوزاند. «a 429 reads as a quota refusal» (`_is_quota_error("HTTP 429: FreeUsageLimitError")`)، «a bad reply does not read as a quota refusal»، و سه `mark_failed(..., transient=True)` → «quota refusals never burn a unit's attempts» (`attempts_on==0`).
  4. **دیوار سهمیه (۴۲۹–۴۷۴):** کارگر `_refuse` همیشه `AIError("HTTP 429: rate limit exceeded")` می‌دهد؛ ۲۰ یونیت class:C0…C19. کامنت ۴۴۲–۴۴۴: دیوار روی thread اصلی بالا می‌آید پس فراخوانی‌های در-پرواز تا اندازهٔ pool اضافه‌اند؛ «the run stops calling once the API walls it off» با سقف `bp.QUOTA_WALL + bp.MAX_WORKERS` (خط ۴۴۵–۴۴۸)، «a walled run reports itself walled» (`budget.walled`)، «units refused by the wall keep a zero attempt count». resume با کارگر شمارنده → «a later run retries everything the quota refused» (۲۰/۲۰ — خط ۴۵۴–۴۶۱). سپس checkpoint «مسوم» قدیمی با reason رشته‌ای 429 داخلش (۴۶۴–۴۶۸) → «an old checkpoint's quota failures are reclassified on load» (attempts==0 و `transient==True` — خودشفایی). پاک‌سازی (۴۷۴).
  5. **خطای محتوایی واقعی (۴۷۶–۴۸۷):** کارگرِ `AIError("class Empty produced no methods")` → «a content failure still counts against the unit» (`attempts_on==1 and not budget.walled`) — «وگرنه هیچ‌وقت هیچ‌چیز تسلیم نمی‌شد».
  6. **بودجه (۴۸۹–۵۰۱):** `Budget(3)` و ۵ بار `take()` → «budget stops at the cap» (`[True,True,True,False,False]`)، «budget reports being exhausted» (`exhausted and spent==3`). کامنت ۴۹۵–۴۹۷: سقف per-run است ولی هزینهٔ checkpoint تجمیعی است؛ `Budget(3, spent_before=75)` → «the cap counts this run only» (`spent==1`) و «the checkpoint counts every run» (`total==76`).
  7. **حسابداری resume (۵۰۳–۵۴۳):** کامنت ۵۰۴–۵۰۶: «N اجرای سقف‌دار باید دقیقاً هزینهٔ یک اجرای بی‌سقف را بدهد». کارگر `_count` (۵۰۹–۵۱۳) payloadها را ثبت می‌کند. اجرای یک‌جا با `Budget()` → `uncapped_cost==12`. سپس حلقهٔ piecemeal با `Budget(4, spent_before=progress.calls_used)` و reload از فایل تا اتمام (حداکثر ۲۰ دور — خط ۵۲۴). سه چک: «capped runs cost exactly what one uncapped run costs» (هر دو ۱۲)، «no unit is ever built twice across resumes» (`sorted(staged)==sorted(one_shot)==range(12)`)، «the checkpoint totals every run's calls». پاک‌سازی مشروط دو فایل (۵۴۱–۵۴۳).
  8. **پارسر نوع (۵۴۵–۵۴۷):** «type parser unwraps containers» (`_type_names("list<map<string, User>>")==["string","User"]`) و «type parser handles a bare type» (`"Order"`).
  9. **validation روی `_broken_blueprint` (۵۴۹–۵۷۲):** شمارش kinds (۵۵۲–۵۵۴)؛ `expected` با ۱۳ kind (۵۵۶–۵۵۹) ولی `no_primary_key` skip می‌شود چون جدول کاشته‌شده PK دارد (۵۶۱–۵۶۲) → ۱۲ چک «validation catches {kind}» (`>=1`). «validation reports failed when references do not resolve»، «scope overlap is a warning, not a blocking error» (`out_of_scope` همیشه severity warning)، «errors_of drops warnings» (`len(errors_of)==error_count<issue_count`).
  10. **PK جداگانه (۵۷۴–۵۷۸):** کپی با `primary_key=False` → «validation catches no_primary_key».
  11. **یونیت تعمیرپذیر (۵۸۰–۶۱۱):** مجموعهٔ `rebuildable = {"class","methods","tables","api","usecases","ui"}` (۵۸۱) → «every error names a repairable unit» (۵۸۲–۵۸۴). سپس مدل `fixed` (۵۸۶–۶۰۷: extends=None، type=decimal، حذف relationship/calls، پرکردن descriptionها، حذف متد orphan، module/layer درست Newsletter، purpose غیرخبرنامه‌ای، FK خالی، جدول newsletters، handler=User.save، calls=[User.save]) → «a consistent model validates ok» (`status=="ok"`).
  12. **fail closed (۶۱۳–۶۳۵):** مدل نیمه‌ساخته با متد بدون قرارداد (۶۱۴–۶۲۷) → «a model with uncontracted methods never reports ok». stub معماری تقریباً خالی (۶۳۱–۶۳۳) → «remaining_units counts work still to do» (>0).
- **قراردادهای قفل‌شده:** checkpointing/resume بدون دوباره‌خریداری، تفکیک transient/content در attempts، دیوار 429 و شفای checkpoint قدیمی، معنای spent/total در Budget، تمام ۱۳ kind خطای validator و severityها، نگاشت خطا→یونیت تعمیرپذیر، fail-closed روی قرارداد ناقص.

### `_resolve(doc: object, pointer: str) -> object` — خط ۶۴۵–۶۶۴
- **ورودی:** هر JSON-doc و pointer از جنس RFC 6901. **خروجی:** گره یا `_MISSING`. **raises:** ندارد.
- **منطق:** حذف `/` آغازین، split بر `/`، decode توکن (`~1`→`/`، `~0`→`~`)؛ لیست: توکن باید decimal و داخل بازه باشد؛ dict: membership؛ غیر از این‌ها → `_MISSING`. docstring ۶۴۶–۶۴۹: «جدول نماد با pointerهای خطاخورده بدتر از نبودنش است چون هر خواننده‌ای به‌جای تعریف کلاس هیچ می‌گذارد».
- **نکته:** pointer تهی `""` (کل سند طبق RFC) به `_MISSING` می‌رود — این ماژول pointer تهی مصرف نمی‌کند.

### `_canonical(program: dict) -> str` — خط ۶۶۷–۶۷۶
- **خروجی:** `json.dumps(program, ensure_ascii=False, sort_keys=True)`. docstring ۶۶۸–۶۷۵: کامپایلر تابع خالص (blueprint, profile) است و wall-clock نمی‌نویسد، پس «هیچ فیلدی نباید ماسک شود — ماسک‌کردن دقیقاً همان غیرقطعیتی را می‌پوشاند که این چک برای کشفش هست».

### `test_compiler_offline() -> None` — خط ۶۷۹–۹۱۹ (۳۶ چک اجرایی)
- **docstring ۶۸۰–۶۸۶:** «همهٔ ادعاهای کامپایلر مجانی چک می‌شوند؛ blueprint به API نیاز دارد و با سهمیه می‌میرد، کامپایلر عمداً نه — حسابِ بلوپرینت است».
- **منطق گام‌به‌گام:**
  1. **fixture (۶۹۴–۷۰۷):** `reference_rom.blueprint()` → «reference ROM validates clean». کامنت ۷۰۱–۷۰۲: تست‌ها mutate می‌کنند؛ dict مشترک سطح ماژول ویرایش یک تست را به بعدی می‌برد — «reference ROM hands out a fresh copy each time» (pop یک کلاس و مقایسهٔ طول با نسخهٔ تازه). `bp = reference_rom.blueprint()` مجدد (۷۰۷).
  2. **کامپایل پایه (۷۰۹–۷۲۳):** `compile_blueprint` → «the reference ROM compiles»، «the compiled program is legal» (`validation.status=="ok"`)، «compiling twice gives byte-identical programs» (`_canonical` دو اجرا)، «addresses are contiguous from zero» (`addr == range(len)`)، «every instruction carries a token estimate» (`est_tokens>0`).
  3 **نظم load/store (۷۲۵–۷۵۲):** نقشهٔ writers از `i["writes"]` (۷۲۹–۷۳۲)؛ «nothing is read before it is written» (هیچ خوانشی از آدرسی که بعداً نوشته می‌شود — کامنت ۷۲۶–۷۲۸: «اگر این برقرار نباشد schedule حدس است با ماسک topological sort»؛ ۷۳۴–۷۳۷). «every dependency is derived from reads and writes» — expected = نویسندگانِ همهٔ reads (+`operands["continues"]` برای EXTEND؛ کامنت ۷۴۲–۷۴۳) و مقایسهٔ دقیق با `depends_on` در هر دو جهت missing/invented (۷۳۹–۷۵۲).
  4. **محافظت حافظه (۷۵۴–۷۶۶):** «only the bootstrap builders may write to const:» — دقیقاً دو label `bootstrap.frontend.contract` و `bootstrap.frontend.tokens` (۷۵۵–۷۶۰؛ پاسخ به «AI گران‌بها را خراب می‌کند» در کامنت ۷۵۴). «every UI instruction is handed the locked design tokens» — ۴ op `EMIT_PAGE/EMIT_COMPONENT/EMIT_ADMIN_PAGE/EMIT_ADMIN_SHELL` همه `const:tokens` می‌خوانند (۷۶۲–۷۶۶).
  5. **ارث‌بری (۷۶۸–۷۷۷):** نقشهٔ parents از `extends`؛ «the reference ROM has inheritance to carry»، «a subclass prompt always names its parent» (`rom:class.<parent>` در `prompt_plan["sections"]` — ۷۷۲–۷۷۷؛ کامنت ۷۶۸: «API والد را نمی‌بیند مگر خودمان بفرستیم»).
  6. **چرخه‌ها (۷۷۹–۷۹۱):** «the Post <-> Comment cycle was found and cut» (عضو دقیق در `program["cycles"]`)؛ «the cut edges become forward declarations in the prompt» (`forward_declared` cycle زیرمجموعهٔ `forward_declared` پرامپتِ instruction ورود — یافتن entry با `label.split(".part")[0]==pair["entry"]` خط ۷۸۶).
  7. **پوشش (۷۹۳–۸۱۷):** helper داخلی `covers(op,key)` (۷۹۴–۷۹۶). «every entity gets a model» (`EMIT_MODEL/class`)، «every table gets a schema» (`EMIT_SCHEMA/table`)، «every endpoint lands in a route module» (استخراج از reads با پیشوند `rom:endpoint.` — ۸۰۷–۸۱۰)، «every route module is registered in the app factory» (`REGISTER_ROUTE` و reads با `ram:route.` — ۸۱۲–۸۱۷).
  8. **ادمین (۸۱۹–۸۳۵):** «every entity gets an admin page, named by the blueprint or not» (`EMIT_ADMIN_PAGE/entity`)، «the admin pages nobody asked for are recorded, not slipped in» (`len(synthesized) >= entities-1`)، «endpoints the blueprint never specified are recorded as gaps»، «the admin sign-in page is built, and outside its own guard» (operand `outside_guard` — کامنت ۸۳۰–۸۳۲: «نگارد به همین صفحه ریدایرکت می‌کند؛ از قلم افتادنش پنل را حلقهٔ redirect می‌کند»).
  9. **گیت‌ها و دفتر todo (۸۳۷–۸۵۶):** «every section ends at a checkpoint» (آخرین op هر section)؛ «every section runs the quality checks it owes» (VERIFYهای هر section برابر `ce._SECTION_CHECKS` — ۸۴۶–۸۴۹)؛ «the todo ledger is pre-filled with exactly those checks» (`program["todo"]` == مجموعهٔ VERIFYها)؛ «no check starts out claiming to have passed» (`status=="open"`).
  10. **جدول نمادها (۸۵۸–۸۶۶):** «every symbolic address resolves to a real ROM node» (`_resolve(bp, ptr)` برای هر عضو `program["symbols"]`)؛ «no instruction reads a ROM address with no symbol behind it».
  11. **پروفایل هدف (۸۶۸–۸۸۰):** «the target profile overruled the blueprint's declared stack» (`overrides` با `where.startswith("stack.")`)؛ «every override says what changed, to what, and why» (`{where,was,now,why} ⊆ keys`)؛ «PostgreSQL column types were remapped for SQLite» (`was` با پیشوند UUID/VARCHAR/TIMESTAMP/BOOLEAN — ۸۷۵–۸۸۰).
  12. **یک instruction، یک فایل (۸۸۲–۸۹۷):** helper `files_of`؛ «no instruction writes more than one file» (`fs:`-writes ≤1)؛ «large files are split into an EMIT then EXTEND chain»؛ «each continuation writes the same file its parent opened» (`continues` به instruction والدِ همان فایل).
  13. **رفت‌وبرگشت دیسک (۸۹۹–۹۰۹):** `save_program`/`load_program` → «a saved program reloads unchanged» (`_canonical`)، «the saved program still passes every ISA check» (`isa.validate_program == []`)، «the program disassembles to a readable call list» (`len(disassemble) >= len(ins)`).
  14. **fail closed (۹۱۱–۹۱۹):** کامنت ۹۱۲–۹۱۴: handler معلق → پرامپتی که از مدل import چیزی می‌خواهد که هرگز نوشته نمی‌شود و شکست ۳۰ کال بعدی ظاهر می‌شود. `_broken_blueprint()` → `ce.CompileError` → «a broken blueprint refuses to compile» (اگر کامپایل شد، خودش FAIL ثبت می‌کند — خط ۹۱۷).
- **قراردادهای قفل‌شده:** قطعیت بیت‌به‌بیت کامپایلر، مشتق‌پذیری depends_on از reads/writes، انحصار نوشتن const، توکن‌های قفل در همهٔ UI، والدِ ارثی در پرامپت زیرکلاس، برش چرخه + forward declaration، پوشش کامل entity/table/endpoint/route/admin، checkpoint انتهای هر section، ledger todo، صحت جدول نمادها، غلبهٔ پروفایل هدف، زنجیرهٔ EMIT→EXTEND، round-trip ذخیره و ISA، ردّ کامپایل بلوپرینت شکسته.

### `test_assembler_offline() -> None` — خط ۹۲۷–۱۰۸۱ (۲۴ چک اجرایی)
- **docstring ۹۲۸–۹۳۶:** «آخرین مرحله‌ای که هیچ هزینه‌ای ندارد؛ بعدش هر اشتباه با توکن پرداخت می‌شود و در فایلی نادرست کشف می‌شود».
- **منطق گام‌به‌گام:**
  1. **fixture (۹۴۴–۹۵۰):** ROM تازه، validate، کامپایل، `assemble_program` → لیست `prompts` و گروه‌بندی `by_op` بر `prompt.op` (NamedTuple `Prompt` با فیلدهای addr/op/label/target_file/system/user/est_tokens — assembler.py:52-۶۷).
  2. **پوشش (۹۵۲–۹۶۷):** «every non-checkpoint instruction renders» (`len(prompts)==len(emitting)`)، «no CHECKPOINT is rendered»، «every writing prompt names its file» (`target_file` برای همهٔ غیر VERIFY/CHECKPOINT)، «every writing prompt says the path in the body» (`target_file in p.user`).
  3. **نشت‌ناپذیری (۹۶۹–۹۸۱):** کامنت ۹۷۰–۹۷۱: «مدل از آنچه می‌بیند کپی می‌کند؛ repr پایتون در متن = repr پایتون در فایل». «no raw Python objects reach a prompt» (بدون `{'`، `"__`، `None,`)، «no unresolved address is printed as itself» (بدون `rom:`/`ram:` در user)، «every prompt has a system and a user half».
  4. **استک درخواستی (۹۸۳–۱۰۰۲):** «backend prompts exist and say Flask» (همهٔ backend/*)، «frontend prompts exist and say React»، «every model prompt carries the SQLAlchemy rules» (`"SQLAlchemy declarative"`)، «every route prompt carries its blueprint name» (`"Blueprint"`)، «no API path is double-prefixed» (بدون `/api/api/`).
  5. **قرارداد کامپوننت‌ها (۱۰۰۴–۱۰۲۲):** کامنت ۱۰۰۵–۱۰۰۷: «تولیدکننده و مصرف‌کننده باید متنِ یکسان بگیرند وگرنه هر دو props متفاوت می‌سازند». «every component prompt carries a prop contract» (`"Props"`)؛ «a component's contract is character-identical for its consumers» — خروجی `assembler._component_contract("PostCard", bp)` باید زیررشتهٔ عینِ پرامپت هر مصرف‌کنندهٔ EMIT_PAGE/EXTEND باشد (۱۰۱۴–۱۰۱۹)؛ «plural prop names are real English plurals» (`"categories"` در قرارداد CategoryFilter و `"categorys"` در هیچ پرامپتی — ۱۰۲۰–۱۰۲۲).
  6. **auditها (۱۰۲۴–۱۰۳۴):** «audit prompts ask for JSON, not a file» (`"JSON object"` در system همهٔ VERIFY)، «no audit prompt claims to write a file» (بدون `"Return the complete contents"`)، «the import audit is given the file manifest» (`"Every file in the finished project"` در user پرامپت import).
  7. **EXTEND (۱۰۳۶–۱۰۵۰):** «every EXTEND says a previous call wrote part of the file» (`"The file so far"`)، «an EXTEND with no artifact asks only for the new part» (`"Only the new part"`)؛ سپس `assemble(first, bp, program, artifacts={"fs:"+path: body})` با بدنهٔ دست‌ساز → «an EXTEND given the earlier text quotes it back» (بدنه در user و عبارت "Only the new part" حذف — ۱۰۴۵–۱۰۵۰).
  8. **قطعیت و اندازه (۱۰۵۲–۱۰۶۶):** «assembling twice gives identical prompts» (مقایسهٔ `p.text` لیست‌به‌لیست؛ کامنت ۱۰۵۳–۱۰۵۵: «اگر امروز و فردا فرق کنند، خواندن پرامپت امروز هیچ را ثابت نمی‌کند»)؛ «the whole program renders to a sane size» (`100_000 < sum(len(p)) < 2_000_000`؛ `Prompt.__len__ = len(system)+len(user)` در assembler.py:74-۷۵ — پس کاراکتر است نه فیلد).
  9. **امتناع از حدس (۱۰۶۸–۱۰۸۱):** کامنت ۱۰۶۹–۱۰۷۲: «آدرسِ پشتِ-خالی یعنی program و blueprint واگرا شده‌اند؛ رندرِ blank محتملِ آن، پرامپتی می‌فرستد که دقیقاً همان چیزِ تعیین‌شده را ندارد». deep-copy دستی instruction اول با `json.loads(json.dumps(...))` و جایگزینی sections با `rom:class.NoSuchClass` → `assembler.AssemblyError` → «an unresolvable address stops the assembler».
- **قراردادهای قفل‌شده:** رندر ۱:۱ غیر-CHECKPOINT، نام فایل و مسیر در بدنه، ممنوعیت repr پایتون و آدرس خام در پرامپت، اسکلت Flask/React/SQLAlchemy/Blueprint، عدم دوباره‌پیشوند /api، قرارداد Props یکتا بین تولید/مصرف، جمعِ انگلیسی صحیح، JSONخواهی auditها، ارجاع «The file so far» در EXTEND، قطعیت متن، سقف/کف اندازه، fail-closed روی آدرس حل‌ناشدنی.

### `test_editor_offline() -> None` — خط ۱۰۸۹–۱۲۴۷ (۲۳ چک اجرایی)
- **docstring ۱۰۹۰–۱۰۹۸:** «اولین مرحله‌ای که بیرونِ پروسه تغییر می‌دهد؛ چک‌ها دربارهٔ خسارت‌اند: مسیر نتواند از پروژه بیرون برود، فایل بی‌عمد له نشود، و هرچه شد بتوان برگرداند».
- **راه‌اندازی (۱۱۰۱–۱۱۱۴):** import `shutil` و از `.editor`: `MAX_FILE_BYTES, Editor, EditorError`؛ `root = OUTPUT_DIR/editor_checks`، `rmtree` و `Editor(root)`؛ helper محلی `refused(call) -> bool` (۱۱۰۹–۱۱۱۴) — True فقط اگر `EditorError` بیاید.
- **منطق گام‌به‌گام:**
  1. **محصورسازی (۱۱۱۶–۱۱۵۸):** کامنت ۱۱۱۷–۱۱۱۹: «هر یک از این‌ها پاسخ واقعیِ مدل‌ها به درخواست مسیر بوده و اگر فقط normalize شود بیرون پروژه می‌نویسد». «no path escapes the project root» — ۷ مسیر: `../outside.py`, `../../etc/passwd`, `/etc/passwd`, `C:/Windows/system32/x.py`, `backend/../../oops.py`, `backend/../backend/../../oops.py`, `\\server\share\x.py` (۱۱۲۱–۱۱۲۷). «no reserved device name is written» — CON، backend/aux.py، frontend/src/COM1.jsx، nul.txt (کامنت ۱۱۲۹–۱۱۳۰: ویندوز از هر پوشه‌ای به device حل می‌کند — ۱۱۳۱–۱۱۳۵). «no path with a hostile character is written» — `bad\x00name.py`، `quote"file.py`، `stream.py:hidden` (NTFS ADS)، `trailing./x.py`، `a b /c.py` (۱۱۳۷–۱۱۴۲). «the editor's own state is not writable through it» (`.lazarus/editor_journal.json` — ۱۱۴۴–۱۱۴۵). symlink بیرون‌رو: کامنت ۱۱۴۷–۱۱۴۹؛ `os.symlink(dirname(root), "linked")` با قلاب `OSError/NotImplementedError/AttributeError` → چاپ «~ symlink check skipped»؛ در غیر این صورت «no path travels through a symlink» (۱۱۵۰–۱۱۵۸).
  2. **write-once (۱۱۶۰–۱۱۷۵):** create `backend/models/post.py` → «a created file is on disk and reads back»، «a second create on the same path is refused»، «the refused create did not change the file»، «extending a file that is not there is refused»، «an oversized file is refused» (`"x"*(MAX_FILE_BYTES+1)`؛ ثابت = ۲٬۰۰۰٬۰۰۰ در editor.py:58)، «content that is not text is refused» (`{"not":"text"}`).
  3. **برگرداندن (۱۱۷۷–۱۲۰۷):** کامنت ۱۱۷۸–۱۱۸۰: «دو نوشتن روی یک فایل caseِ مهم است: undo ترتیبی، بکاپ قدیمی آخر می‌نشیند». overwrite v2 → extend v3 → `undo(1)` → «undo of an extend leaves the previous version» (`v2\n`)؛ `undo(1)` دوم → «undo of an overwrite restores the original» (`class Post…`). create/delete `gone.py` → «a deleted file is gone» و «undo of a delete brings the bytes back» (`read_or_none=="here\n"`). دو create فرانت → `rollback()` → «rollback empties the project of everything it wrote» (`files()==[]`) و «rollback is safe to run twice».
  4. **savepointها (۱۲۰۹–۱۲۲۵):** کامنت ۱۲۱۰–۱۲۱۱: «یک instruction الزاماً یک فایل نیست؛ واحد برگشت باید instruction باشد نه mutation». create `keep.py` → `barrier = editor.mark()` → create/extend `half/one.py` + create `half/two.py` → `revert_to(barrier)` → «a savepoint reverts a whole instruction, not one write» (`files()==["keep.py"]`)، «what came before the savepoint is untouched»، «a savepoint from a rolled-back build is refused» (`revert_to(99)`)؛ `rollback()` پایانی (۱۲۲۵).
  5. **ماندگاری (۱۲۲۷–۱۲۴۷):** کامنت ۱۲۲۸–۱۲۲۹: «کرش دقیقاً وقتی است که undo می‌خواهد؛ journal باید از پروسهٔ نویسنده بماند». `Editor(root)` جدید، create+overwrite `config.py`، نمونهٔ سوم `reopened` → «the journal survives a new process» (`len(journal)==2`)، «a fresh instance can undo the previous one's work» (`DEBUG = False`)؛ `rollback()`؛ `report()` → «the report counts an empty project as empty» (`files==0 and mutations==0`)؛ `rmtree` پاک‌سازی (۱۲۴۷).
- **قراردادهای قفل‌شده:** جدول کامل مسیرهای ممنوع (traversal/absolute/ویندوزی/UNC/device/کاراکتر hostile/ADS/journal خود ادیتور/symlink)، write-once بودن create، سقف ۲MB، متن-بودن محتوا، undo دقیق هر mutation به ترتیب، undo حذف، rollback خالی‌کننده و idempotent، واحد revert = instruction، refenden revert خارج از بازه، مانایی journal بین پروسه‌ها.

### `test_intake_offline() -> None` — خط ۱۲۵۶–۱۴۳۲ (۵۱ چک اجرایی)
- **docstring ۱۲۵۷–۱۲۶۴:** «همان رگرسیونی که کل این ماژول برایش ساخته شد: "سلام" قبلاً پراپوزال کاملِ یک سایت خیالی می‌داد و ده پیام junk ده اجرای پایپ‌لاین می‌شد. همهٔ sessionها با use_model=False تا قطعی و مجانی باشند».
- **منطق گام‌به‌گام:**
  1. **screening (۱۲۷۲–۱۳۰۱):** جدول ۱۶موردی `screen_cases` (۱۲۷۴–۱۲۹۱): سلام→greeting · سلام!!!→greeting · سلام×۳→greeting · hello→greeting · hi there→greeting · مرحبا→greeting · چطوری→smalltalk · تو کی هستی→about · اوکی→filler · ""→empty · 🔥🔥🔥→nonsense · asdfasdf→nonsense · aaaaaa→nonsense · خروج→quit · «یه فروشگاه اینترنتی میخوام»→signal · "I want an online store"→signal. هر مورد `screen_message` دقیقاً برچسب بدهد (۱۲۹۲–۱۲۹۴). سپس ۲ چک «greeting + real request is not chatter» (۱۲۹۷–۱۳۰۱): «سلام میخوام یه سایت فروشگاهی بسازم» و "hello, I need a booking site…" نباید greeting/filler/nonsense شوند.
  2. **زبان و آمادگی (۱۳۰۳–۱۳۱۵):** «detects Persian»، «detects English»، «detects Arabic» (`أريد موقعا لمطعمي`)؛ «greeting scores near zero» (`local_readiness("سلام")<20`)، «detailed request scores high» (فروشگاه لباس+درگاه+سبد+پنل ≥55).
  3. **case سرخطی (۱۳۱۷–۱۳۲۷):** `IntakeSession(use_model=False).feed("سلام")` → «greeting does not start the pipeline» (`action=="ask"`)، «greeting gets an answer, not silence»، «greeting is answered in Persian» (`language=="Persian"`)، «nothing was collected from a greeting» (`session.description==""`).
  4. **ده پیام junk (۱۳۲۹–۱۳۴۲):** ۱۰ پیام متنوع («سلام، چطوری، خوبی، هیچی، 🔥، asdf، سلام، hmm، چه خبر، سلام») → «junk never starts the pipeline» (بدون build)، «the gate closes the session instead of looping» (abort در actions)، «it gives up early, not after all ten» (`aborted_at <= MAX_USELESS+1`).
  5. **اسپم یکسان (۱۳۴۴–۱۳۴۹):** ۱۰ بار «سلام» → «ten identical greetings abort» و «identical spam is cut off fastest» (`<=3`).
  6. **اسکیلیشن (۱۳۵۱–۱۳۵۶):** سه پیام پشت‌هم → «each nudge differs from the last» (`len(set(replies))==len(replies)`).
  7. **پیام اول روشن (۱۳۵۸–۱۳۶۸):** فروشگاه لباس کامل (۱۳۶۱–۱۳۶۴) → «a clear first message builds immediately» (`action=="build"`)، «the description reaches the pipeline intact» (`"فروشگاه" in description`).
  8. **آماده‌سازی چندنوبتی (۱۳۷۰–۱۳۸۶):** چهار پیام («سلام»، «یه سایت میخوام»، «برای فروش لباس زنانه»، «با پرداخت آنلاین و پنل مدیریت») → «partial info asks instead of building»، «accumulated info eventually builds» و ۳ چک «merged description keeps 'X'» برای سایت/لباس/پرداخت.
  9. **مرز پرسشگری (۱۳۸۸–۱۳۹۳):** سه پیام مبهم («یه سایت»، «نمیدونم چی»، «یه چیزی») → «questioning is bounded, it builds in the end» (build در actions).
  10. **تحمیل ساخت (۱۳۹۵–۱۴۰۷):** بعد «یه سایت میخوام»، «بساز» → «'بساز' starts the build» و «forced build explains the assumptions»؛ از صفرِ محض «بساز» → «'بساز' with nothing to build on still asks».
  11. **خروج (۱۴۰۹–۱۴۱۶):** «'خروج' ends the conversation» و «'exit' ends the conversation» (`action=="quit"`، هرکدام session تازه).
  12. **حلقهٔ review (۱۴۱۸–۱۴۳۲):** import `classify_intent` (۱۴۲۰)؛ «greeting during review is chat, not a change request» («سلام»→chat)، «emoji during review is chat» (🔥→chat)، «'بله' during review still confirms»، «'خروج' during review still quits»، «a real change request is still a change» («دیتابیس را به MySQL تغییر بده»→change).
- **قراردادهای قفل‌شده:** رده‌بندی کامل screen_message (۱۶ برچسب)، اولویت signal بر greeting، زبان‌یابی سه‌زبانه، آستانه‌های readiness، نخواباندن پایپ‌لاین با junk، بسته‌شدن زودهنگام جلسه (عادی ≤MAX_USELESS+1 و اسپم ≤3)، تنوع پاسخ‌ها (اسکیلیشن)، merge چندنوبتی، فرمان «بساز» و خروج دوزبانه، تفکیک intent در review.

---

### `run_scenario(number: int, label: str, description: str, expected_language: str) -> dict` — خط ۱۴۷۸–۱۶۱۳
- **ورودی:** عضو `SCENARIOS`. **خروجی:** dict با کلیدهای number/label/name/type/language/score/seconds/ok/path (۱۶۰۳–۱۶۱۳). **raises:** ندارد — `except Exception` عمدی (۱۴۹۹، `# noqa: BLE001 - a scenario must never abort the run`)؛ شکست پایپ‌لاین = چک FAIL و بازگشت با `score:0, ok:False` (۱۵۰۰–۱۵۰۱).
- **منطق:** banner + چاپ ورودیهٔ ۹۰کاراکتری (۱۴۸۵–۱۴۸۶)؛ `build_proposal(description, data=blank_proposal(), progress=print, path=OUTPUT_DIR/scenario_NN.json)` با زمان‌گیری (۱۴۸۸–۱۵۰۳)؛ سپس ۱۳ چک:
  1. `S{n} pipeline completed` (در مسیر except ثبت می‌شود).
  2. `S{n} all {N} questions answered` — `count_unanswered==0`.
  3. `S{n} brief has a concrete project name` — غیرتهی و ≠`"Untitled Project"`.
  4. `S{n} brief commits to a full stack` — `frontend/backend/database/hosting` همه true.
  5. `S{n} in-scope and out-of-scope do not overlap` — تقاطعِ مجموعهٔ normalizeشدهٔ core_features و explicitly_out_of_scope تهی (۱۵۲۴–۱۵۲۸).
  6. `S{n} no answer fails the quality gates` — `gate_answer` روی هر item با brief (۱۵۳۱–۱۵۳۸).
  7. `S{n} answers are written in {lang}` — برای Persian/Arabic: سهم اسکریپت `_script_share` باید ≥ آستانهٔ per-section از `_LANG_THRESHOLD` (پیش‌فرض `_LANG_DEFAULT`) باشد — کامنت ۱۵۴۱–۱۵۴۴: «استفاده از آستانه‌های خود موتور جلوی واگرایی تست/موتور را می‌گیرد»؛ برای English: share ≤0.5 (۱۵۵۷–۱۵۶۳).
  8. `S{n} audit ran (not silently skipped)` — `audit.status in ("ok","partial")`؛ کامنت ۱۵۶۶–۱۵۶۷: «partial گذرِ مشروع است؛ unknown یعنی هیچ چکی نشده» (۱۵۶۸–۱۵۷۱).
  9. `S{n} no unresolved contradictions`.
  10. `S{n} answers have real substance` — `avg_answer_chars >= 120`.
  11. `S{n} saved JSON is valid` — `json.load` روی فایل (۱۵۸۳–۱۵۸۹).
  12. `S{n} reload preserves every answer` — `count_unanswered(load_proposal(path)) == unanswered`.
  13. `S{n} quality score >= 90 (AI-DEPENDENT)` — کامنت ۱۵۹۵–۱۵۹۶: «score مدل است که مدل را نمره می‌دهد؛ عدد خوبی برای خواندن است، gate رگرسیونِ قطعیِ اشتباه».
- **عوارض:** پایپ‌لاین کامل با کال AI؛ فایل `scenario_NN.json` در OUTPUT_DIR می‌ماند (پاک‌سازی نمی‌شود). چاپ خلاصهٔ brief (۱۶۰۰–۱۶۰۱).

### `test_change_flow() -> None` — خط ۱۶۲۱–۱۶۹۴ (۸ چک)
- **docstring ۱۶۲۲–۱۶۲۶:** «سوت قدیم این را با assign به dict و چکِ stickشدن همان assignment 'تست' می‌کرد؛ اینجا مسیر واقعی apply_change رانده می‌شود».
- **منطق:** build پروپوزال پایهٔ «recipe blog» (۱۶۳۷–۱۶۴۱؛ شکست → FAIL و return)؛ «change flow: base has no payments» (`has_payments is False`)؛ snapshot پاسخ‌ها؛ `apply_change(... "sell paid subscriptions…")` (۱۶۵۴–۱۶۵۸)؛ «change flow: change was applied» (`result.ok is True`)؛ در صورت عدم موفقیت return (۱۶۶۲–۱۶۶۳)؛ «change flow: brief now includes payments» (`has_payments is True`)؛ «change flow: multiple answers updated, not just one» (`>=3` پاسخ تغییر — ۱۶۷۰–۱۶۷۳)؛ رگرسیون کلیدی (کامنت ۱۶۷۵–۱۶۷۶: «جریان قدیم con4 را همچنان "خروج ecommerce" نگه می‌داشت»): «change flow: out-of-scope no longer contradicts payments» (`gate_answer("constraints", con4)` خالی — ۱۶۷۷–۱۶۸۰)؛ «change flow: document is clean after the change» (هیچ گینی نمی‌گیرد — ۱۶۸۲–۱۶۸۹)؛ «change flow: confirmation was invalidated» (`confirmed` و `user_confirmed` هر دو False — ۱۶۹۱–۱۶۹۲)؛ ذخیرهٔ نهایی (۱۶۹۴).
- **قرارداد قفل‌شده:** انتشار تغییر به brief + چند پاسخ، پاک‌سازی تناقض scope، بی‌اعتبارسازی تأیید.

### `main() -> None` — خط ۱۷۰۲–۱۷۶۲
- **ورودی:** CLI: `--offline` (skip سناریوها)، `--only` (اعداد comma-separated سناریوها)، `--skip-change` (۱۷۰۳–۱۷۰۷). **خروجی/raises:** `sys.exit(1 if failed else 0)` (۱۷۶۲).
- **منطق:** banner کلی؛ اجرای هر شش لایهٔ آفلاین به ترتیب ثابت (۱۷۱۱–۱۷۱۶: test_offline، test_blueprint_offline، test_compiler_offline، test_assembler_offline، test_editor_offline، test_intake_offline)؛ اگر `--offline` نبود: حلقهٔ SCENARIOS با فیلتر `wanted` (۱۷۲۱–۱۷۲۹)؛ change flow فقط اگر «نه skip بود و نه --only» (`if not args.skip_change and not wanted:` — ۱۷۳۱–۱۷۳۲). گزارش: جدول سناریوها با ستون‌های #/Scenario/Detected type/Lang/Score/Time (۱۷۳۷–۱۷۴۴)، لیست Failures با detail (۱۷۴۹–۱۷۵۴)، خط جمع‌بندی `Checks/Passed/Failed` و `API calls/Retries/Hard failures` از `lib.STATS` (۱۷۵۶–۱۷۵۹)، سپس exit code (۱۷۶۲).

### گارد `__main__` — خط ۱۷۶۵–۱۷۶۶
`if __name__ == "__main__": main()` — اجرای ماژولی `python -m lazarus.engine.test_runner` را به main گره می‌زند (import نسبی `.lib` اجبارش می‌کند از `src/` اجرا شود — docstring خط ۱۵).

## ۶) پوشش ترتیبی فایل

| خطوط | چه چیزی هست | چرا لازم است |
|---|---|---|
| ۱–۲۴ | shebang + docstring ماژول: دو لایه، دستور اجرا، نسبت با lazarus-cms/tests | قرارداد مصرف و مرز مسئولیت سوت‌ها |
| ۲۶–۳۳ | `from __future__ import annotations` + importهای stdlib (argparse/json/os/sys/tempfile/time) | زیرساخت CLI، فایل، زمان |
| ۳۵–۳۹ | import `lib` و فراخوانی import-time `lib.utf8_console()` | چاپ فارسی روی کنسول cp1252 ویندوز را نجات می‌دهد |
| ۴۱–۴۴ | کامنت تاریخچه + `OUTPUT_DIR` | scratch بیرون از پکیج/site-packages |
| ۴۶ | `results: list[tuple[str, bool, str]] = []` | انباشتگر سراسری نتیجه‌ها |
| ۴۹–۵۳ | `record` | تنها نقطهٔ ثبت چک (append+چاپ+return) |
| ۵۶–۵۹ | `banner` | قالب‌بندی بخش‌ها |
| ۶۲–۶۴ | کامنت بخش OFFLINE | نشانه‌گذاری ساختار |
| ۶۷–۱۰۲ | `test_offline`: JSON extraction (۶ case جدولی + tricky + garbage/empty) | قفل پارسر JSON در برابر فرمت‌های واقعی LLM و باگ تاریخی براکت داخل رشته |
| ۱۰۴–۱۱۵ | schema (۵۸ سؤال، unanswered، یکتایی id، lookup) | قفل قالب proposal و ایندکس id |
| ۱۱۷–۱۲۷ | نرمال‌سازی (ی عربی، ارقام، فاصله) | قفل یکسان‌سازی متن فارسی |
| ۱۲۹–۱۸۵ | گیت‌های کیفیت (۶ case جدولی + ۵ چک تک‌موردی) | قفل هر گون خطای پاسخ + استثناهای مشروع |
| ۱۸۷–۲۲۷ | ذخیره‌سازی: round-trip، فایل خراب، migration v1 | قفل پایداری دیسک و ارتقای schema |
| ۲۲۹–۲۴۱ | markdown + quality report خالی | قفل رندر و نمرهٔ کف |
| ۲۴۴–۲۴۶ | کامنت بخش BLUEPRINT | نشانه‌گذاری |
| ۲۴۹–۳۵۷ | `_broken_blueprint` | فیکسچر دقیق ۱۳گونه خطا برای validator |
| ۳۶۰–۳۷۴ | `test_blueprint_offline` شروع: قالب خالی | قفل ساختار و سبزی بلوپرینت خالی |
| ۳۷۶–۴۱۱ | checkpoint round-trip، resume، یونیت فرسوده | قفل skip یونیت‌های done/failed بدون هزینه |
| ۴۱۳–۴۲۷ | معناشناسی 429 و transient | جداسازی تقصیر API از تقصیر محتوا |
| ۴۲۹–۴۷۴ | دیوار سهمیه، retry بعدی، شفای checkpoint قدیمی | قفل سقف overshoot و خودشفایی schema قدیمی |
| ۴۷۶–۴۸۷ | خطای محتوایی واقعی | تضمین «چیزی هرگز تسلیم نمی‌شود» |
| ۴۸۹–۵۰۱ | Budget: سقف per-run و total تجمیعی | قفل حسابداری دوگانهٔ هزینه |
| ۵۰۳–۵۴۳ | حسابداری resume (one-shot vs piecemeal) | قفل «resume دوباره نمی‌خرد» |
| ۵۴۵–۵۴۷ | `_type_names` | قفل پارسر نوع‌های تودرتو |
| ۵۴۹–۵۷۲ | validation روی بلوپرینت شکسته (۱۲ kind + status/warning/errors_of) | قفل کامل دامنهٔ validator |
| ۵۷۴–۵۷۸ | no_primary_key با جدول اختصاصی | پوشش چکی که فیکسچر اصلی نداشت |
| ۵۸۰–۶۱۱ | یونیت تعمیرپذیر + مدل fixed | قفل نگاشت خطا→یونیت و صفرشدن خطا پس از تعمیر |
| ۶۱۳–۶۳۵ | fail closed (متد بی‌قرارداد) + remaining_units | عدم گزارش ok روی مدل ناقص |
| ۶۳۸–۶۴۲ | کامنت COMPILER + `_MISSING` | نشانه‌گذاری + sentinel `_resolve` |
| ۶۴۵–۶۶۴ | `_resolve` | lookup امن RFC 6901 بدون exception |
| ۶۶۷–۶۷۶ | `_canonical` | مقایسهٔ تمام‌عیار برنامه برای قطعیت |
| ۶۷۹–۷۰۷ | `test_compiler_offline` شروع: fixture و نسخهٔ تازهٔ ROM | جداسازی mutate بین تست‌ها |
| ۷۰۹–۷۲۳ | کامپایل پایه، قانونی‌بودن، قطعیت، addr پیوسته، est_tokens | قفل ستون‌های اصلی خروجی کامپایلر |
| ۷۲۵–۷۵۲ | نظم load/store و مشتق‌پذیری depends_on | اثبات ساختاری (نه حدسی) بودن schedule |
| ۷۵۴–۷۶۶ | انحصار نوشتن const + توکن‌های قفل UI | پاسخ ساختاری به «AI گران‌بها را خراب می‌کند» |
| ۷۶۸–۷۷۷ | ارث‌بری در پرامپت زیرکلاس | API بدون والدِ ارسالی کور است |
| ۷۷۹–۷۹۱ | چرخهٔ Post↔Comment و forward declarations | قفل برش چرخه و اعلام آن در پرامپت |
| ۷۹۳–۸۱۷ | پوشش model/schema/route/registry | هیچ entity/table/endpoint بی‌خروجی نمی‌ماند |
| ۸۱۹–۸۳۵ | ادمین: پوشش، synthesized، gaps، خارج از guard | قفل پنل ادمین و صفحهٔ ورود بیرون نگارد |
| ۸۳۷–۸۵۶ | checkpoint انتهای section، _SECTION_CHECKS، ledger، status=open | قفل نظم گیت‌ها و دفتر کار |
| ۸۵۸–۸۶۶ | حل‌پذیری symbols و ممنوعیت read آدرس بی‌پشتوانه | سلامت جدول نمادها |
| ۸۶۸–۸۸۰ | غلبهٔ پروفایل هدف و رکورد overrides + remap SQLite | قفل اولویت استک هدف و شفافیت تغییر |
| ۸۸۲–۸۹۷ | یک instruction/یک فایل + زنجیرهٔ EXTEND | قفل تقسیم فایل بزرگ روی ادامهٔ همان فایل |
| ۸۹۹–۹۰۹ | round-trip ذخیره + ISA + disassemble | ماندگاری و قابل‌بازبینی بودن برنامه |
| ۹۱۱–۹۱۹ | ردّ کامپایل بلوپرینت شکسته | fail-closed پیش از هزینهٔ API |
| ۹۲۲–۹۲۴ | کامنت ASSEMBLER | نشانه‌گذاری |
| ۹۲۷–۹۵۰ | `test_assembler_offline` شروع: fixture و by_op | بستر آمار پرامپت‌ها |
| ۹۵۲–۹۶۷ | پوشش رندر و نام/مسیر فایل | هر نوشتار مسیر خود را می‌شناسد |
| ۹۶۹–۹۸۱ | ضدنشت (repr پایتون، آدرس خام، دو نیمهٔ پرامپت) | عدم آلودگی فایل خروجی با بازنمایی داخلی |
| ۹۸۳–۱۰۰۲ | Flask/React/SQLAlchemy/Blueprint/بدون /api/api | قفل استکِ اعلام‌شده |
| ۱۰۰۴–۱۰۲۲ | قرارداد Props یکتا و جمع صحیح | سازگاری props بین تولیدکننده و مصرف‌کننده |
| ۱۰۲۴–۱۰۳۴ | auditها: JSONخواه، غیرنویسنده، manifest | تفکیک audit از emit و تجهیز import-audit |
| ۱۰۳۶–۱۰۵۰ | EXTEND: «The file so far» / «Only the new part» / artifacts | ادامهٔ صحیح فایل نیم‌ساخته |
| ۱۰۵۲–۱۰۶۶ | قطعیت متن و بازهٔ اندازهٔ کل | اعتبار مقایسه‌های متنی آینده |
| ۱۰۶۸–۱۰۸۱ | ردّ رندر آدرس حل‌ناشدنی | fail-closed پرامپتِ ناقص |
| ۱۰۸۴–۱۰۸۶ | کامنت EDITOR | نشانه‌گذاری |
| ۱۰۸۹–۱۱۱۴ | `test_editor_offline` شروع: root، Editor، helper refused | بستر چک‌های خسارت |
| ۱۱۱۶–۱۱۵۸ | محصورسازی: ۷ traversal، ۴ device، ۵ hostile، journal، symlink | امنیت مسیر در برابر خروجی‌های مدل |
| ۱۱۶۰–۱۱۷۵ | write-once، سقف حجم، متن‌بودن | جلوگیری از له‌شدن فایل و محتوای نامشروع |
| ۱۱۷۷–۱۲۰۷ | undo ترتیبی extend/overwrite/delete + rollback دوباره | برگشت‌پذیری کامل mutations |
| ۱۲۰۹–۱۲۲۵ | savepoint=revert_to(mark) در سطح instruction | واحد برگشت درست برای EMIT+EXTEND |
| ۱۲۲۷–۱۲۴۷ | ماندگاری journal بین پروسه‌ها + report خالی + پاک‌سازی | undo پس از کرش |
| ۱۲۵۱–۱۲۵۳ | کامنت INTAKE | نشانه‌گذاری |
| ۱۲۵۶–۱۲۶۴ | docstring `test_intake_offline` | انگیزهٔ تاریخی ماژول intake |
| ۱۲۶۶–۱۳۰۱ | screening (۱۶ case + ۲ ترکیب سلام+درخواست) | قفل کامل رده‌بندی پیام |
| ۱۳۰۳–۱۳۱۵ | detect_language و local_readiness | قفل زبان‌یابی و آستانه‌های آمادگی |
| ۱۳۱۷–۱۳۲۷ | case سرخطی «سلام» | قفل: هیچ ساختنی از احوال‌پرسی |
| ۱۳۲۹–۱۳۴۹ | ده junk و ده اسپم یکسان | قفل بسته‌شدن جلسه و بریدن سریع‌تر اسپم |
| ۱۳۵۱–۱۳۵۶ | اسکیلیشن پاسخ‌ها | عدم تکرار بی‌فایدهٔ سؤال |
| ۱۳۵۸–۱۳۶۸ | پیام اول روشن → build | مسیر سریعِ مشروع |
| ۱۳۷۰–۱۳۸۶ | مونتاژ چندنوبتی هدف | merge اطلاعات پراکنده |
| ۱۳۸۸–۱۳۹۳ | مرز پرسشگری | ساختن نهایی پس از حدّ سؤال |
| ۱۳۹۵–۱۴۰۷ | «بساز» با/بدون زمینه | فرمان کاربر و گارد زمینهٔ خالی |
| ۱۴۰۹–۱۴۱۶ | خروج/exit | پایان مکالمه |
| ۱۴۱۸–۱۴۳۲ | حلقهٔ review با classify_intent | عدم فریب‌خوردن حلقهٔ بازبینی |
| ۱۴۳۵–۱۴۳۷ | کامنت SCENARIOS | نشانه‌گذاری |
| ۱۴۳۹–۱۴۷۵ | `SCENARIOS` (۱۲ سناریو) | ماتریس زبان/طول/سروصدا/تناقض ورودی |
| ۱۴۷۸–۱۶۱۳ | `run_scenario` | اجرای پایپ‌لاین واقعی + ۱۳ بازرسی خروجی |
| ۱۶۱۶–۱۶۱۸ | کامنت CHANGE FLOW | نشانه‌گذاری |
| ۱۶۲۱–۱۶۹۴ | `test_change_flow` | انتشار واقعی apply_change و رگرسیون con4 |
| ۱۶۹۷–۱۶۹۹ | کامنت MAIN | نشانه‌گذاری |
| ۱۷۰۲–۱۷۶۲ | `main`: CLI، ترتیب لایه‌ها، سناریوها، change flow، گزارش، exit code | نقطهٔ ورود و دروازهٔ CI |
| ۱۷۶۵–۱۷۶۶ | گارد `__main__` | اجرای ماژولی |

## ۷) بازبینی سخت‌گیرانه

- **test_runner.py:46 + 49–53 — وضعیت سراسری `results`:** لایه‌ها بدون پاک‌سازی روی هم انبار می‌شوند (به عمد، برای شمارش نهایی)؛ اما اگر لایه‌ای در میانهٔ کار exception بدهد، partial-results می‌ماند و در pytest (`test_engine_selftest.py:44`) آن partial به‌عنوان نتیجهٔ همان لایه سنجیده می‌شود و بقایای لایهٔ بعدی را آلوده می‌کند اگر clear نشده باشد (خود تست در ۳۹–۴۵ پاک می‌کند، پس قراردادِ پاک‌سازی خارجی است و فراخوانندهٔ جدید باید به آن پایبند باشد).
- **test_runner.py:445–448 — چک دیوار یک‌طرفه است:** شرط `len(calls) <= ceiling` است؛ رگرسیونی که کلاً هیچ کالی نفرستد هم سبز می‌گذرد (جبران فقط از چک بعدیِ `retried==20` می‌آید). سقف نیز از ثابت‌های env-محور `QUOTA_WALL` (blueprint_store.py:44، `LAZARUS_BP_QUOTA_WALL`) و `MAX_WORKERS` (blueprint_units.py:31، `LAZARUS_BP_WORKERS`) در import-time می‌آید؛ بالا بردن آن‌ها در محیط، تشخیص overshoot را بی‌اثرتر می‌کند.
- **test_runner.py:393/407/482 — AssertionError داخل worker:** `blueprint_units._run_units` فقط `_Stopped/BudgetSkipped/AIError` را می‌خورد (blueprint_units.py:250-۲۶۵)؛ پس اگر یونیتِ done دوباره ساخته شود، AssertionError از `future.result()` می‌گذرد و لایه را می‌شکند — تشخیص درست است ولی به‌شکل «کرش» نه FAIL ثبت‌شده در `results` (پیام خطا در گزارش Failures نمی‌آید).
- **test_runner.py:786 — `next(...)` بدون default:** یافتن instruction ورودِ چرخه با تطبیق `label.split(".part")[0] == pair["entry"]`؛ تغییر قرارداد نام‌گذاری label در کامپایلر → `StopIteration` و کرش لایهٔ کامپایلر به‌جای چک FAIL.
- **test_runner.py:1731 — `--only` change flow را بی‌سند می‌پرد:** شرط `not args.skip_change and not wanted` یعنی `--only` به‌تنهایی (بدون `--skip-change`) سناریوی change را اجرا نمی‌کند؛ help هیچ‌کدام را نمی‌گوید (`--skip-change` حتی help ندارد — خط ۱۷۰۶).
- **test_runner.py:1611 — کلیدهای `ok` و `path` بی‌مصرف در گزارش:** `main` از summary فقط number/label/type/language/score/seconds را چاپ می‌کند (۱۷۴۱–۱۷۴۳)؛ `ok` و `path` ساخته می‌شوند ولی هیچ مصرفی در خود فایل ندارند (دادهٔ بالقوه برای گسترش، فعلاً مرده).
- **test_runner.py:44 — مسیر temp ثابت و قابل‌پیش‌بینی:** `gettempdir()/lazarus_engine_test_output` بدون `O_EXCL`/نام یکتا؛ در میزبان چندکاربره pre-creation یا جای‌گذاری symlink توسط کاربر دیگر ممکن است (ریسک کم در محیط CI ایزوله؛ pytest با monkeypatch رفعش می‌کند).
- **وابستگی گسترده به API خصوصی (طراحی‌شده ولی بدهی نگهداری):** `bp._run_units` (۳۹۰/۴۰۵/۴۳۸/۴۵۶/۴۸۰)، `bp._is_quota_error` (۴۱۸/۴۲۰)، `bp._type_names` (۵۴۶)، `ce._SECTION_CHECKS` (۸۴۶)، `assembler._component_contract` (۱۰۱۴)، `proposal_engine._script_ratio` (۱۴۸۰) و `_LANG_THRESHOLD/_LANG_DEFAULT` (۱۵۴۵). هر تغییر نام/امضای این‌ها سوت را می‌شکند — البته همین اتصال تنگ است که «تست و موتور با هم واگرا نمی‌شوند» را تضمین می‌کند (کامنت ۱۵۴۱–۱۵۴۴).
- **test_runner.py:1064–۱۰۶۶ — بازهٔ اندازهٔ سخت‌کد:** `100_000 < total < 2_000_000` کاراکتر؛ رشد محتوا یا تغییر قالب پرامپت‌ها نزدیک مرز ۲M چک را بدون تغییر منطق می‌شکند؛ `len(p)` به `Prompt.__len__` (assembler.py:74–۷۵) وابسته است و اگر آن property حذف شود معنای چک عوض می‌شود.
- **test_runner.py:1021–۱۰۲۲ — گارد جمع مکسرایی:** `"categorys" not in "".join(p.user …)` زیررشته‌ای است روی کل متن؛ کلمهٔ مشروعی که اتفاقاً حاوی این توالی شود false-positive می‌دهد (فعلاً نامحتمل، ولی شکننده).
- **test_runner.py:206–۲۰۹ / ۲۱۹–۲۲۱ — I/O واقعی بدون گارد OSError:** نوشتن فایل خراب/legacy در tmp مشترک؛ خطای دیسک/مجوز به‌صورت exception لایه بالا می‌رود (مثل بقیهٔ لایه‌ها به‌جای FAIL). minor.
- **پاک‌سازی ناهمگون فایل‌ها:** لایه‌های blueprint/editor فایل‌های scratch را پاک می‌کنند (۴۱۱/۴۷۴/۴۸۷/۵۴۱–۵۴۳/۱۲۴۷)، اما `run_scenario` فایل‌های `scenario_NN.json` (۱۴۸۹) و `test_change_flow` فایل `change_flow.json` (۱۶۳۴/۱۶۹۴) را عمداً نگه می‌دارد — رشد تدریجی پوشهٔ tmp بین اجراها.
- **TODO/کد مرده:** در سطح این فایل یافت نشد (بدون TODO/FIXME؛ تابع و متد بی‌مصرف وجود ندارد).
- **ریسک امنیتی:** افزون بر مورد OUTPUT_DIR، هیچ ورودی خارجی پردازش نمی‌شود؛ چک‌های امنیتی (confinement مسیر) خودِ این فایل بخشی از دفاع است. `except Exception` در ۱۴۹۹/۱۶۴۲ عمدی و noqa-دار است و `KeyboardInterrupt/SystemExit` را می‌گذارد (BaseException هستند) — درست.

## ۸) اتصال‌ها

**چه کسانی این فایل را مصرف می‌کنند (Grep روی src/ و tests/ و CI):**
- `tests/test_engine_selftest.py:20` — `from lazarus.engine import test_runner as tr`؛ در ۳۳–۵۴ هر یک از ۶ لایهٔ آفلاین را با `OUTPUT_DIR` موقتی و `results.clear()` اجرا و شکست‌ها را با detailهای خود هارنس به pytest منتقل می‌کند (T2.1 / Issue #14).
- `tests/test_runner_hygiene.py:22` — همان import؛ ۹۳–۹۸: `tr.OUTPUT_DIR` نباید داخل پکیج باشد؛ ۱۰۱–۱۰۷: نباید `def _script_share` در سورس `tr.__file__` باشد (کپی دوم فرمول اسکریپت ممنوع — «the drift-prone copy is back»)؛ ۱۱۲–۱۱۴: رشتهٔ `AI-DEPENDENT` باید در سورس بماند.
- `.github/workflows/ci.yml:29-30` — step «Engine self-test (offline, no API calls)»: `python -m lazarus.engine.test_runner --offline` (توضیح «221 checks» در خط ۲۵).
- `.github/pull_request_template.md:18` — آیتم چک‌لیستِ خودآزمایی موتور.
- داخل `src/` هیچ importکننده‌ای ندارد (فقط ارجاع‌های خودش در docstring، خط ۱۷–۱۹).

**این فایل چه چیزهایی را مصرف می‌کند:** `lib` (utf8_console/extract_json/extract_json_array/STATS)، `proposal_engine` (blank/count/gate/item_by_id/load/save/normalize/render/quality/iter/build/apply_change + خصوصی‌های `_script_ratio`/`_LANG_*`)، `blueprint_engine` فاساد (store/units/validate: blank/validate/mark_done/is_done/save/load/_run_units/Budget/mark_failed/attempts_on/_is_quota_error/QUOTA_WALL/MAX_WORKERS/remaining_units/_type_names/errors_of/entity_classes/AIError)، `compiler_engine` (compile/save/load/disassemble/CompileError/_SECTION_CHECKS)، `isa.validate_program`، `reference_rom.blueprint`، `assembler` (assemble_program/assemble/_component_contract/AssemblyError/Prompt)، `editor` (MAX_FILE_BYTES/Editor/EditorError)، `intake` (MAX_USELESS/IntakeSession/detect_language/local_readiness/screen_message)، `proposal_runner.classify_intent`.
