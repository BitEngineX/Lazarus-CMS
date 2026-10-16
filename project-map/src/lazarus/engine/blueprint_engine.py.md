# مستند کامل فایل `src/lazarus/engine/blueprint_engine.py`
> تولیدشده در بازبینی عمیق ۴-عاملی LAZARUS · commit 00c699e · tag v5.13.3 · 2026-10-16

## ۱) شناسنامه

| ویژگی | مقدار |
|---|---|
| مسیر نسبی | `src/lazarus/engine/blueprint_engine.py` |
| تعداد خطوط واقعی | ۶۱۹ خط (لیست مرجع: ۶۱۸) |
| نوع فایل | Python — هستهٔ تولید Blueprint (نما/Facade + ارکستراسیون) |
| جایگاه در پکیج | مرحلهٔ سوم پایپ‌لاین `chat → Proposal → Blueprint → ISA → ASM → executor`؛ در لایهٔ engine کنار `proposal_engine.py` (پیش از خودش) و `compiler_engine.py` (بعد از خودش) |
| نقش یک‌خطی | تبدیل پراپوزال تأییدشده به مدل طراحی OO ماشین-خوان (layers/modules/classes/methods/tables/ui/api/use_cases) — یا با حلقهٔ ۱۰ مرحله‌ایِ چک‌پوینت‌دار استاندارد (`build_blueprint`) یا با تک‌کال مود سریع (`quick_blueprint`) |

## ۲) جایگاه در معماری

این فایل بعد از approval پراپوزال و قبل از کامپایلر می‌نشیند؛ session.py (`src/lazarus/modules/session.py`) بر اساس `build_depth` یکی از دو تابع `quick_blueprint` یا `build_blueprint` را با Budget اجرا صدا می‌زند و گزارش‌های `"[n/m] label"` را برای نوار پیشرفت parse می‌کند. خودِ فایل از 5.13.x به‌صورت **facade** (کامنت T7.1، خطوط ۴۰–۴۸) نوشته شده: پیاده‌سازی در چهار ماژول است — `blueprint_store` (لجر چک‌پوینت + Budget، بدون API)، `blueprint_units` (رانندهٔ واحد + kit پرامپت + دیوار سهمیه)، `blueprint_stages` (نُه جفت build/apply بدون state)، `blueprint_validate` (چک‌های قطعی + validate + repair) — و این فایل دقیقاً همان سطح نمادِ قبل از split را re-export می‌کند تا `session.py` (دسترسی با attribute ماژول) و `blueprint_runner.py:36` (نام‌های صریح) دست‌نخورده کار کنند. ارکستراسیون خودش — `build_blueprint` و reporter آن و کل مسیر quick — در همین فایل می‌ماند. خروجی هر دو مسیر یک schema واحد blueprint است که کامپایلر و اسمبلر «نمی‌فهمند quick رخ داده».

## ۳) وابستگی‌ها

