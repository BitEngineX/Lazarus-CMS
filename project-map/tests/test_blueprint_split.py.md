# مستند کامل فایل `tests/test_blueprint_split.py`

> تولیدشده در بازبینی عمیق ۴-عاملی LAZARUS · commit 00c699e · tag v5.13.3 · 2026-10-16

## ۱) شناسنامه

| ویژگی | مقدار |
|---|---|
| مسیر نسبی | `tests/test_blueprint_split.py` |
| تعداد خطوط واقعی | ۲۱۴ خط (`wc -l`) / آخرین سطر ۲۱۴ |
| حجم | ۹۹۵۵ بایت (`stat -c %s`) |
| نوع فایل | Python — ماژول pytest (تست قرارداد) |
| جایگاه در پکیج | ریشهٔ `tests/`؛ قفل تستِ رفرکتور T7.1 — تجزیهٔ `blueprint_engine` به فاساد + ۴ ماژول (`blueprint_store`, `blueprint_units`, `blueprint_stages`, `blueprint_validate`) |
| نقش یک‌خطی | اثبات «رفرکتور نامرئی» از دو رو: **Surface** (۱۲۰ نام سطح-بالاِ ماژول پیش-تجزیه عیناً re-export شده‌اند و هر نمونِ منتقل‌شده «همان آبجکت» ماژول خانه است) و **Behavior** (یک پاس واقعی میان-ماژولی فقط از فضای‌نام فاساد: store roundtrip، Budget، کلاسی‌فایر دیوار کوتا، درایور واحد با قرارداد stop، و validate/گزارش روی reference ROM). |

## ۲) جایگاه در معماری

این فایل گارد ضد-پوسیدگی فاساد T7.1 است (docstring خط ۱۵–۱۶: اگر کسی بعداً یک re-export را حذف کند یا «کمک کند» و تابعی را wrap کند، این تست‌ها قبل از هر مصرف‌کننده قرمز می‌شوند). مصرف‌کنندگانی که نامرئی بودن برای آن‌هاست: `session.py` (دسترسی attribute-محور) و `blueprint_runner.py:36` (نام‌های صریح) — همان جفتی که کامنت فاساد در blueprint_engine.py:44–47 نام می‌برد. سه تست اول سطح را قفل می‌کنند (hasattr، هویت `is`، شمارش `vars(bp)`) و چهار تست بعدی رفتار را از طریق فقط `bp.` می‌آزمایند تا هیچ میان‌بُری دور از فاساد ثابت نشود. صدا زننده: فقط runner pytest. مالکیت: **قرارداد سطح-ماژول فاساد (۱۲۰ نام: ۹۵ منتقل‌شده + ۶ مالک-فاساد + ۱۹ passthrough) و قراردادهای اجرایی invariance آن.**

## ۳) وابستگی‌ها

| واردشده | از کجا | دقیقاً برای چه |
|---|---|---|
| `threading` | stdlib | خط ۱۶۱–۱۸۴: `Event`/`Thread` برای سناریوی stop در درایور واحد |
| `time` | stdlib | خط ۱۷۹–۱۸۴: deadline و join برای سناریوی stop |
| `pytest` | pytest | فقط fixtureهای `tmp_path` (بدون mark/raises) |
| `lazarus.engine.blueprint_engine as bp` | src | خط ۲۴: فاساد — موضوع اصلی همهٔ تست‌ها |
| `lazarus.engine.blueprint_stages, blueprint_store` | src | خط ۲۵: ماژول‌های خانه برای مقایسهٔ هویت (`HOME`) |
| `lazarus.engine.blueprint_units, blueprint_validate` | src | خط ۲۶: همان |
| `lazarus.engine.reference_rom` | src | خط ۲۷: دادهٔ مرجع (`reference_rom.blueprint()`) برای تست‌های validate/report/prompt-kit |

## ۴) ثابت‌ها و متغیرهای سطح ماژول

