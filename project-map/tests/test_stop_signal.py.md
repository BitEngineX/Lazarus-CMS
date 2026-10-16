# مستند کامل فایل `tests/test_stop_signal.py`

> تولیدشده در بازبینی عمیق ۴-عاملی LAZARUS · commit 00c699e · tag v5.13.3 · 2026-10-16

## ۱) شناسنامه

| ویژگی | مقدار |
|---|---|
| مسیر | `tests/test_stop_signal.py` |
| حجم | ۳۹۳ خط / ۱۶٬۲۳۱ بایت (wc -l و stat در commit 00c699e) |
| نوع | ماژول تست pytest رگرسیونی (آفلاین؛ «Every test here runs at zero API calls» — خط ۱۵) |
| جایگاه در پکیج | `tests/` — قفل end-to-end قرارداد سیگنال توقف (فاز T1.1، Issue #7) |
| نقش یک‌خطی | اثبات اینکه `job.stopping` به‌صورت `should_stop` زنده به موتورها می‌رسد، هیچ واحدی بعد از توقف شروع نمی‌شود، واحدهای صف‌شده با refund حذف می‌شوند، چک‌پوینت‌ها می‌مانند و session روی گیتِ ادامه می‌نشیند |

docstring فایل (۱–۱۶) کالبدشکافیِ پیش از فیکس را روایت می‌کند: «`job.stopping` was polled only by the executor and the toolchain: the two most expensive phases — proposal and blueprint — ran to the very end and were then labelled "stopped" (the C1 probe: flag set, 30/30 units ran)». یعنی در پرچم توقف، ۳۰/۳۰ واحد اجرا شده بود و فقط برچسب «stopped» می‌خورد.

## ۲) جایگاه در معماری

این فایل سه لایهٔ زنجیرهٔ توقف را از پایین به بالا قفل می‌کند: (۱) هستهٔ موتور `blueprint_units._run_units` — polling قبل از submit هر واحد، cancel sweep صف، و refund شارژها (src: blueprint_units.py:157–316)؛ (۲) موتور پراپوزال `fill_all`/`build_proposal`/`apply_change` — توقف در مرز گام‌ها و «هیچ‌وقت نصفِ سند ذخیره نشود» (proposal_engine.py:535–600/958–1031/1231–1388)؛ (۳) session — سیم‌کشی واقعی `should_stop=lambda: job.stopping` (session.py:563/583/596/704/713)، اتمام job به `STOPPED` (jobs.py:290) و فرود روی گیتِ درست (PROPOSAL_REVIEW یا IDLE). صدا زنندهٔ فایل فقط runner pytest است (`ci.yml` گام `pytest -q`)؛ هیچ importکننده‌ای ندارد. تست‌های لایهٔ ۱–۲ مستقیماً توابع موتور را با worker/apply ساختگی صدا می‌زنند و تست‌های لایهٔ ۳ با `Session` واقعی + registry خصوصی و استاب‌های موتور کار می‌کنند. مالکیتش «قرارداد توقفِ نرم» است: thread کشته نمی‌شود؛ توقف در نقطهٔ امن، باصرفهٔ صادقانه و با مسیر ادامه.

## ۳) وابستگی‌ها

| واردشده | از کجا | دقیقاً برای چه |
|---|---|---|
| `threading` (خط ۱۷) | stdlib | `Event` (۷۲، ۱۱۸، ۱۵۷؟، ۲۹۰، ۳۳۰، ۳۷۰)، `Thread` (۸۶، ۱۳۰) — همگام‌سازی workerهای ساختگی با ترد اصلی |
| `time` (خط ۱۸) | stdlib | `time.time()` در deadline و `time.sleep` در حلقه‌های انتظار (۴۶–۵۰، ۹۲–۹۴) |
| `pytest` (خط ۲۰) | pytest | `@pytest.fixture` (۳۵، ۴۰) و `monkeypatch` |
| `bp` (خط ۲۲: `from lazarus.engine import blueprint_engine as bp`) | `src/lazarus/engine/blueprint_engine.py` (فاسادِ بازصادرات) | `blank_blueprint`/`Budget`/`is_done`/`attempts_on` از blueprint_store (src: 70–76) و `_run_units`/`remaining_units`/`build_blueprint` از blueprint_units/blueprint_engine (src: 77–80، 135، 168) |
| `blueprint_units` (خط ۲۳، «T7.1: patch where the name is read») | `src/lazarus/engine/blueprint_units.py` | پچ `MAX_WORKERS` (۲ نمونه: ۷۰، ۱۱۶، ۱۵۵) — چون `_run_units` نام را در همان ماژول در `ThreadPoolExecutor(max_workers=MAX_WORKERS)` می‌خواند (src: 221)، پچ باید آنجا بنشیند نه روی فاساد |
| `pe` (خط ۲۴: `from lazarus.engine import proposal_engine as pe`) | `src/lazarus/engine/proposal_engine.py` | استاب/فراخوانی: `fill_all`/`_fill_section`/`build_brief`/`build_proposal`/`save_proposal`/`run_gates`/`audit`/`apply_change`/`ask_json`/`item_by_id`/`_repair_one` |
| `jobs, projects, session as S` (خط ۲۵) | `src/lazarus/modules/` | `jobs.Registry/RUNNING/STOPPED`، `projects.get/set_current`، `S.Session` و ثابت‌های state (`IDLE/PROPOSAL_REVIEW/WORKING`) و `S.lib`/`S.proposal_engine`/`S.blueprint_engine` به‌عنوان نقاط پچ |

## ۴) ثابت‌ها و متغیرهای سطح ماژول

| نام | نوع | مقدار/پیش‌فرض | نقش و اثر |
|---|---|---|---|
| `FakeConfig` (خطوط ۲۸–۳۲) | کلاس | `__init__(base, key="")` → `base_dir`، `output_dir = base/"output"`، `data = {"api": {"url": "http://stub/v1/", "key": key, "model": "m"}}` | دوبل سبک Config برای تست‌های session؛ کلید رشتهٔ خالی یعنی `lib.has_key()` واقعی False می‌شد — تست‌ها `S.lib.has_key` را جدا پچ می‌کنند |
| (ثابت سطح ماژول دیگر) | — | — | یافت نشد — هیچ ثابت دیگری تعریف نمی‌شود؛ fixtureها و دو helper ماژول-سطح در ادامه |

## ۵) کلاس‌ها و توابع

۱۰ تابع تست در ۳ گروه + ۱ کلاس دوبل + ۲ fixture + ۲ helper. قالب اجباری: «نام | سناریو | گام‌ها | assertهای کلیدی | چه قراردادی قفل می‌شود».

### ۵.۰) fixtureها و helperها

| نام | خط | شرح کامل |
|---|---|---|
| `FakeConfig` | ۲۸–۳۲ | کلاس دوبل Config (جدول ۴). خروجی `output_dir` همیشه `base/"output"` |
| `config()` (fixture) | ۳۵–۳۷ | `return FakeConfig(tmp_path)` — یک config اختصاصی هر تست |
| `registry()` (fixture) | ۴۰–۴۳ | `jobs.Registry()` خصوصی — «A private registry, so a test never sees another test's job»؛ از رجیستری سراسری `jobs.registry` (jobs.py:310) ایزول است |
| `_wait_finished(job, seconds=5.0)` | ۴۶–۵۱ | حلقهٔ poll هر ۱۰ms تا `job.state != RUNNING` یا اتمام مهلت؛ در غیر این صورت `assert job.state != jobs.RUNNING, "the job never finished"` — انتظار نهایی بدون تعلیق ابدی |
| `_design(count=8)` | ۵۴–۵۶ | `(bp.blank_blueprint(), [(f"inventory:m{i}", f"m{i}") for i in range(count)])` — نقشهٔ خالی + count واحد جعلی `inventory:m0..m{count-1}`؛ شکل `units` دقیقاً مطابق امضای `_run_units(data, units: list[tuple[str, object]], …)` (src: 158–159) |

### ۵.۱) گروه «the engine: units stop mid-stage, the bill stays honest» (خطوط ۵۹–۱۸۰)

| نام | سناریو | گام‌ها | assertهای کلیدی | چه قراردادی قفل می‌شود |
|---|---|---|---|---|
| `test_a_stop_mid_stage_runs_no_unit_past_the_request` (۶۴–۱۰۷) | کاربر وسط استیج stop می‌زند در حالی که دو کال در پروازند | ۱) پچ `blueprint_units.MAX_WORKERS=2` ۲) `_design(8)` ۳) `gate=Event`، `stop={"on": False}` ۴) `worker` که ثبت می‌کند و روی gate می‌خوابد ۵) `apply_result` فقط ترتیب را ثبت می‌کند ۶) `bp._run_units(...)` در ترد جدا با `should_stop=lambda: stop["on"]` ۷) انتظار تا `len(calls)==2` ۸) `stop["on"]=True; gate.set()`؛ join تا ۱۰s | `not th.is_alive()` («the stage hung after the stop»)؛ `box["done"] == 2`؛ `sorted(calls) == ["m0","m1"]`؛ `is_done(m0)` و `is_done(m1)`؛ `not is_done(m2)`؛ `attempts_on(m2) == 0` («a skipped unit must not count as failed»)؛ `budget.total == 2` («cancelled units must be refunded, not billed»)؛ `any("stopped by request" in m for m in msgs)` | قرارداد هستهٔ `_run_units` (src: 180–184، 224–246، 250–255، 310–312): توقف درون یک موج worker؛ هیچ واحد صف‌شده‌ای اجرا نمی‌شود؛ شارژِ واحدهای اجرانشده برمی‌گردد؛ واحدهای تمام‌شده چک‌پوینت می‌شوند؛ شمارندهٔ attempt اسکیپ‌شده‌ها سوخته نمی‌شود؛ پیام گزارش صادر می‌شود |
| `test_a_stop_during_a_run_charges_only_what_ran` (۱۱۰–۱۴۷) | stop بعد از اینکه تنها worker مشغول است می‌رسد (MAX_WORKERS=1) | ۱) پچ `MAX_WORKERS=1` ۲) `_design(8)` ۳) `started/release=Event` ۴) worker که `started.set()` و روی release می‌ماند ۵) اجرای `_run_units` در ترد با `should_stop` ۶) `started.wait(5)` → `stop["on"]=True; release.set()` ۷) join | `not th.is_alive()`؛ `calls == ["m0"]`؛ `box["done"] == 1`؛ `budget.total == 1`؛ `not is_done(m1)`؛ `attempts_on(m1) == 0` | «exactly one real call, one charge, no attempt counters burned» — تفکیک «کال واقعاً رخ‌داده» از «واحد صف‌شده» در صورت‌حساب؛ گاردِ `guarded` (src: 211–215) مانع شروع هر واحد بعدی حتی بین stop و cancel sweep |
| `test_the_run_after_a_stop_finishes_only_what_is_left` (۱۵۰–۱۸۰) | ادامهٔ اجرا بعد از stop فقط باقیمانده را می‌سازد (چک‌پوینتِ per-unit) | ۱) پچ `MAX_WORKERS=1` ۲) `_design(8)` ۳) `apply_result` بعد از اولین apply، `stop["on"]=True` می‌گذارد ۴) `run(should_stop)` helper که `_run_units` با Budget تازه صدا می‌زند ۵) `first = run(lambda: stop["on"])` ۶) `stop["on"]=False`؛ `run(None)` | `first < 8`؛ `sorted(calls) == ["m0"]` («no unit past the request»)؛ `run(None) == 7` («the rest, and only the rest»)؛ `sorted(calls) == [m0..m7]` («a unit ran twice» — هیچ واحد دوبار اجرا نشد)؛ `all(is_done(m_i))` | checkpoint-per-unit (src: 295–297 در مسیر موفق): «the resume run replays nothing» — ترکیب is_done/attempts روی نقشه باعث skipِ انجام‌شده‌ها می‌شود (src: 187–193)؛ «Every unit appears exactly once across the two runs, at zero API calls» |