| واردشده | از کجا | برای چه |
|---|---|---|
| `json`, `os`, `re`, `threading` | stdlib (خط ۵۵–۵۸، همگی `noqa: F401`) | صرفاً نگه‌داشتن قرارداد سطح (surface contract) — قبل از split در همین فایل استفاده می‌شدند |
| `time` | stdlib (خط ۵۹) | `time.strftime` برای `built_at` (خط ۲۱۶، ۵۱۴) و `time.monotonic` برای ددلاین quick (خط ۵۰۰، ۵۳۸، ۵۴۲، ۵۹۱) |
| `Callable` | `collections.abc` (خط ۶۰) | type hint `should_stop` |
| `ThreadPoolExecutor`, `as_completed` | `concurrent.futures` (خط ۶۱–۶۲، noqa) | surface contract — اجرای موازی واحدها حالا داخل `blueprint_units._run_units` است |
| `paths` | `.` (خط ۶۴، noqa) | surface contract |
| `AIError`, `PLACEHOLDERS`, `STATS`, `ask_json`, `atomic_write`, `contains` | `.lib` (خط ۶۵–۶۶؛ فقط `AIError` در این فایل واقعاً استفاده می‌شود) | AIError در exceptهای خط ۲۶۶، ۳۰۴، ۵۶۰؛ بقیه surface contract |
| `_Stopped`, `iter_items`, `normalize_text` | `.proposal_engine` (خط ۶۷–۶۸، noqa) | surface contract |
| بلوک بزرگ `blueprint_store` (خط ۷۰–۷۶): `BLANK_PATH`, `BLUEPRINT_PATH`, `METHOD_BATCH`, `QUOTA_WALL`, `TABLE_BATCH`, `USECASE_BATCH`, `MAX_UNIT_ATTEMPTS`, `_QUOTA_MARKS`, `_is_quota_error`, `Budget`, `blank_blueprint`, `load_blueprint`, `save_blueprint`, `is_done`, `mark_done`, `mark_failed`, `attempts_on`, `forget`, `exhausted_units`, `clear_attempts`, `_batches`, `classes_of`, `class_by_id`, `entity_classes`, `all_method_ids`, `_method_batches`, `_table_batches`, `_usecase_batches`, `unit_for_method`, `unit_for_table`, `unit_for_usecase` | `.blueprint_store` | `BLUEPRINT_PATH` و `Budget` و `blank/load/save` و `classes_of`/`entity_classes` و `mark_*`/`attempts_on` و `_is_quota_error` واقعاً مصرف می‌شوند؛ بقیه surface contract |
| بلوک `blueprint_units` (خط ۷۷–۸۰): `BudgetSkipped`, `MAX_WORKERS`, `_IDENT`, `_ident`, `_clean`, `_as_list`, `_str_list`, `_context_block`, `_architecture_block`, `_class_roster`, `_enum_roster`, `_method_roster`, `_notes_block`, `_TYPE_RULE`, `_run_units` | `.blueprint_units` | فقط `_run_units` و `_method_batches` (از store) در ارکستراسیون مصرف می‌شوند؛ بقیه surface contract |
| بلوک `blueprint_stages` (خط ۸۱–۸۹): `_SYSTEM`, `_TOKENS`, `_proposal_digest`, شکل‌های JSON (`_CONTEXT_SHAPE`…`_USECASE_SHAPE`)، `_HTTP_METHODS`, `_VISIBILITY`, `_REL_KINDS`, `_STEREOTYPES`، توابع build/apply (`build_context`, `build_architecture`, `build_inventory`, `_apply_inventory`, `build_class_detail`, `_apply_class_detail`, `build_methods`, `_apply_methods`, `build_tables`, `_apply_tables`, `build_ui`, `build_api`, `_apply_api`, `build_use_cases`, `_apply_use_cases`)، سقف‌های quick (`QUICK_MAX_PAGES`, `QUICK_MAX_ENTITIES`, `QUICK_MAX_ATTRIBUTES`, `QUICK_MAX_CAPABILITIES`)، `PAGE_TEMPLATES`, `build_quick_map`, `apply_quick_map`, `default_quick_map` | `.blueprint_stages` | build_* / apply_* / `build_quick_map` / `apply_quick_map` / `default_quick_map` در ارکستراسیون مصرف می‌شوند؛ بقیه surface contract |
| بلوک `blueprint_validate` (خط ۹۰–۹۴): `_CONTAINERS`, `_PRIMITIVES`, `_TYPE_TOKEN`, `_issue`, `_type_names`, `_known_types`, `_check_types`, `_check_references`, `_check_structure`, `_check_contracts`, `_check_data_model`, `_check_api_and_flows`, `_check_scope`, `errors_of`, `validate`, `_rebuild`, `_apply_rebuild`, `repair`, `QUICK_GATE_CHECKS`, `validate_quick` | `.blueprint_validate` | `validate`، `errors_of`، `repair`، `validate_quick` در ارکستراسیون مصرف می‌شوند؛ بقیه surface contract |

## ۴) ثابت‌ها و متغیرهای سطح ماژول

| نام | نوع | مقدار | نقش |
|---|---|---|---|
| docstring (خط ۱–۴۸) | str | شرح ۱۰ مرحله + یادداشت T7.1 | سند معماری داخل فایل |
| `MAX_REPAIR_ROUNDS` (خط ۹۶) | int | `int(os.environ.get("LAZARUS_BP_REPAIR_ROUNDS", "2"))` | حداکثر دورهای repair؛ قابل‌تغییر با env |
| `STAGES` (خط ۱۵۱–۱۵۲) | tuple[str] | `("context","architecture","inventory","classes","methods","tables","ui","api","usecases","validate","repair")` | ۱۱ نام قابل‌قبول برای `--only` |
| `STAGE_COUNT` (خط ۱۵۹) | int | `10` | مخرج نوار پیشرفت استاندارد؛ validate و repair هر دو گام ۱۰ (کامنت خط ۱۵۵–۱۵۸: نوار یازده‌تایی «یک گام کوتاه‌تر از انتها می‌ماند») |
| `QUICK_STAGE_COUNT` (خط ۱۶۵) | int | `4` | مخرج صادقانهٔ مسیر quick: یک کال، گسترش قاعده‌محور، گیت سریع، اعتبارسنجی+ذخیره (کامنت خط ۱۶۱–۱۶۴) |
| `QUICK_DEFAULT_MAX_CALLS` (خط ۴۵۴) | int | `3` | بودجهٔ کال quick: «یکی طراحی، سه سقف سخت وقتی API بدرفتار است» (کامنت ۴۵۱–۴۵۳) |
| `QUICK_DEFAULT_MAX_SECONDS` (خط ۴۵۵) | int | `420` | سقف ثانیهٔ quick از جدول spec (بودجهٔ blueprint مود quick) |