| نام | نوع | مقدار/پیش‌فرض | نقش و اثر |
|---|---|---|---|
| `_STORE` | list[str] (خط ۳۰–۳۸) | ۳۱ نام (مثل `BLANK_PATH…unit_for_usecase`؛ شامل `Budget`, `blank_blueprint`, ledger و batch-سازها) | فهرست یخ‌زدهٔ نمادهای خانهٔ blueprint_store |
| `_UNITS` | list[str] (خط ۳۹–۴۲) | ۱۵ نام (`BudgetSkipped`, `MAX_WORKERS`, کیت prompt `_context_block…`, `_run_units`) | خانهٔ blueprint_units |
| `_STAGES` | list[str] (خط ۴۳–۵۱) | ۳۱ نام (`_SYSTEM…_apply_use_cases`؛ ۹ جفت build/_apply + شکل‌ها/ثابت‌ها) | خانهٔ blueprint_stages |
| `_VALIDATE` | list[str] (خط ۵۲–۵۶) | ۱۸ نام (`_CONTAINERS…repair`) | خانهٔ blueprint_validate |
| `_FACADE_OWN` | list[str] (خط ۵۷–۵۸) | `["MAX_REPAIR_ROUNDS", "STAGES", "STAGE_COUNT", "blueprint_report", "remaining_units", "build_blueprint"]` | ۶ نمادی که خودِ فاساد مالکیتشان را دارد (blueprint_engine.py:96/151/159/105/135/168) |
| `_PASSTHROUGH` | list[str] (خط ۵۹–۶۳) | ۱۹ نام (`annotations`, stdlibها، `paths`, نمادهای `lib/proposal_engine`) | نمادهای passthrough/contract-only که فاساد برای سازگاری import می‌کند (blueprint_engine.py:53–68) |
| `HOME` | dict[str, module] (خط ۶۵–۶۸) | union چهار دیکشنری comprehension | نگاشت «نام → ماژول خانه» برای assert هویت؛ ۳۱+۱۵+۳۱+۱۸ = ۹۵ نماد منتقل‌شده |
| `REQUIRED` | list[str] (خط ۶۹) | `sorted(HOME) + _FACADE_OWN + _PASSTHROUGH` | ۹۵ + ۶ + ۱۹ = **۱۲۰ نام** — همان عددی که docstring («exactly 120 top-level names») ادعا می‌کند؛ منبع حقِ تست سطح |

## ۵) کلاس‌ها و توابع

بخش‌بندی کامنت‌ها: «Surface» (خط ۷۲–۷۴) و «Behavior» (خط ۹۵–۹۷).

### ۵.۱) `test_the_facade_exports_the_entire_pre_split_surface()` — خط ۷۶–۷۹

| نام | سناریو | گام‌ها | assertهای کلیدی | چه قراردادی قفل می‌شود |
|---|---|---|---|---|
| `test_the_facade_exports_the_entire_pre_split_surface` | هیچ نامی از ۱۲۰ نامِ الزامی روی فاساد نباید گم شده باشد | ۱) `missing = [n for n in REQUIRED if not hasattr(bp, n)]`. | `not missing` با پیام `facade lost X of 120 names, first few: …` | حذف re-export (مثلاً تمیزکاری pyflakes) قرمز می‌شود — قفل وجودیِ سطح. |

### ۵.۲) `test_every_moved_symbol_is_the_home_modules_object()` — خط ۸۲–۸۶

| نام | سناریو | گام‌ها | assertهای کلیدی | چه قراردادی قفل می‌شود |
|---|---|---|---|---|
| `test_every_moved_symbol_is_the_home_modules_object` | هر نمونِ منتقل‌شده باید **همان آبجکت** ماژول خانه باشد (بدون کپی/wrapper/drift) | ۱) `copies = [n for n, home in HOME.items() if getattr(bp, n) is not getattr(home, n)]` — مقایسهٔ هویت با `is`. | `not copies` با پیام `X symbols are re-bound copies…` | ضد-wrap: اگر فاساد تابعی را دورش decorator/patch بپیچد، هویت آبجکت عوض می‌شود و تست قرمز می‌شود (قرارداد «no copies, no wrappers, no drift» خط ۸–۹ docstring). |

### ۵.۳) `test_the_surface_count_is_frozen_against_silent_shrinkage()` — خط ۸۹–۹۲