### ۵.۲) گروه «the proposal: stops at step boundaries, never saves a half document» (خطوط ۱۸۳–۲۶۹)

| نام | سناریو | گام‌ها | assertهای کلیدی | چه قراردادی قفل می‌شود |
|---|---|---|---|---|
| `test_fill_all_starts_no_section_after_a_stop` (۱۸۸–۱۹۷) | stop از همان ابتدا: هیچ سکشنی نباید شروع شود | ۱) `data` دستی با `project_brief` و یک سکشن `q1` ۲) پچ `pe._fill_section` به `boom` که `AssertionError("a section ran after the stop")` می‌دهد ۳) `pe.fill_all(data, "desc", should_stop=lambda: True)` | خروجی `== 0`؛ (boom اجرا نمی‌شود) | چکِ `stopped()` قبل از submit هر سکشن (src: 561–562) + گارد `guarded_section` (src: 551–556) — polling قبل از کار، نه بعد |
| `test_build_proposal_stops_before_the_expensive_step` (۲۰۰–۲۱۸) | stop از ابتدای build_proposal: بریفِ ارزان ساخته می‌شود، بقیه نه، و هیچ‌چیز ذخیره نمی‌شود | ۱) پچ `pe.build_brief` به خروجی ثابت (project_name=X، shop، English) ۲) پچ `pe.fill_all` به boom ۳) `save_proposal` به ثبت‌کنندهٔ `saved` ۴) `pe.build_proposal("a shop", path=…, should_stop=lambda: True)` | `data["project_brief"]["project_name"] == "X"` (گام ارزان انجام شد)؛ `saved == []` («a stopped proposal must not be saved») | مرز گام‌های `build_proposal` (src: 983–998): گام [1/5] بریف کامل، سپس چک stop قبل از [2/5] و بازگشت بدون `save_proposal` (src: 1029–1030 هرگز نمی‌رسد) — «a half proposal is worse than none» |
| `test_build_proposal_stop_during_fill_skips_the_rest` (۲۲۱–۲۴۶) | stop در حین پر شدن سکشن‌ها: گیت‌ها، audit و repair بعدی باید رد شوند | ۱) `stop={"on": False}` ۲) `fake_fill_all` که `stop["on"]=True` می‌گذارد و ۰ برمی‌گرداند ۳) پچ `build_brief` ۴) پچ `run_gates` و `audit` به boom ۵) `save_proposal` ثبت‌کننده ۶) `pe.build_proposal(..., should_stop=lambda: stop["on"])` | `saved == []` (و boomها اجرا نمی‌شوند) | چک‌های مرزی پشت سر هم در `build_proposal` (src: 996–1006: بعد از fill_all و بعد از run_gates) + مسیر repair-round (src: 1014–1019) — توقف در مرز گام، بدون ذخیره |
| `test_apply_change_stops_before_the_rewrite_wave` (۲۴۹–۲۶۹) | بازنگریِ متوقف‌شده: حکم `stopped` بدون commit دادهٔ صاحب | ۱) `data` با یک پاسخ `q1="a"` ۲) پچ `pe.ask_json` به `{"brief": {}, "affected_ids": ["q1"], "summary": "s"}` ۳) پچ `pe.item_by_id` به item واقعی ۴) پچ `pe._repair_one` به boom ۵) `pe.apply_change(data, "make it blue", should_stop=lambda: True)` | `out["ok"] is False`؛ `out["stopped"] is True`؛ `data[...]["answer"] == "a"` («the answer was rewritten despite the stop») | چک stop قبل از موج rewrite (src: 1326–1328) + خروجی قراردادی `{"ok": False, "stopped": True, "error": "stopped by request"}` — «leaves the caller's data uncommitted -- the caller decides what the disk keeps»؛ همین حکم است که در session.py:564 به فرود PROPOSAL_REVIEW ترجمه می‌شود |