## ۵) کلاس‌ها و توابع

### `blueprint_report(data: dict) -> dict` — خطوط ۱۰۵–۱۳۱
- **ورودی:** blueprint کامل (`data`).
- **خروجی:** dict گزارش: `modules`, `classes`, `enums`, `methods`, `contracted`, `tables`, `screens`, `endpoints`, `use_cases`, `issues`, `errors`, `status`, `calls_used`, `units_done`, `units_failed`.
- **منطق:** متدها از همهٔ کلاس‌ها صاف می‌شوند (خط ۱۰۶)؛ `contracted` = متدهایی که `inputs is not None` دارند (خط ۱۰۷)؛ اعداد از شاخه‌های مختلف data شمرده می‌شوند؛ `status` پیش‌فرض `"not run"` (خط ۱۲۱). اگر `data["quick"]` موجود باشد (فقط ران‌های quick) به گزارش پیوست می‌شود (کامنت خط ۱۲۶–۱۲۷: «standard blueprints هرگز این کلید را نمی‌گیرند تا downstream شکل جدیدی یاد نگیرد»).
- **raises:** KeyError اگر `progress` نباشد (خط ۱۲۲–۱۲۴ مستقیم به `data["progress"]` دسترسی دارد).

### `remaining_units(data: dict) -> int` — خطوط ۱۳۵–۱۴۳
- **ورودی:** blueprint.
- **خروجی:** int — چند واحد یک run ادامه‌دار هنوز باید ساخته شود.
- **منطق:** پایه ۲ (context + architecture)؛ + `len(modules)*2 + 1` (inventory و api برای هر ماژول + ui)؛ برای هر کلاس `1 + len(_method_batches(entry))`؛ + batchهای جدول + batchهای usecase؛ منهای `len(progress.completed)`؛ کف صفر با `max(0, ...)`.
- **کاربرد واقعی:** session.py برای محاسبهٔ «چقدر مانده» بعد از پایان/quota؛ test_session.py قرارداد کامل‌بودن را با همین تابع قفل می‌کند.

