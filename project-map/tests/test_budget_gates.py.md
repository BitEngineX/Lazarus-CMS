# مستند کامل فایل `tests/test_budget_gates.py`

> تولیدشده در بازبینی عمیق ۴-عاملی LAZARUS · commit 00c699e · tag v5.13.3 · 2026-10-16

## ۱) شناسنامه

| ویژگی | مقدار |
|---|---|
| مسیر نسبی | `tests/test_budget_gates.py` |
| تعداد خطوط واقعی | ۱۷۸ خط (`wc -l`) / آخرین سطر ۱۷۸ |
| حجم | ۷۸۷۰ بایت (`stat -c %s`) |
| نوع فایل | Python — ماژول pytest (تست) |
| جایگاه در پکیج | ریشهٔ `tests/`؛ تست گیت‌های بودجه/تلاش در فاساد `blueprint_engine` (T7.1) و درایور `blueprint_units` |
| نقش یک‌خطی | قفل دو رفع‌باگ T3.1 و T3.2 (Issue #15): «دیوار کوتا فقط کال‌های واقعاً انجام‌شده را صورتحساب می‌کند» و «stageهای تک‌واحدی context/architecture هم از گیت MAX_UNIT_ATTEMPTS عبور می‌کنند». |

## ۲) جایگاه در معماری

موضوع تست دقیقاً مرز «حسابداری واقعی» و «کارگران قلابی» است (جملهٔ پایانی docstring خط ۱۴: «All offline; the workers are fakes, the accounting is real»): `bp._run_units` (منطقش در `blueprint_units.py:157–317`) با `ThreadPoolExecutor` واقعی، `Budget` واقعی (`blueprint_store.py:205–270`: `take/refund/hit_quota/clear_quota/walled/exhausted`) و ledger واقعی (`mark_done/mark_failed/attempts_on/exhausted_units` در `blueprint_store.py:116–170`) اجرا می‌شود؛ فقط `worker` تزریقی قلابی است. برای T3.2، مسیر کامل `build_blueprint` (blueprint_engine.py:168) با checkpoint واقعی روی دیسک (`save_blueprint` به tmp_path) و monkeypatch روی `build_context`/`build_architecture` (تعریف‌شده در blueprint_stages، re-export از blueprint_engine.py:84–85) آزموده می‌شود — یعنی گیت‌های blueprint_engine.py:251 و :290 و مسیر رزومه (`load_blueprint` از دیسک) هم پوشش می‌گیرند. صدا زننده: فقط runner pytest. مالکیت: **دو قرارداد پولی-حسی برای کاربر** — `progress.calls_used` باید معنای «کال‌های پرداخت‌شدهٔ واقعی» داشته باشد و رزومه هرگز نباید prompt بی‌پاسخ را دوباره بخرد.

## ۳) وابستگی‌ها

| واردشده | از کجا | دقیقاً برای چه |
|---|---|---|
| `time` | stdlib | خط ۴۷/۷۹: `time.sleep(0.02)` — تأخیر چندمیلی‌ثانیه‌ای برای بازسازی ترتیب واقعی دیوار |
| `pytest` | pytest | فقط برای fixtureهای بومی `monkeypatch`/`tmp_path` (بدون mark) |
| `lazarus.engine.blueprint_engine as bp` | src | خط ۲۰: فاساد T7.1 — `blank_blueprint, Budget, AIError, _run_units, is_done, attempts_on, QUOTA_WALL, MAX_WORKERS, MAX_UNIT_ATTEMPTS, mark_failed, mark_done, exhausted_units, save_blueprint, build_blueprint, build_context, build_architecture` |
| `lazarus.engine.blueprint_units` | src | خط ۲۱ (با کامنت «T7.1: patch where the name is read») — هدف `monkeypatch.setattr(blueprint_units, "MAX_WORKERS", 1)` چون `_run_units` نام را از ماژول تعریف می‌خواند |

## ۴) ثابت‌ها و متغیرهای سطح ماژول

| نام | نوع | مقدار/پیش‌فرض | نقش و اثر |
|---|---|---|---|
| (متغیر سطح ماژول) | — | — | وجود ندارد. ثابت‌های مؤثر در src که تست به آن‌ها تکیه می‌کند: `QUOTA_WALL = int(env LAZARUS_BP_QUOTA_WALL, "3")` (blueprint_store.py:44) و `MAX_UNIT_ATTEMPTS = int(env LAZARUS_BP_UNIT_ATTEMPTS, "2")` (blueprint_store.py:37) و `MAX_WORKERS = int(env LAZARUS_BP_WORKERS, "3")` (blueprint_units.py:31). |

## ۵) کلاس‌ها و توابع

### ۵.۱) helper `_design(count)` — خط ۲۴–۲۶
- **ورودی:** `count` (int).
- **خروجی:** تاپل `(data, units)` — `bp.blank_blueprint()` (ledger خام، blueprint_store.py:71) و لیست `(key, payload)` با قالب `("inventory:m{i}", "m{i}")` برای `i` در `range(count)` (نام‌ها m0..m(count-1)).
- **نقش:** ساخت سناریوهای ۲۰تایی/۵تاییِ یکنواخت برای هر دو تست T3.1.

### ۵.۲) `test_the_quota_wall_bills_only_calls_that_happened(monkeypatch, tmp_path)` — خط ۳۴–۶۸ (بخش T3.1)

| نام | سناریو | گام‌ها | assertهای کلیدی | چه قراردادی قفل می‌شود |
|---|---|---|---|---|
| `test_the_quota_wall_bills_only_calls_that_happened` | ۲۰ واحد در صف؛ ۶ کال اول پاس می‌شود، کال‌های بعدی با `AIError("HTTP 429: rate limit exceeded")` رد می‌شوند؛ پس از ۳ ردّ پشت‌سرهم (`QUOTA_WALL`) دیوار بالا می‌آید و بقیهٔ صف skip می‌شوند | ۱) `MAX_WORKERS` در ماژول `blueprint_units` به ۱ patch می‌شود (خط ۳۸) تا موج‌بندی قطعی شود. ۲) `_design(20)`. ۳) `worker` قلابی (خط ۴۳–۵۲): `sleep(0.02)` (کامنت خط ۴۴–۴۶: بدون تأخیر worker از دیوارِ نخی-اصلی جلوتر می‌رود و کل صف را می‌خورد)، ثبت payload در `calls`، تا ۶ بار `{"ok": True}`، بعد 429. ۴) `budget = bp.Budget()` (بدون سقف). ۵) `bp._run_units(data, units, worker, lambda d, p, r: None, budget, str(tmp_path/"bp.json"), None)` — مسیر واقعی شامل `budget.take()` در submit، `BudgetSkipped`، `refund`، `hit_quota`، `mark_failed(transient=True)`. | ① `budget.walled` (خط ۵۸ — سه 429 متوالی → `quota_hits>=3`، blueprint_store.py:264–266). ② دقیقاً ۶ واحد done (خط ۵۹). ③ `len(calls) <= 6 + bp.QUOTA_WALL + bp.MAX_WORKERS` (خط ۶۳ — سقف overshoot؛ کامنت ۶۰–۶۲: حداکثر یک کال اضافه در flight). ④ `budget.total == len(calls)` (خط ۶۴–۶۶ — **صورتحساب دقیقاً = کال‌های واقعی**؛ پیام خطا `billed X calls for Y real attempts`). ⑤ `attempts_on(...) == 0` برای هر ۲۰ واحد (خط ۶۷–۶۸ — skip کوتا `transient=True` است و شمارندهٔ تلاش را نمی‌سوزاند؛ blueprint_store.py:142). | T3.1 کامل: charge-at-submit + refund-on-skip (`blueprint_units.py:226/256–264`) ⇒ `calls_used` فقط کال‌های رخ‌داده؛ علامت‌گذاری done مستقیم توسط درایور (blueprint_units.py:295) حتی با `apply_result` بی‌اثر. |