### ۵.۳) گروه «the session: job.stopping actually reaches the engines» (خطوط ۲۷۲–۳۹۳)

| نام | سناریو | گام‌ها | assertهای کلیدی | چه قراردادی قفل می‌شود |
|---|---|---|---|---|
| `test_a_stop_reaches_the_blueprint_and_lands_on_a_resume_gate` (۲۷۷–۳۱۷) | «the C1 probe, replayed for good»: stop وسط blueprint → job STOPPED، گیتِ ادامه، سیم‌کشی زنده | ۱) `projects.get/set_current` + `build_depth="standard"` ۲) پچ `S.lib.has_key=True` و `S.proposal_engine.load_proposal` به `{}` ۳) `fake_build(proposal, **kw)`: ثبت `seen["should_stop"]=kw.get("should_stop")`، `started.set()`، روی release می‌ماند، `{}` برمی‌گرداند ۴) پچ `S.blueprint_engine.build_blueprint` و `remaining_units` به `lambda d: 3` ۵) `Session(config, registry=registry)` با `state=PROPOSAL_REVIEW` + save ۶) `sess.handle("بله")` → `out["status"]==WORKING` → `job = registry.get(out["job"])` ۷) `started.wait(5)` → `job.request_stop(); release.set()` → `_wait_finished` | `job.state == jobs.STOPPED`؛ `seen["should_stop"]() is True` («should_stop is not wired to the job»)؛ `"متوقف" in job.result["response"]`؛ `Session(config, registry=registry).state == S.PROPOSAL_REVIEW` («a stopped blueprint must sit at the gate that resumes it») | زنجیرهٔ کامل session.py: `should_stop=lambda: job.stopping` (src: 713) واقعاً زنده است؛ `Registry._run` job را `STOPPED` می‌بندد وقتی stopping (jobs.py:290)؛ فرود `_settle(PROPOSAL_REVIEW)` + پیام «stopped»/«resume» (src: 755–763)؛ «متوقف شد. کاری که انجام شده باقی می‌ماند.» (_MESSAGES، src: 191)؛ پاسخ بعدی «بله» همان stage را resume می‌کند (src: 648–651) |
| `test_a_stop_reaches_a_fresh_proposal_and_starts_over_cleanly` (۳۲۰–۳۵۳) | stop روی پراپوزال از صفر → فرود صادقانه IDLE با hint تلاش مجدد، نه گیتِ سندی که هرگز نوشته نشد | ۱) `build_depth="standard"` (عمداً — docstring: نقشهٔ quick همیشه سند کامل ذخیره‌شده برمی‌گرداند و نیمه‌نوشته ندارد) ۲) پچ `has_key` ۳) `fake_build(description, **kw)`: ثبت should_stop، started/release، برگرداندن `{"project_brief": {...}}` ۴) پچ `S.proposal_engine.build_proposal` ۵) `Session(config, registry=registry)`؛ `handle("یه فروشگاه اینترنتی میخوام")` → WORKING → job ۶) stop + release + `_wait_finished` | `job.state == jobs.STOPPED`؛ `seen["should_stop"]() is True`؛ `"متوقف" in job.result["response"]`؛ `Session(...).state == S.IDLE` | مسیر standard پراپوزال در session.py:590–603: چون `build_proposal` روی stop چیزی ذخیره نمی‌کند، فرود صادقانه `_settle(IDLE)` + پیام `stopped`+`proposal_retry` است (src: 597–603)؛ تقابل عمدی با تست قبلی: blueprint → گیت resume، proposal تازه → شروع دوباره |
| `test_a_stop_during_a_revision_keeps_the_previous_proposal` (۳۵۶–۳۹۳) | بازنگری متوقف‌شده نباید آخرین پراپوزال کاملِ روی دیسک را بازنویسی کند | ۱) project فعلی ۲) پچ `has_key` و `load_proposal` به `{"project_brief": {}}` ۳) پچ `save_proposal` به `saved` ۴) `fake_apply(data, request, progress=None, should_stop=None)`: started/release، برگرداندن `{"ok": False, "stopped": True}` ۵) پچ `S.proposal_engine.apply_change` ۶) `state=PROPOSAL_REVIEW` + `handle("عنوان را عوض کن")` (مسیر change-request در src: 634–636) → job ۷) stop + release + `_wait_finished` | `job.state == jobs.STOPPED`؛ `saved == []` («a stopped revision overwrote the proposal on disk»)؛ `Session(...).state == S.PROPOSAL_REVIEW` | session.py:561–572: بعد از apply_change، اگر `job.stopping` → `_settle(PROPOSAL_REVIEW)` + پیام `stopped`+`resume` و **بدون** `save_proposal` (src: 572 فقط در مسیر موفق) — «the caller only saves when the change ran to the end» |