### `build_blueprint(proposal, *, path=BLUEPRINT_PATH, proposal_path=None, resume=True, retry_failed=False, max_calls=None, only=None, progress=None, should_stop=None) -> dict` — خطوط ۱۶۸–۴۴۳
- **ورودی:** `proposal` (dict پراپوزال)؛ `path` (فایل چک‌پوینت)؛ `proposal_path` (متادیتا)؛ `resume` (ادامه از چک‌پوینت)؛ `retry_failed` (پاک‌کردن شمارندهٔ شکست واحدهای مأیوس)؛ `max_calls` (سقف کال این run؛ None = بی‌سقف)؛ `only` (اجرای فقط یک مرحله از ۱۱ نام STAGES)؛ `progress` (callback پیام)؛ `should_stop` (poll توقف).
- **خروجی:** blueprint (همان `data` که آخرین بار ذخیره شده).
- **raises:** `AIError` — «no design context - nothing downstream can be built» (خط ۲۸۱) یا «budget of N calls was spent before the design context could be built» (خط ۲۷۸–۲۸۰)؛ همچنین re-raise AIError کال context/architecture پس از mark_failed (خط ۲۶۹، ۳۰۸).
- **منطق گام‌به‌گام:**
  1. **helperهای داخلی:** `say` (پیام اگر progress باشد، خط ۱۹۱–۱۹۳)؛ `wanted(stage)` = فقط یک مرحله اگر `only`، خط ۲۱۹–۲۲۰؛ `stopped()`، خط ۲۲۲–۲۲۳؛ `halted()` — سه بند توقف: stop با پیام «Stopped by request. N unit(s) left - rerun to continue; nothing built so far is lost.» / دیوار سهمیه با «The API is refusing every call…» / بادکردن بودجه با «Budget of N calls reached…» (خط ۲۲۵–۲۳۹).
  2. **خط ۱۹۵–۱۹۷:** بارگذاری (resume) یا blank؛ `Budget(max_calls, spent_before=data["progress"].get("calls_used", 0))` — کامنت: «سقف مالِ این run است؛ چک‌پوینت هزینهٔ عمر را ثبت می‌کند».
  3. **خط ۱۹۹–۲۰۹:** خواندن `project_brief`؛ اگر خالی: هشدار «deriving everything from the answers»؛ **گارد ترکیب دو پروژه:** اگر blueprint موجود برای پروژهٔ دیگری است و واحدی تکمیل شده ← هشدار و شروع از blank (خط ۲۰۴–۲۰۹).
  4. **خط ۲۱۱–۲۱۷:** نوشتن `data["source"]` = proposal_path/project_name/project_type/proposal_score (از audit.status)/built_at.
  5. **مرحلهٔ ۱ context (خط ۲۴۱–۲۶۹):** گیت `attempts_on >= MAX_UNIT_ATTEMPTS` ← «keeps failing - skipped; --retry-failed to force another try» و return (خط ۲۵۱–۲۵۴؛ کامنت ۲۴۴–۲۵۰: retry بی‌پایانِ پرامپت بی‌جواب فقط کال می‌سوزاند؛ `exhausted_units` به caller می‌گوید «keeps failing» نه دیوار سهمیه؛ `--retry-failed` یا پاسخ دوبارهٔ وب شمارنده را می‌پاکد). سپس `[1/10] distilling the proposal into a design context...`؛ `budget.take()`؛ `build_context(proposal)`؛ mark_done؛ ثبت `calls_used`؛ ذخیره؛ پیام `project_name | N actors | N capabilities`؛ در except AIError: `mark_failed(..., transient=_is_quota_error(exc))`، ذخیره، raise.
  6. **خط ۲۷۱–۲۸۳:** اگر `design_context` نیست: اگر stop شد ← return؛ اگر `only ∈ (None, "context")`: اگر بودجه باد کرده AIError خاص بودجه، وگرنه AIError «no design context…»؛ اگر `only` دیگری بود: هشدار «no design context yet; run without --only first» و return.
  7. **مرحلهٔ ۲ architecture (خط ۲۸۵–۳۰۸):** همان گیت تلاش‌مأیوس با پیام خودش؛ `[2/10] laying out layers and modules...`؛ build/mark/save/پیام `N layers, N modules`؛ except مانند مرحلهٔ ۱.
  8. **خط ۳۱۰–۳۱۵:** `modules` خالی ← «no architecture yet - stopping here» و return؛ `halted()` ← return.
  9. **مرحلهٔ ۳ inventory (خط ۳۱۷–۳۲۹):** `[3/10] naming classes, one call per module...`؛ `_run_units` با واحدهای `inventory:{m.id}` و build/apply جفتی؛ پیام `N classes, N enums`؛ `halted()` ← return.
  10. **مرحلهٔ ۴ classes (خط ۳۳۱–۳۴۲):** `[4/10] designing each class...`؛ واحد `class:{c.id}` برای هر کلاس از `classes_of(data)`.
  11. **مرحلهٔ ۵ methods (خط ۳۴۴–۳۶۰):** `[5/10] writing method contracts...`؛ واحدهای `methods:{class_id}:{index}` روی batchهای `_method_batches`؛ پس از پایان: گزارش `N/M methods contracted`.
  12. **مرحلهٔ ۶ tables (خط ۳۶۲–۳۷۳):** `[6/10] mapping entities onto tables...`؛ واحدهای `tables:{i}` روی `_table_batches(data)`.
  13. **مرحلهٔ ۷ ui (خط ۳۷۵–۳۸۵):** `[7/10] screens...`؛ تک‌واحد `ui` با apply = `target.update({"ui": result})`.
  14. **مرحلهٔ api (خط ۳۸۷–۳۹۷):** `[8/10] endpoints, one call per module...`؛ واحدهای `api:{m.id}`.
  15. **مرحلهٔ ۸ usecases (خط ۳۹۹–۴۱۰):** `[9/10] use cases bound to real methods...`؛ واحدهای `usecases:{i}` روی `_usecase_batches`.
  16. **مراحل ۹–۱۰ validate+repair (خط ۴۱۲–۴۲۹):** `[10/10] validating references...`؛ `validate(data)`؛ ذخیره؛ پیام `N errors, N warnings`؛ سپس تا `MAX_REPAIR_ROUNDS` دور: break اگر خطا نیست یا بودجه باد/دیوار یا stop؛ `repair(data, budget, path, say, should_stop)`؛ اگر صفر ترمیم کرد break؛ دوباره validate + ذخیره + پیام `N errors remain`.
  17. **fail-closed (خط ۴۳۱–۴۳۹):** کامنت «ران زودتر-ایستیده به‌طور کامل چک نشده، پس هرگز نباید خود را پاک جلوه دهد»؛ اگر خطا مانده `status="failed"`؛ elif بودجه/دیوار/failed/remaining ← `status="partial"`؛ وگرنه `status="ok"`.
  18. **خط ۴۴۱–۴۴۳:** ثبت `calls_used` نهایی، ذخیره، بازگشت.