| نام | سناریو | گام‌ها | assertهای کلیدی | چه قراردادی قفل می‌شود |
|---|---|---|---|---|
| `test_the_surface_count_is_frozen_against_silent_shrinkage` | سطح باید در `vars(bp)` هم واقعاً حاضر باشد نه فقط hasattr-پذیر | ۱) `exported = {n for n in vars(bp) if not n.startswith("__")}`. ۲) `lost = set(REQUIRED) - exported`. | `not lost` با پیام `surface shrank; lost: …` | نمادها باید attribute واقعی ماژول باشند (نه hasattr دینامیک مثل `__getattr__`)؛ حذف بی‌صدا ناممکن. |

### ۵.۴) `test_store_roundtrip_budget_and_quota_wall(tmp_path)` — خط ۹۹–۱۳۱

| نام | سناریو | گام‌ها | assertهای کلیدی | چه قراردادی قفل می‌شود |
|---|---|---|---|---|
| `test_store_roundtrip_budget_and_quota_wall` | یک پاس کامل ledger + Budget + کلاسی‌فایر کوتا فقط از `bp.` | ۱) `blank_blueprint` → `save_blueprint(path)` → `load_blueprint(path)`؛ `progress.completed == []` (۱۰۱–۱۰۴). ۲) `mark_done("class:Post")` + `mark_failed("class:Comment", "bad JSON", transient=False)`؛ `attempts_on == 1`، `is_done`، `exhausted_units == {}` (۱۰۶–۱۱۱). ۳) شکست دوم (transient=False) → `exhausted_units == {"class:Comment": "bad JSON again"}` (۱۱۲–۱۱۳). ۴) `clear_attempts(loaded) == 1` و exhausted خالی (۱۱۴–۱۱۶). ۵) ذخیره/بارگذاری دوباره؛ `completed == ["class:Post"]` (۱۱۷–۱۱۸). ۶) `Budget()`: `take() and total == 1`، `refund(1)` → `total == 0` (۱۲۰–۱۲۳). ۷) `QUOTA_WALL` بار `hit_quota` → `walled`؛ `clear_quota` → `not walled` (۱۲۴–۱۲۸). ۸) `_is_quota_error` مثبت برای 429 و منفی برای JSON (۱۳۰–۱۳۱). | هشت گرهٔ assert بالا (با مقایسهٔ دقیق dict/لیست) | قرارداد ledger (completed/failed/attempts/exhausted و بازگرداندن count در `clear_attempts`، blueprint_store.py:181)، قرارداد Budget (`take/refund/total/walled/clear_quota`) و قرارداد رشته‌ای `_QUOTA_MARKS` («HTTP 429» بله، «not valid JSON» خیر). |

### ۵.۵) `test_the_unit_driver_runs_checkpoints_and_stops_through_the_facade(tmp_path)` — خط ۱۳۴–۱۸۹

| نام | سناریو | گام‌ها | assertهای کلیدی | چه قراردادی قفل می‌شود |
|---|---|---|---|---|
| `test_the_unit_driver_runs_checkpoints_and_stops_through_the_facade` | درایور `_run_units` فقط از فاساد: اجرای موفق + checkpoint + رزومه + قرارداد stop وسط موج | **پاسه ۱ (۱۳۶–۱۵۱):** ۴ واحد `("m{i}", i)`؛ worker ثبت‌کننده؛ `_run_units(...)` با `bp.Budget()` و apply واقعی (`applied.append`). Assert: `done == 4`، `sorted(calls) == [0..3]`، checkpoint روی دیسک همهٔ ۴ (کامنت ۱۴۹: «ترتیبِ اتمام مال pool است، مجموعه مال ما»). **پاسه ۲ (۱۵۳–۱۵۶):** رزومه روی دادهٔ بارگذاری‌شده → `again == 0` (هیچ واحدِ checkpoint-شده دوباره اجرا نمی‌شود). **پاسه ۳ (۱۵۸–۱۸۹):** ۶ واحد، `blocking_worker` که روی `threading.Event` (timeout 5s) قفل می‌شود؛ در نخی جدا `_run_units(..., should_stop=lambda: stop["on"])`؛ حلقهٔ اصلی تا رسیدن ۳ کال به worker صبر می‌کند (deadline 5s)، بعد `stop["on"]=True`، `gate.set()`، `join(timeout=10)`. | ① `not th.is_alive()` («the stage hung after the stop»). ② `box["done"] == 3`. ③ `sorted(calls) == [0, 1, 2]` — فقط payloadهای موج اول. ④ `not is_done(fresh, "m3")` («a queued unit ran after the stop»). ⑤ `attempts_on(fresh, "m3") == 0`. | قرارداد stop سه‌لایهٔ درایور (blueprint_units.py:203–246: گارد قبل از submit، cancel با refund، واحدِ در-flight بی‌ردپا) + checkpoint-برای-هر-واحد + idempotency رزومه؛ اشارهٔ صریح به هم‌رقابتی با `test_stop_signal` (کامنت خط ۱۶۰). |