### ۵.۳) `test_a_refunded_skip_is_retried_as_new_on_the_next_run(monkeypatch, tmp_path)` — خط ۷۱–۹۸ (بخش T3.1)

| نام | سناریو | گام‌ها | assertهای کلیدی | چه قراردادی قفل می‌شود |
|---|---|---|---|---|
| `test_a_refunded_skip_is_retried_as_new_on_the_next_run` | واحدِ skip‌شدهٔ دیوار نه done است نه failed-قطعی؛ ران دوم (بعد از reset کوتا) باید عیناً مثل نو دوباره تلاش کند | ۱) `MAX_WORKERS=1`؛ `_design(5)`. ۲) worker قلابی: فقط ۱ کال سرو می‌کند (خط ۷۶–۸۳). ۳) ران اول با `Budget()` و همان `_run_units`. ۴) فهرست `skipped` از واحدهای not-done. ۵) ران دوم: `budget2 = bp.Budget()` و worker حافظه‌دار `lambda p: retried.append(p) or {"ok": True}` (خط ۹۵ — ثبت و موفقیت). | ① `budget.walled` ران اول (خط ۸۸). ② `skipped` غیروفارغ (خط ۹۱). ③ `sorted(retried) == sorted(skipped)` (خط ۹۸ — پیام `the retry replayed finished work` اگر کاری که تمام شده تکرار شود). | قرارداد «skip = نه done نه written-off»: برگرداندن charge و `mark_failed(transient=True)` باید واحد را دقیقاً به صف رزومه برگرداند (blueprint_units.py:257–264) — هیچ واحدِ done دوباره خریده نمی‌شود (`is_done` گارد خط ۱۸۸). |