## ۶) پوشش ترتیبی فایل

| خطوط | چه چیزی هست | چرا لازم است |
|---|---|---|
| ۱–۱۶ | docstring: روایت C1 (پرچم توقف، ۳۰/۳۰ واحد اجرا شد) و چهار تعهد + صفر API | منشأ هر چهار بلوک تست؛ مرز «pin the new contract end to end» |
| ۱۷–۱۸ | importهای `threading`/`time` | همگام‌سازی رویدادمحور و انتظارهای مهلت‌دار |
| ۲۰–۲۵ | importهای pytest و موتورها (`bp`، `blueprint_units`، `pe`، `jobs/projects/session`) | پچ در نقطهٔ خواندنِ نام (T7.1) و دسترسی به فاساد |
| ۲۸–۳۲ | کلاس `FakeConfig` | دوبل Config بدون خواندن دیسک واقعی |
| ۳۵–۳۷ | fixture `config` | ایزولاسیون config هر تست |
| ۴۰–۴۳ | fixture `registry` | رجیستری خصوصی ضد نشت job بین تست‌ها |
| ۴۶–۵۱ | `_wait_finished` | انتظار محدودِ پایان job با شکست صریح |
| ۵۴–۵۶ | `_design` | نقشهٔ خالی + واحدهای جعلی m0..m7 |
| ۵۹–۶۱ | کامنت عنوان گروه engine | سرفصل «bill stays honest» |
| ۶۴–۱۰۷ | تست ۱: stop با دو کال در پرواز (MAX_WORKERS=2) | قلب قرارداد: صف، refund، attempt، پیام |
| ۱۱۰–۱۴۷ | تست ۲: stop با تک‌worker | تک‌کال واقعی، تک‌شارژ |
| ۱۵۰–۱۸۰ | تست ۳: resume بعد از stop | checkpoint-per-unit؛ هیچ واحد دوبار |
| ۱۸۳–۱۸۵ | کامنت عنوان گروه proposal | سرفصل «never saves a half document» |
| ۱۸۸–۱۹۷ | تست ۴: fill_all با stop از ابتدا | polling قبل از سکشن |
| ۲۰۰–۲۱۸ | تست ۵: build_proposal، stop قبل از گام گران | مرز گام + ذخیره‌نشدن |
| ۲۲۱–۲۴۶ | تست ۶: stop در حین fill | skip گیت/audit/repair بعدی |
| ۲۴۹–۲۶۹ | تست ۷: apply_change قبل از موج rewrite | حکم `stopped` بدون commit |
| ۲۷۲–۲۷۴ | کامنت عنوان گروه session | سرفصل سیم‌کشی زندهٔ job.stopping |
| ۲۷۷–۳۱۷ | تست ۸: stop در blueprint → گیت resume | پخش دوبارهٔ C1 + فرود PROPOSAL_REVIEW |
| ۳۲۰–۳۵۳ | تست ۹: stop در پراپوزال تازه → IDLE | فرود صادقانهٔ سند ذخیره‌نشده |
| ۳۵۶–۳۹۳ | تست ۱۰: stop در بازنگری → حفظ پراپوزال قبلی | ذخیره فقط در پایانِ موفق |