### ۵.۶) `test_validate_and_report_over_the_reference_rom()` — خط ۱۹۲–۲۰۳

| نام | سناریو | گام‌ها | assertهای کلیدی | چه قراردادی قفل می‌شود |
|---|---|---|---|---|
| `test_validate_and_report_over_the_reference_rom` | validate + `blueprint_report` روی dataی که «باید همیشه سالم باشد» (reference ROM) | ۱) `data = reference_rom.blueprint()`. ۲) `validation = bp.validate(data)`؛ `bp.errors_of(validation)`. ۳) `report = bp.blueprint_report(data)`. | ① `validation["status"] == "ok"`. ② `errors_of(validation) == []`. ③ `report["classes"] == len(bp.classes_of(data))` (سازگاری درونی گزارش با کوئری store). ④ `report["errors"] == 0`. ⑤ `report["status"] == "ok"`. ⑥ `report["modules"] == len(modules)` از `data["architecture"]` (خط ۲۰۲–۲۰۳ با گارد `or []`). | قرارداد validate روی دادهٔ مرجع (کانال: blueprint_validate → فاساد) و هم‌خوانی فیلدهای گزارش با store — همان جفتی که در project-map/tests/test_blueprint_quick.py:128/502 هم مستقل قفل شده. |

### ۵.۷) `test_the_prompt_kit_is_reachable_and_pure()` — خط ۲۰۶–۲۱۴

| نام | سناریو | گام‌ها | assertهای کلیدی | چه قراردادی قفل می‌شود |
|---|---|---|---|---|
| `test_the_prompt_kit_is_reachable_and_pure` | کیت prompt (`_architecture_block`, `_proposal_digest`) از فاساد قابل‌دسترس و خالص | ۱) `block = bp._architecture_block(reference_rom.blueprint())`. ۲) `digest = bp._proposal_digest({"project_proposal": {"overview": [{"id": "ov1", "answer": "a tiny blog engine"}]}})`. | ① `isinstance(block, str) and block.strip()` (غیروفارغ). ② `"ov1" in digest and "a tiny blog engine" in digest` (بازتاب id و متن پاسخ در digest). | re-export کیت prompt از blueprint_stages بدون wrap (در پیوند با تست ۵.۲) و رفتار خالصش (بدون کال/IO) برای دو نماد private. |

## ۶) پوشش ترتیبی فایل

| خطوط | چه چیزی هست | چرا لازم است |
|---|---|---|
| ۱–۱۷ | docstring ماژول | دو گارانتی Surface/Behavior + عدد ۱۲۰ + سناریوی قرمز-شدن |
| ۱۹–۲۷ | importها | threading/time/pytest + ۵ ماژول engine |
| ۲۹–۶۳ | ۶ لیست یخ‌زدهٔ سطح | تقسیم ۱۲۰ نام بین ۴ خانه + مالک فاساد + passthrough |
| ۶۵–۶۹ | `HOME` و `REQUIRED` | نگاشت هویت و فهرست الزامی |
| ۷۲–۹۲ | بخش Surface (۳ تست) | hasattr / هویت `is` / vars |
| ۹۵–۹۷ | کامنت بخش Behavior | — |
| ۹۹–۱۳۱ | تست store/Budget/quota | قرارداد ledger و پول |
| ۱۳۴–۱۸۹ | تست درایور + stop | قرارداد checkpoint/رزومه/stop |
| ۱۹۲–۲۰۳ | تست validate/report | سلامت مرجع + سازگاری گزارش |
| ۲۰۶–۲۱۴ | تست prompt-kit | دسترس‌پذیری و خلوص دو نماد private |

## ۷) بازبینی سخت‌گیرانه