- **عوارض جانبی/IO:** نوشتن مکرر فایل blueprint (هر واحد)؛ مصرف Budget؛ هیچ کال شبکهٔ مستقیم (از طریق build_*ها که ask_json را صدا می‌زنند).

### `quick_blueprint(proposal, *, path=BLUEPRINT_PATH, proposal_path=None, max_calls=3, max_seconds=420, budget=None, progress=None, should_stop=None) -> dict` — خطوط ۴۵۸–۶۱۸ (مسیر FB)
- **ورودی:** مانند build_blueprint اما `budget` اختیاری با پروتکل Budget استاندارد (`take()`, `exhausted`, `total`) تا session بودجهٔ run-wide بدهد (docstring خط ۴۸۶–۴۸۹)؛ سقف ثانیه محلی روی `max_seconds` (spec: 420s).
- **خروجی:** blueprint کامل + بلاک `data["quick"]` تلمتری.
- **raises:** هیچ AIErrorای به بیرون درز نمی‌کند — «تخریب طراحی است، نه حالت شکست» (docstring خط ۴۷۹–۴۸۴): هرچه مدل نداد از پروفایل پیش‌فرض پر و در `degraded_reasons` ثبت می‌شود؛ quick همیشه blueprint برمی‌گرداند.
- **منطق گام‌به‌گام:**
  1. **خط ۵۰۰–۵۰۳:** `started = time.monotonic()`؛ `deadline = started + max(0.05, float(max_seconds))` (کامنت: کف فقط از config صفر/منفی حافظت می‌کند؛ تست‌ها با کسر ثانیه می‌رانند).
  2. **خط ۵۰۵–۵۱۶:** `blank_blueprint()`؛ نوشتن `source` با کلید اضافی `"mode": "quick"`.
  3. **خط ۵۱۸–۵۲۵:** اگر budget ندادند ← `Budget(max_calls=max_calls)` محلی؛ متغیرها: `degraded: list[str]`، `quick_map: dict|None`، `attempts=0`، `calls_made=0` (فقط سهم quick از کیف پول مشترک)، `last_error=""`.
  4. **خط ۵۳۱:** `say("[1/4] drawing the quick map (one call)...")` — کامنت ۵۲۷–۵۳۰: قرارداد شماره‌گذاری مثل build_blueprint؛ session الگوی `"[n/m] label"` را برای شمارندهٔ نوار parse می‌کند؛ بدون آن نوار «اسم خام مرحله» را برای کل مرحله نشان می‌دهد — «مالک این را می‌خواند: لازاروس دیگر گزارش نمی‌دهد کجاست» (ریشهٔ هات‌فیکس 5.13.2).
  5. **حلقهٔ `while quick_map is None` (خط ۵۳۳–۵۶۲):** تلاش اول با stop فقط ← degraded «stopped by request - filled from the templates»؛ در تلاش‌های بعدی هرکدام از stop / ددلاین (`seconds budget of Ns ran out`) / دیوار (`the API is rate limiting`) / بودجه (`call budget of N ran out`) پیام خودش را در degraded می‌گذارد و break؛ `budget.take()` ناموفق ← degraded بودجه؛ سپس `attempts += 1; calls_made += 1`؛ `build_quick_map(proposal)`؛ در AIError فقط `last_error` ثبت و پیام `! quick map call N failed: ...` (بدون raise).
  6. **خط ۵۶۴–۵۷۰:** اگر نقشه نشد: اگر تلاش+خطا بود ← degraded `no usable map after N call(s): {last_error}`؛ سپس `quick_map = default_quick_map(proposal)` (مسیر قاعده‌محور — دلیل اینکه quick هرگز دست‌خالی برنمی‌گردد).
  7. **خط ۵۷۵–۵۷۷:** `[2/4] mapping entities onto tables...`؛ `apply_quick_map(data, quick_map)` و افزودن `reasons` بازگشتی به degraded؛ کامنت ۵۷۲–۵۷۴: این گام معادل مرحلهٔ ششم حلقهٔ استاندارد است و برچسبش عمداً همان نام آشنای مالک است.
  8. **خط ۵۷۹–۵۸۳:** `[3/4] running the quick gate...`؛ `validate_quick(data)`؛ خطای گیت ← degraded `quick gate failed with N error(s) - the design needs the standard run`.
  9. **خط ۵۸۵–۵۸۹:** `[4/4] validating and saving the blueprint...`؛ `validate(data)`؛ خطا ← degraded `validation reports N error(s) after synthesis`.
  10. **خط ۵۹۱–۶۱۲:** ساخت `data["quick"]` = `{mode:"quick", calls, budget_total, attempts, seconds (round 1), max_seconds (int), degraded (bool), degraded_reasons, pages, entities, gate:{status, checks, error_count, warning_count}}`؛ `progress.completed = ["quick"]`؛ `calls_used = budget.total`؛ ذخیره.
  11. **خط ۶۱۴–۶۱۸:** پیام خلاصهٔ `quick: N pages, N entities, N call(s), Ns` + « - degraded» اگر تخریب.