پوشش ۱→۳۹۳ کامل و بدون شکاف است. (رویداد `threading.Event` سوم در تست ۳ وجود ندارد — Events فقط در ۷۲/۱۱۸/۲۹۰/۳۳۰/۳۷۰ ساخته می‌شوند.)

## ۷) بازبینی سخت‌گیرانه

- **خط ۷۸ و ۱۲۵ — مرز flake نظری روی CI کند:** worker روی `gate.wait(timeout=5)` می‌نشیند؛ اگر بین رسیدن `len(calls)==2` (تست ۱) و ست‌شدن `stop["on"]` بیش از ۵ ثانیه فاصله بیفتد، هر دو worker برمی‌گردند، حلقهٔ submit کال سوم را می‌فرستد و assertهای ۱۰۱–۱۰۶ می‌شکنند. حلقهٔ poll تست (۹۲–۹۴) هر ۵ms بیدار می‌شود، پس ریسک عملاً ناچیز ولی صفر نیست (همین الگو در ۱۳۶ با `started.wait(5)`).
- **تست ۷ (۲۴۹–۲۶۹) حفرهٔ قراردادی را پنهان می‌کند:** در `apply_change`، کالِ پلن (`ask_json`، proposal_engine.py:1280) **قبل از** اولین چک stop (src: 1326) اجرا می‌شود؛ روی استاپِ آنی، یک کال پلن واقعی خرج می‌شود ولی docstring تستِ گروه می‌گوید «the bill never lists work not done». استابِ `ask_json` این را نمی‌بیند و هیچ assertی روی تعداد کال پلن نیست — قرارداد در سطح `apply_change` ناقص قفل شده (در مقابل `_run_units` که با `guarded` این را بسته است).
- **خط ۲۹۹ — پچ `remaining_units` به ۳ مسیرِ مرده را نمی‌آزماید:** در مسیر stop واقعی (src: 755) به `remaining_units` نمی‌رسیم؛ نقش پچ فقط گارد است که اگر چک stop جا می‌خورد مسیر partial (src: 772–785) با `ERROR` می‌شد و assert وضعیت (۳۱۶–۳۱۷) مرد می‌شد — اعلان زودهنگام، نه مسیر تست‌شده.
- **پوشش‌نیافتگی‌ها:** (۱) stop حین repair-round در `build_proposal` (src: 1014–1019) و حین `quick()` (کامنت ۵۸۴–۵۸۸: quick ذاتاً کامل است و «هیچ نیمه‌نوشته‌ای برای unwind ندارد» — بی‌تست)؛ (۲) مسیر mid-wave دوم `apply_change` (src: 1368–1370، حکم `stopped` بعد از چند rewrite) — تست ۷ فقط چک قبل از موج را می‌زند؛ (۳) `BudgetSkipped`/quota-wall هنگام stop (تداخل دو مکانیزم refund)؛ (۴) پیام‌های دقیق فارسی «resume»/«proposal_retry» فقط با `"متوقف" in …` بازرسی می‌شوند — بخش دوم جمله قفل نیست.
- **وابستگی به متن پیام موتور:** assert ۱۰۷ روی `"stopped by request"` (رشتهٔ src: 311) است — تغییر لحن پیام انگلیسی موتور تست را می‌شکند؛ deliberate (پیام بخشی از قرارداد گزارش است) ولی شایان ذکر.
- **کد مرده / TODO:** یافت نشد. هیچ state بین تست‌ها نشت نمی‌کند (registry خصوصی ۴۰–۴۳ + tmp_path) و ریسک امنیتی خاصی ندارد.