1. **خط ۷۷ — `hasattr` روی چیزی غیر از dict ماژول:** `hasattr(bp, n)` برای نمادهایی که فاساد ممکن است دینامیک بدهد (مثلاً `__getattr__` ماژول-سطح) هم سبز می‌شود؛ تست ۵.۳ (`vars(bp)`) این شکاف را برای `REQUIRED` کامل می‌کند — پس ترکیب ۵.۱+۵.۳ پوشش کامل است، ولی هرکدام به‌تنهایی ناقص. (طراحی دو-لایه عمدی به‌نظر می‌رسد؛ خطر فقط اگر یکی حذف شود.)

2. **خط ۶۹ — `REQUIRED = sorted(HOME) + _FACADE_OWN + _PASSTHROUGH` شامل `_STAGES`-های سری private:** هر تغییر نام داخلی در ۴ ماژول خانه (مثلاً تغییر `_apply_api`) این فایل را قرمز می‌کند حتی اگر هیچ مصرف‌کنندهٔ بیرونی آن را استفاده نکند — قفلِ سطحِ «غیرعمومی» هم دارد. این عمداً سخت‌گیرانه است (کامنت فاساد: «it IS the contract»، blueprint_engine.py:50) ولی هزینهٔ رفرکتورهای آیندهٔ داخلی را بالا می‌برد؛ مستندسازی تصمیم، نه باگ.

3. **خط ۱۸۰–۱۸۱ — حلقهٔ انتظار تا ۳ کال:** اگر pool هرگز به ۳ نرسد (مثلاً worker قبل از ثبت کال سوم در گارد `stopped` بگیرد، تغییر آیندهٔ درایور)، حلقه با اتمام deadline رها می‌شود و تست به‌جای fail روشن، در `box["done"] == 3` (خط ۱۸۶) می‌میرد با پیام نامربوط؛ هشدار صریحی برای «نبودن ۳ کال» وجود ندارد.

4. **خط ۱۶۹ — `gate.wait(timeout=5)`:** اگر نخی اصلی دیر برسد و worker بعد از timeout از گره آزاد شود، ترتیب «۳ کال اول متوقف‌شده» می‌لغزد (workerهای ۴+ شاید زودتر از stop اجرا شوند)؛ timeoutها (5s/5s/10s) در CI کند هم ریسک flaky-ظریف دارند. ملاحظهٔ همسایگی با `test_stop_signal` (کامنت خط ۱۶۰) دو جا نگهداری می‌شود.

5. **خط ۲۱۰–۲۱۴ — digest فقط دو رشته را می‌سنجد:** `_proposal_digest` ممکن است ساختار را رندر کند و تست از قالب (ترتیب، جداکننده) بی‌خبر بماند؛ برای «قفل» کافی است ولی قرارداد قالب را نگه نمی‌دارد («نامشخص» که قالب در جای دیگری قفل شده باشد).

## ۸) اتصال‌ها

**چه کسانی این فایل را مصرف می‌کنند:** فقط runner pytest. ارجاع متنی: `project-map/docs/TASKS.md.md` (T7.1، PR #55)، docstring فاساد `blueprint_engine.py:40–51` (همان دو گارانتی)، `project-map/src/lazarus/engine/blueprint_store.py.md` و `blueprint_validate.py.md` (بخش اتصال‌ها). هم‌زمانی هدفی با `tests/test_stop_signal` (نام‌برده در کامنت خط ۱۶۰).

**این فایل چه چیزهایی را مصرف می‌کند (Grep در src/):**
- `blueprint_engine.py:50–89` — بلاک re-export فاساد (موضوع تست‌های Surface)؛ `:96/:105/:135/:151/:159/:168` — ۶ نماد `_FACADE_OWN`
- `blueprint_store.py:71/:110/:116–170/:181/:205–270/:44` — ledger، `clear_attempts`، `Budget`، `QUOTA_WALL`
- `blueprint_units.py:157` — `_run_units` (قرارداد stop در ۲۰۳–۲۴۶)
- `blueprint_stages.py` — `_architecture_block`، `_proposal_digest` (کیت prompt)
- `blueprint_validate.py` — `validate`/`errors_of`/`repair`(فهرست‌شده در `_VALIDATE`؛ فقط `validate/errors_of` در Behavior صدا زده می‌شود)
- `reference_rom.py` — `blueprint()` (منبع دادهٔ هر دو تست ۵.۶ و ۵.۷)

**جهت برعکس (src → این فایل):** صفر.