- **عوارض جانبی/IO:** overwrite کامل `path` («A quick blueprint always starts fresh and overwrites `path`» — docstring خط ۴۹۱)؛ یک کال مدل در سقف ۳.

## ۶) پوشش ترتیبی فایل

| خطوط | چی هست | چرا |
|---|---|---|
| ۱–۴۸ | docstring: فلسفهٔ ۱۰ مرحله + قرارداد T7.1 facade | سند معماری ماژول |
| ۵۰–۹۴ | importهای سطح + سه بلوک re-export بزرگ با noqa | قرارداد سطح نمادِ قبل از split |
| ۹۶ | `MAX_REPAIR_ROUNDS` از env | تنظیم‌پذیری repair |
| ۱۰۰–۱۳۱ | بخش Reporting: `blueprint_report` | تلمتری گزارش‌پذیر برای session/CLI |
| ۱۳۵–۱۴۳ | `remaining_units` | محاسبهٔ باقی‌ماندهٔ resume |
| ۱۴۷–۱۵۹ | بخش Orchestration: `STAGES` + `STAGE_COUNT` + کامنت چرا ۱۰ نه ۱۱ | قرارداد نوار پیشرفت استاندارد |
| ۱۶۱–۱۶۵ | `QUICK_STAGE_COUNT = 4` + کامنت «صادقانگی مخرج» | قرارداد نوار quick |
| ۱۶۸–۲۴۰ | `build_blueprint`: امضا، docstring، say/budget/brief/گارد پروژهٔ متفاوت/source/wanted/stopped/halted | زیرساخت ارکستراسیون |
| ۲۴۱–۲۸۳ | مرحلهٔ ۱ context + گیت attempts + fail روی نبود context | سنگ‌بنا؛ بدون آن هیچ چیز قابل ساخت نیست |
| ۲۸۵–۳۱۵ | مرحلهٔ ۲ architecture + گارد خالی modules + halted | ستون فقرات طرح |
| ۳۱۷–۴۱۰ | مراحل ۳–۸ با `_run_units` (inventory/classes/methods/tables/ui/api/usecases) | ۴۰–۹۰ کالِ واحدهای کوچک چک‌پوینت‌دار |
| ۴۱۲–۴۴۳ | validate + حلقهٔ repair + fail-closed + ذخیرهٔ نهایی | بستن قرارداد status |
| ۴۴۷–۴۵۵ | سرآغاز Fast Mode (FB) + QUICK_DEFAULT_MAX_CALLS/SECONDS + کامنت spec | مرز مسیر سریع |
| ۴۵۸–۴۹۵ | امضای `quick_blueprint` + docstring کامل (تک‌کال، degrade به‌مثابه طراحی، بودجهٔ مشترک، overwrite) | قرارداد مسیر سریع |
| ۴۹۶–۵۶۲ | setup + پیام [1/4] + حلقهٔ تلاش نقشه با چهار شاخهٔ degrade | هستهٔ quick |
| ۵۶۴–۵۸۹ | fallback قاعده‌محور + [2/4] apply + [3/4] گیت سریع + [4/4] validate | ساخت بدون شکست |
| ۵۹۱–۶۱۸ | بلاک تلمتری `data["quick"]` + completed=["quick"] + ذخیره + پیام خلاصه | گزارش‌دهی و نوار |