## ۸) اتصال‌ها

**چه فایل‌هایی این فایل را مصرف می‌کنند:** هیچ importکننده‌ای در src/ و tests/ ندارد (Grep «test_stop_signal» خارج از خودش خالی است)؛ مصرف‌کنندهٔ واقعی runner pytest است (`ci.yml` گام `pytest -q`). ارجاع‌های متنی: docstring خود فایل به T1.1/Issue #7 و پروب C1 بازبینی ناحیهٔ ۱.

**این فایل چه چیزهایی را مصرف می‌کند:** `src/lazarus/engine/blueprint_units.py` (`_run_units` کامل + `MAX_WORKERS` به‌عنوان نقطهٔ پچ، src: 31/157–316)، `src/lazarus/engine/blueprint_store.py` (`Budget` 205–270 با `take/refund/total`، `blank_blueprint` 71، `is_done` 116، `attempts_on` 148 — از پشت فاساد `blueprint_engine`)، `src/lazarus/engine/blueprint_engine.py` (`build_blueprint` 168، `remaining_units` 135 — به‌عنوان نقاط پچ)، `src/lazarus/engine/proposal_engine.py` (`fill_all` 535، `_fill_section` 471، `build_brief` 350، `build_proposal` 958، `save_proposal` 141، `run_gates` 311، `audit` 659، `apply_change` 1231، `ask_json`، `item_by_id` 168، `_repair_one` 760 — استاب یا سوژه)، `src/lazarus/modules/jobs.py` (`Job.stopping` 131، `request_stop` 158، `_finish` 161/290، `Registry` 180، `RUNNING/STOPPED` 43–46)، `src/lazarus/modules/session.py` (`_run_proposal` 532–619، `_run_blueprint` 642–792، `_review_proposal` 621–636، `_launch` 1042، `_MESSAGES` «stopped» 191، ثابت‌های state 39–58) و `src/lazarus/engine/lib.py` (`has_key` 166 — پچ‌شده). تست‌های خواهر: `tests/test_executor.py` (stop در لایهٔ executor) و `tests/test_engine_selftest.py` (لایه‌های آفلاین موتور).