### ۵.۴) helper `_exhaust(data, unit, times)` — خط ۱۰۶–۱۰۸
- **منطق:** `times` بار `bp.mark_failed(data, unit, f"bad prompt: {unit}", transient=False)` — یعنی **شمارندهٔ attempts واقعاً بالا می‌رود** (برخلاف transient؛ blueprint_store.py:142). فقط برای بخش T3.2.

### ۵.۵) `test_the_context_stage_stops_retrying_a_hopeless_prompt(monkeypatch, tmp_path)` — خط ۱۱۱–۱۳۳ (بخش T3.2)

| نام | سناریو | گام‌ها | assertهای کلیدی | چه قراردادی قفل می‌شود |
|---|---|---|---|---|
| `test_the_context_stage_stops_retrying_a_hopeless_prompt` | بازپخش پروب: context دوبار (cap=2؛ پروب سه‌بار دیده بود) مردوده؛ رزومه باید **هیچ کالی** نزند | ۱) `data = blank_blueprint()`؛ `_exhaust(data, "context", MAX_UNIT_ATTEMPTS + 1)` (خط ۱۱۵–۱۱۶ — یک بار بیشتر از cap). ۲) `boom(proposal)` → `AssertionError("the context call ran past the attempts cap")` و `monkeypatch.setattr(bp, "build_context", boom)` (خط ۱۱۸–۱۲۱). ۳) `bp.save_blueprint(data, tmp_path/"bp.json")` (خط ۱۲۴ — کامنت ۱۲۳: «گیت checkpoint را از دیسک می‌خواند، عیناً مثل رزومه»). ۴) `out = bp.build_blueprint({}, path=..., progress=msgs.append)`. | ① `not out.get("design_context")` (خط ۱۳۰ — قالب خام untouched). ② `not bp.is_done(out, "context")` (خط ۱۳۱). ③ `bp.exhausted_units(out).get("context") == "bad prompt: context"` (خط ۱۳۲ — واحدِ written-off با دلیلش گزارش می‌شود). ④ `any("keeps failing" in m for m in msgs)` (خط ۱۳۳ — پیام دقیق گیت blueprint_engine.py:251–254). | T3.2 برای stage 1: گیت `attempts_on >= MAX_UNIT_ATTEMPTS` قبل از هر `budget.take()` (blueprint_engine.py:251) و ثبت در `exhausted_units`؛ session دیگر «کمبود کوتا» را با «prompt بی‌جواب» اشتباه نمی‌گیرد. |

### ۵.۶) `test_the_architecture_stage_stops_retrying_a_hopeless_prompt(monkeypatch, tmp_path)` — خط ۱۳۶–۱۵۷ (بخش T3.2)

| نام | سناریو | گام‌ها | assertهای کلیدی | چه قراردادی قفل می‌شود |
|---|---|---|---|---|
| `test_the_architecture_stage_stops_retrying_a_hopeless_prompt` | همان گیت یک stage بعدتر: context سالم، architecture امید-قطع‌شده | ۱) `blank_blueprint` + `data["design_context"] = {"project_name": "X", "actors": [], "capabilities": []}` (خط ۱۴۱–۱۴۲). ۲) `mark_done(data, "context")` (خط ۱۴۳) + `_exhaust(data, "architecture", MAX_UNIT_ATTEMPTS)` (خط ۱۴۴). ۳) `boom(d)` روی `bp.build_architecture` (خط ۱۴۶–۱۴۹). ۴) `save_blueprint` + `build_blueprint({}, path=..., progress=msgs.append)`. | ① `not bp.is_done(out, "architecture")` (خط ۱۵۵). ② `exhausted_units(out).get("architecture") == "bad prompt: architecture"` (خط ۱۵۶). ③ `any("keeps failing" in m ...)` (خط ۱۵۷ — گیت blueprint_engine.py:290–294). | T3.2 برای stage 2: معماریِ مردود در هر رزومه دوباره خریداری نمی‌شود و در گزارش «keeps failing» می‌نشیند. |