## ۷) بازبینی سخت‌گیرانه

- **سقف ثانیهٔ quick فقط در حلقهٔ تلاش نقشه چک می‌شود (خط ۵۳۷–۵۳۸، ۵۴۲):** بعد از رسیدن/ندادن نقشه، مراحل ۲–۴ (apply/گیت/validate) بدون چک deadline اجرا می‌شوند — درست است که آن‌ها کال شبکه ندارند و ارزان‌اند، ولی روی blueprintهای بزرگ (سقف ۱۲ صفحه) `apply_quick_map`+دو validate می‌توانند چند ثانیه اضافه کنند؛ سقف ۴۲۰s عملاً «سقف کالِ نقشه» است نه کل مرحله. ناسازگاری ظریف با docstring «The seconds cap is enforced locally against max_seconds (spec: 420s)» (خط ۴۸۹).
- **حلقهٔ while تضمین ≥۱ تلاش ندارد اگر stop از قبل فعال باشد (خط ۵۳۴–۵۳۶):** تلاش صفر با degraded «stopped by request» کاملاً قاعده‌محور پر می‌شود — سازگار با طراحی «همیشه blueprint برمی‌گردد»؛ عیب نیست اما یعنی quick با stop فعال عملاً default-site می‌سازد و مصرف بودجه/زمان چک‌پوینت‌های بعدی — رفتاری که session باید بداند (تست test_blueprint_quick این را پوشش می‌دهد).
- **`calls_made` در برابر `budget.total` (خط ۵۲۴، ۵۹۴–۵۹۵):** اگر session بودجهٔ run-wide مشترک بدهد، `budget_total` هزینهٔ کل run را نشان می‌دهد نه فقط quick؛ فیلد جدا `calls` این را اصلاح می‌کند اما نام `budget_total` می‌تواند در تحلیل تلمتری گمراه‌کننده باشد — مستند، نه باگ.
- **دو آنی از AIError در context/architecture به caller پرتاب می‌شود (خط ۲۶۹، ۳۰۸)** اما چون قبلش mark_failed+save شده، resume بعدی از همان‌جا ادامه می‌دهد؛ در عوض خطای تازه‌رسیده در build_quick_map بلعیده می‌شود (خط ۵۶۰–۵۶۲) — دو استراتژی متفاوت عمداً و سازگار با فلسفهٔ هر مسیر؛ فقط خوانندهٔ اول ممکن است گیج شود.
- **`remaining_units` مدل اولیهٔ خودش را دارد (خط ۱۳۵–۱۴۳):** اگر ساختار آینده مراحل جدیدی اضافه کند باید همین فرمول دستی هم به‌روز شود وگرنه «چقدر مانده» دروغ می‌گوید — ریسک همگرایی دو منبع حقیقت (STAGES در برابر فرمول).
- **`max(0.05, float(max_seconds))` (خط ۵۰۳):** مقادیر float بسیار کوچک از تست‌ها می‌آیند؛ اگر caller منفی بدهد بی‌خطا می‌پذیرد — محکم اما بی‌هشدار.
- **TODO/کد مرده:** یافت نشد؛ بلوک‌های noqa واقعاً surface contract هستند و کامنت خط ۵۰–۵۱ دلیلشان را می‌دهد.
- **ریسک امنیتی:** none خاص این فایل؛ کال‌های شبکه از طریق `lib.ask_json` با allowlist خودش.

## ۸) اتصال‌ها