### ۵.۷) `test_a_unit_below_the_cap_still_gets_its_call(monkeypatch, tmp_path)` — خط ۱۶۰–۱۷۸ (بخش T3.2)

| نام | سناریو | گام‌ها | assertهای کلیدی | چه قراردادی قفل می‌شود |
|---|---|---|---|---|
| `test_a_unit_below_the_cap_still_gets_its_call` | گیت نباید over-correct کند: شکست transient شمارنده را صفر نگه می‌دارد و یک شکست non-transient هنوز یک تلاش دیگر می‌گیرد | ۱) `mark_failed(data, "context", "a blip", transient=True)` (خط ۱۶۴). ۲) `_exhaust(data, "context", 1)` → attempts=1 < cap=2 (خط ۱۶۵). ۳) `fake_context` موفق به `bp.build_context` (خط ۱۶۷–۱۷۳) و `build_architecture` قلابی `{"layers": [], "modules": []}` (خط ۱۷۴–۱۷۵). ۴) `build_blueprint({}, path=...)` بدون progress. | `called == [1]` (خط ۱۷۸ — پیام `the gate swallowed a unit that still had attempts`) | قرارداد ضد-زیاده: گیت فقط در `>= MAX_UNIT_ATTEMPTS` می‌بندد؛ transient هرگز attempts نمی‌سازد و واحدِ زیر cap دقیقاً یک کال می‌گیرد. |

## ۶) پوشش ترتیبی فایل

| خطوط | چه چیزی هست | چرا لازم است |
|---|---|---|
| ۱–۱۵ | docstring ماژول | پروب‌های zone-2 (۶ billed به‌جای 20 / attempts=3 با cap=2 در رزومه‌ها) و جملهٔ کلیدی «workers are fakes, the accounting is real» |
| ۱۶–۲۱ | importها | time/pytest/فاساد bp + patch-target blueprint_units |
| ۲۳–۲۶ | helper `_design` | سناریوی یکنواخت n واحد |
| ۲۷–۳۱ | سطر خالی + هدر کامنت T3.1 | بخش‌بندی |
| ۳۴–۶۸ | تست دیوار-صورتحساب | هستهٔ T3.1 (charge/refund/walled/attempts صفر) |
| ۷۱–۹۸ | تست retry-چون-نو | ادامهٔ T3.1 (idempotency رزومه) |
| ۱۰۰–۱۰۴ | هدر کامنت T3.2 | بخش‌بندی |
| ۱۰۶–۱۰۸ | helper `_exhaust` | پرکردن واقعی شمارندهٔ attempts |
| ۱۱۱–۱۳۳ | تست context-cap | T3.2 stage 1 با checkpoint روی دیسک |
| ۱۳۶–۱۵۷ | تست architecture-cap | T3.2 stage 2 |
| ۱۶۰–۱۷۸ | تست زیر-cap | گارد ضد-overcorrect |

## ۷) بازبینی سخت‌گیرانه

1. **خط ۶۳ — سقف overshoot با ثابتِ patch-نشده حساب می‌شود:** تست `blueprint_units.MAX_WORKERS` را ۱ می‌کند ولی سقف را `6 + bp.QUOTA_WALL + bp.MAX_WORKERS` می‌گیرد؛ `bp.MAX_WORKERS` آبجکتِ عددی re-export شدهٔ فاساد است که هنگام import بسته شده (blueprint_engine.py:78) و بعد از monkeypatch همچنان ۳ می‌ماند. پس مرز واقعی overshoot (۱ worker) سخت‌گیرانه‌تر از مرز assert است (۳) — تست هرگز قرمز نمی‌شود اگر درایور روزی یک کالِ اضافه‌تر در flight بفرستد. یک تورفتگی قراردادیِ کم-چرب ولی واقعی.

2. **خط ۵۵–۵۶ و ۸۶–۸۷ — `apply_result` عمداً no-op و `should_stop=None` به‌صورت positional:** `None` در آرگومان هفتم جای `progress` می‌نشیند (امضای blueprint_units.py:157–168)؛ درست، ولی شکننده در برابر جابه‌جایی پارامترهای future (یعنی هر تغییر ترتیب امضا، این دو تست را بی‌سروصدا تغییر-معنا می‌کند). استفاده از kwarg این ریسک را صفر می‌کرد.

3. **خط ۵۹ — تکیه بر رانش ThreadPool بدون همگام‌سازی صریح:** ۶ success از ۲۰ به این بسته است که worker پس از served=0 با 429 بلافاصله دیوار را در نخی اصلی بالا ببرد (`hit_quota` از as_completed)؛ با `MAX_WORKERS=1` و `sleep(0.02)` قطعی در عمل، ولی اگر worker بسیار سریع‌تر از پاس‌های موفق باشد ترتیبِ «۶ موفق قبل از ۳ ردّ متوالی» دیگر تضمین نمی‌شود (کامنت خط ۴۴–۴۶ خودش این ریسک را توضیح می‌دهد و راه‌حل را بسته — پس فقط ریسک باقی‌مانده: تغییر در `QUOTA_WALL` به مقدار بزرگ‌تر می‌تواند served=6 کافی نباشد و تست قرمز شود).

4. **خط ۱۲۵ و ۱۵۲ — `build_blueprint` با `resume` پیش‌فرض True و بدون `only`:** مسیر stageهای بعدی (method/table/ui/...) با architecture قلابی `{"layers": [], "modules": []}` اجرا نمی‌شود چون `modules` خالی → «no architecture yet - stopping here» (blueprint_engine.py:310–313). این یعنی تست‌های T3.2 عمداً کوتاه می‌میرند — اما وابسته‌اند به شکل دقیق dict قلابی؛ اگر `fake_context` در تست ۵.۷ روزی کلید `project_name` را ندهد، `say(f'{context["project_name"]}...')` در خط ۲۶۳ engine KeyError می‌دهد (تست ۵.۷ از همین شکل استفاده می‌کند و سالم است — فقط نقطهٔ شکننده).

5. **عدم پوشش مسیر `--retry-failed`:** پیام‌های گیت (blueprint_engine.py:253 و :293) وعدهٔ «--retry-failed to force another try» می‌دهند و `_run_units` پارامتر `retry_failed` دارد؛ هیچ تستی در این فایل رفتار force-retry را قفل نمی‌کند (شاید جای دیگر؛ در این فایل «نامشخص»). یعنی نصف قولِ رفع‌باگ T3.2 («still clears the counter»، کامنت blueprint_engine.py:249–250) اینجا بی‌گارد است.

## ۸) اتصال‌ها

**چه کسانی این فایل را مصرف می‌کنند:** فقط runner pytest. ارجاع متنی: `prompts/agent-B.md` (T3.1/T3.2)، `project-map/docs/TASKS.md.md:188` (تسک‌های T3.1/T3.2 با Issue #15)، `docs/reviews/zone-2-crosscheck.md` (پروب‌های مبنا). بدون import متقابل با تست‌های دیگر.

**این فایل چه چیزهایی را مصرف می‌کند (Grep در src/):**
- `blueprint_units.py:31` — `MAX_WORKERS` (patch-site خط ۳۸/۷۴ تست)؛ `:157` — `_run_units` (امضا و منطق ۱۸۶–۳۰۹: گیت ۱۹۰، walled-guard ۲۰۹، take ۲۲۶، refund ۲۳۵/۲۴۶/۲۵۴/۲۶۰، mark_failed ۲۶۲/۲۷۶/۲۷۹، mark_done ۲۹۵، save ۲۹۷)
- `blueprint_store.py:37` — `MAX_UNIT_ATTEMPTS=2`؛ `:44` — `QUOTA_WALL=3`؛ `:71` `blank_blueprint`؛ `:110` `save_blueprint`؛ `:116/:121/:128/:148/:161` — `is_done/mark_done/mark_failed/attempts_on/exhausted_units`؛ `:205–270` — `Budget` (take/refund/hit_quota/clear_quota/walled/exhausted)
- `blueprint_engine.py:84–85` — `build_context`/`build_architecture` (monkeypatch-sites خط ۱۲۱/۱۴۹/۱۷۳–۱۷۵ تست)؛ `:168` — `build_blueprint` (گیت‌های ۲۵۱–۲۵۴ و ۲۹۰–۲۹۴، پیام‌های «keeps failing»)؛ `:72` — re-export `Budget`/`QUOTA_WALL`/... که تست از سطح فاساد می‌خواند.

**جهت برعکس (src → این فایل):** صفر — این قراردادها فقط از بیرون (تست) قفل می‌شوند.