**چه کسی این را می‌خواند/صدا می‌زند (Grep در src/ و tests/):**
- `src/lazarus/modules/session.py` — مصرف‌کنندهٔ اصلی: `blueprint_engine.quick_blueprint(...)` و `blueprint_engine.build_blueprint(...)`، `blueprint_engine.QUICK_STAGE_COUNT`، `blueprint_engine.STAGE_COUNT`، `blueprint_engine.remaining_units(blueprint)`؛ کامنت‌های session («build_blueprint returns normally when it runs out of quota…»، «build_blueprint takes no top-level notes…») به قرارداد همین فایل گره خورده‌اند.
- `src/lazarus/engine/blueprint_runner.py` — رانر CLI که نام‌های re-exported این فایل را مصرف می‌کند (قرارداد خط ۴۶ docstring: «blueprint_runner.py:36 explicit names»).
- تست‌ها: `tests/test_blueprint_quick.py`، `tests/test_blueprint_split.py`، `tests/test_quick_stage_notes.py`، `tests/test_budget_gates.py`، `tests/test_runner_hygiene.py`، `tests/test_shared_tools.py`، `tests/test_stop_signal.py` (همگی `from lazarus.engine import blueprint_engine as bp/be`)؛ `tests/test_session.py` قرارداد `remaining_units`/`mark_failed` را از طریق `S.blueprint_engine` می‌قفلد؛ `tests/test_quick_mode.py` از سطح session مسیر quick را می‌راند.
- سطح پایین‌تر: چهار زیرماژول store/units/stages/validate توسط همین فایل مصرف می‌شوند و هرگز مستقیماً توسط session.

**این چه چیزی را می‌خواند/صدا می‌زند:** `engine/lib.py` (AIError و در عمق call chain: ask_json/Budget لاگ‌پذیر)، `blueprint_store.py` (Budget، چک‌پوینت، batchها)، `blueprint_units.py` (`_run_units` — استخر اجرای موازی)، `blueprint_stages.py` (کال‌های مدل و applyها + مسیر quick map)، `blueprint_validate.py` (validate/repair/validate_quick)، و فایل JSON قالب `src/lazarus/engine/json/blueprint_blank.json` (از طریق `blank_blueprint`).

---

## به‌روزرسانی STATE — PB-01: عبور لغو به هفت مرحلهٔ استاندارد (2026-10-16)

> نویسنده: عامل STATE (تیم بیرونی ۲) · PR: agent/state/pb01-stop-propagation

هر هفت فراخوانی `_run_units()` در `build_blueprint()` (مراحل inventory/classes/methods/tables/ui/api/usecases، خطوط ~318-408) اکنون `should_stop=should_stop` را keywordی می‌دهند — پیش از فیکس، callback لغو که session به engine می‌داد در مراحل batch به driver نمی‌رسید و پس از stop همهٔ unitهای صف‌شده شروع می‌شدند (پروب ممیزی: units_started=10). همراه آن، `_run_units` (blueprint_units.py) پنجرهٔ submission را به MAX_WORKERS محدود کرد: submit بعدی فقط پس از complete شدن یکی، و چک stop روی هر submit — حتی در صورت رگرسیون آینده، شعاع آسیب یک موج است نه کل صف. آزمون رگرسیون: tests/test_stop_propagation.py (۱۰ unit، دو worker، توقف پس از موج اول → صفر call برای صف باقی‌مانده).
## به‌روزرسانی STATE — PB-03: اثر انگشت نسخه‌دار proposal در resume (2026-10-16)

> نویسنده: عامل STATE · PR: agent/state/pb03-resume-fingerprint

تابع تازهٔ `proposal_fingerprint(proposal)` — هش canonical نسخه‌دار (`fp1:` + sha256 ترانهاده‌شده) از brief (بدون `assumptions`) و پاسخ‌های تأییدشده (id→answer از project_proposal). `build_blueprint` آن را در `data["source"]["fingerprint"]` ذخیره می‌کند و هنگام resume علاوه بر نام مقایسه می‌کند: mismatch (هم‌نام اما متن تغییرکرده) → fresh reset با پیام صادقانه. checkpointهای بی‌اثرانگشتِ قدیمی به چک نام برمی‌گردند و از save بعدی اثر انگشت می‌گیرند (سازگاری رو به جلو). quick_blueprint همیشه fresh است و تغییر نکرده است.
## به‌روزرسانی STATE — PB-04: mode نویسندهٔ مطلق (2026-10-16)

> نویسنده: عامل STATE · PR: agent/state/pb04-mode-authority

تابع تازهٔ `blueprint_mode(data)` — discrimiator مرجع: `data["mode"]` اگر quick/standard باشد؛ در نبود آن (artifactهای قدیمی) fallback به presence کلید quick. هر دو نویسنده مهر می‌زنند: `build_blueprint` → `data["mode"]="standard"`، `quick_blueprint` → `"quick"`. `build_blueprint` با resume روی artifact quick → fresh rebuild با پیام صادقانه (گذار Quick→Standard دیگر state quick را به ارث نمی‌برد). `blueprint_report` فقط در mode==quick بلوک quick را گزارش می‌کند — artifact استاندارد با کلید legacy دیگر خود را quick کامل معرفی نمی‌کند.
