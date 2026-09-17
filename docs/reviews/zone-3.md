# بازبینی ناحیهٔ ۳ — ایجنت C (چرخهٔ محصول: چت تا build)

برنچ: `review/zone3-C`  •  baseline: `pytest -q` → **221 passed** (agent-C worktree، 9203894)
دامنه: `intake.py` (824) • `proposal_engine.py` (1161) • `proposal_runner.py` (515) • `editor.py` (475) • `session.py` (970) • `executor.py` (891) ≈ ۴٬۸۳۶ خط + زنجیرهٔ مصرف‌کننده (`toolchain.py`, `repair.py`, `jobs.py`, `config.py`, `web/app.py`) برای ردیابی قراردادها.

## خلاصهٔ اجرایی

حالت کلی ناحیه: **باهم‌بافته و عموماً صادق، ولی با یک زخم باز و چند دام طراحی** • یافته‌ها: **C1=1، C2=9، C3=8**

سه خطری که تیم باید اول بداند:

1. **C1 — کامپایل دوباره، پیشرفتِ پول‌ساخته را نابود می‌کند.** «نه» در گیت program و سپس «بله» در گیت blueprint → `_compile` یک برنامهٔ نو می‌سازد و `save_program` روی `program.json` می‌نویسد؛ همهٔ `status/attempts/todo`ی ۶۰ دستورِ اجراشده پاک می‌شود. بدون هشدار، بدون تأیید.
2. **دو heuristic ضد NameError همان زخمی را که برایش ساخته شده‌اند از سه راه عبور می‌دهند** (با اجرا اثبات شد): plain `import x.y` هیچ‌جا چک نمی‌شود؛ فایل ریشه‌ای از گیتِ importِ مطلق می‌گذرد؛ نامِ فقط-داخل-تابع از گیتِ decorator. و یک false positive اثبات‌شده: `from package import submodule` درست را FAILED می‌کند.
3. **هستهٔ quick/standard فقط در compile است؛ پروپوزال و بلوپرینت (طولانی‌ترین مرحله) در هر دو عمق یکسان‌اند** — و عمق سوم (`demo`) از هیچ ورودی قابل دسترس نیست: کد مرده.

## نقشهٔ جریان (مرجع مشترک تیم)

### مسیر وب (محصول اصلی)

```
POST /api/chat                          web/app.py:492
  └ Session(cfg()).handle(msg)          web/app.py:516 → modules/session.py:375
      ├ busy: registry.active()         session.py:384 → jobs.py:188
      ├ detect_language                 session.py:389 → intake.py:103
      └ route by state                  session.py:394-399
          IDLE → _idle                  session.py:411
            ├ screen_message            intake.py:284  (لوکال، رایگان)
            ├ _weigh (unclear بلند)     session.py:438 → intake.local_readiness:334
            └ _begin                    session.py:497
                ├ _ready (کلید API)     session.py:366 → lib.has_key
                ├ projects.get/set_current   session.py:503-504
                └ _run_proposal         session.py:518
                    └ _launch("proposal")  session.py:819 → jobs.Registry.start  jobs.py:197 (Thread)
                        └ work(job):   session.py:522
                            ├ proposal_engine.build_proposal   proposal_engine.py:921
                            │   [1/5] build_brief      proposal_engine.py:934→361
                            │ │        └ _bind_stack_to_profile (Flask/React/SQLite اجباری)  443→864
                            │   [2/5] fill_all (ThreadPool 6)  940→528→_fill_section:474
                            │   [3/5] run_gates        943→322→gate_answer:253
                            │   [4/5] audit            947→622  (cross_check:588 لوکال + pass مدل:670)
                            │   [5/5] repair ×MAX_REPAIR_ROUNDS=2  952→777→_repair_one:723
                            │   └ save_proposal (atomic + markdown)  965→131→_atomic_write:60
                            ├ self._settle(PROPOSAL_REVIEW)    session.py:542 (re-read + write)
                            └ return _say("proposal_ready")    session.py:543
GET /api/build/<job_id> (poll)          web/app.py:542 → job.snapshot  jobs.py:115
  کاربر «بله» → PROPOSAL_REVIEW → _review_proposal  session.py:548
  └ _run_blueprint                     session.py:571
      └ work: load_proposal → [retry: clear_attempts 589-595]
        blueprint_engine.build_blueprint (ناحیهٔ B)     session.py:597
        remaining_units? → stuck/partial → settle(PROPOSAL_REVIEW)  621-635
        └ کامل → settle(BLUEPRINT_REVIEW)              session.py:637
  کاربر «بله» → BLUEPRINT_REVIEW → _review_blueprint   session.py:644
  └ _compile (آفلاین، در request)       session.py:659
      ├ depth = config.build_depth، غیر از standard/quick → quick   session.py:669-671
      ├ compiler_engine.compile_blueprint(depth=…)      compiler_engine.py:1667 (ناحیهٔ A)
      ├ save_program ← ⚠ روی program.json می‌نویسد (C1)  session.py:678
      └ state=PROGRAM_REVIEW + تعداد فراخوانی           session.py:679-684
  کاربر «بله» → PROGRAM_REVIEW → _review_program       session.py:690
  └ _start_build                        session.py:737
      └ work: executor.Executor(project, job).run()    session.py:747 → executor.py:415
          ├ _reload_artifacts (resume از دیسک)          executor.py:428→401
          ├ حلقه به ترتیب کامپایلر                      executor.py:442
          │   ├ skip DONE 443 │ skip FAILED/FLAWED با attempts≥2  450-454
          │   ├ job.stopping فقط بین دستورها            455-457
          │   └ _execute: 481
          │     ├ CHECKPOINT → _checkpoint:623
          │     │   ├ گیت import (ماژول+نام)            646-670  (_missing_local_imports:763, _missing_local_names:845)
          │     │   ├ broken → FAILED + halt            682-695
          │     │   └ permanently broken → «passing over» بدون halt  674-689
          │     ├ VERIFY → _verify:600 (یک call؛ فلشدن → FLAWED بدون attempts!)  609-612
          │     └ EMIT/EXTEND → _emit:508
          │         ├ assemble → ask → extract_code:533→182 → check_file:534→219
          │         ├ یک retry با _CORRECTION           536-546
          │         ├ _write با فعل درست opcode         556→575 (editor.create/overwrite/extend)
          │         └ status DONE/FLAWED/FAILED + attempts + todo   548-573
          ├ _save بعد از هر دستور → program.json        executor.py:474
          └ report()                    executor.py:728
      halted → settle(PROGRAM_REVIEW)+«failed»+«resume» session.py:753-757
      pending → «stopped»+«resume»                      session.py:758-761
      └ کامل → settle(BUILT) → built/built_flawed       session.py:763-770
  کاربر «نصب کن» → BUILT → _review_built                session.py:467
  └ _matches(_YES) یا _contains_install → _start_install  session.py:486 → 777
      └ work: lib.use_config → toolchain.build(…, ask=lib.ask_ai)   session.py:787-791
          toolchain.build                toolchain.py:284
            ├ pip / npm install / npm run build (هرکدام + repair)  353-361 → run_with_repair:335
            ├ else: runtime.import_check + حلقهٔ همگرایی repair      365-385
            │   while not ok and calls_left>0 و هر pass ≥۱ فایل      379-384
            ├ runtime.run_tests + repair                392-399
            ├ fixer.from_todo (یافته‌های VERIFY)         406-421 → repair.py:213
            └ publish → runtime.start → smoke_probe     423-426
            └ program["repairs"] + result{ok,steps,url,repairs}   435-452
      ok? → settle(LIVE) + fixed از result["repairs"]   session.py:799-810
      └ نه → failed + «resume»                          session.py:792-798
```

### مسیر CLI (موازی و جدا از وب)

`proposal_runner.main:468` → `run_full_pipeline:296` → `collect_description:256` → `IntakeSession.feed` (intake.py:746) → `build_proposal:317` → حلقهٔ review با `classify_intent:352→147` و جدول `_YES` خودش (136) → `apply_change:389` → `run_blueprint:400`.
**دو پشتهٔ گفتگو، دو جدول بله/خروج، دو نردبان تشویق** — وابسته و واگرا (اثبات در C3-2).

### قرارداد `result["repairs"]` (مأموریت ۲)

تولید: `toolchain.build` مقدار `repairs[name] = fixer.run(check)` می‌گذارد؛ خروجی `Repair.run` همیشه `{ok, rounds, fixed: list, reason}` است (repair.py:188-211) و `from_todo` هم `{ok, fixed, considered, skipped}` (repair.py:250). مصرف‌کننده: `session.py:800-804` فقط `outcome.get("fixed")` را می‌خواند — **قرارداد فعلی سالم است** (برخلاف حالت‌های `None` که docstring hazard می‌دید، خط 435-441 toolchain هنگام نوشتن program.json خودش non-dict را نرمال می‌کند). نکتهٔ واقعی زخم جای دیگر است: اگر وسط install استثنا بلند شود (مثلاً از `runtime.*`)، هیچ `repairs`ی به مصرف‌کننده نمی‌رسد؛ کل result جای پیام فرمت‌شده را می‌گیرد و متن خام استثنا از راه `jobs._run` (jobs.py:224-231) → `poll: ❌ {job.error}` (app.py:587-589) به کاربر می‌رسد.

### استثنای خامی که هنوز به کاربر می‌رسد

| مسیر | کجا | چه چیزی دیده می‌شود |
|------|-----|---------------------|
| کارِ پس‌زمینه استثنا بلند کند | jobs.py:224-231 → app.py:587-589 | `❌ {str(exc)}` — متن انگلیسیِ خام (`failed after 4 attempts: HTTP 429: …`، `no usable program at …`) |
| هر استثنای دیگر در `Session.handle` (از جمله `_compile` در request) | app.py:515-519 | `❌ خطا: {e}` — کچ‌آل با هیچ errorhandler سراسری (rg: هیچ) |
| `/api/fetch-models` و `/api/test-model` | app.py:611-612, 657-658 | `str(e)` خام خطای شبکه |
| AIError وسط build | executor.py:468-473 re-raise | بدون پیام «resume» فرمت‌شدهٔ session.py:753؛ کاربر باید از hint صفحه (باز-بارگذاری → `resume_hint` session.py:700) بفهمد که می‌تواند ادامه دهد |

## یافته‌ها

| شدت | فایل:خط | یافته | چرا مهم است | پیشنهاد |
|------|---------|-------|--------------|----------|
| **C1** | session.py:644-646, 659-684; compiler_engine.py:1762-1777 | «نه» در گیت program → state=BLUEPRINT_REVIEW (session.py:694)؛ «بله» بعدی → `_compile` برنامهٔ نو و `save_program` روی همان `program.json` | همهٔ `status/attempts/note/todo`ی دستورهای اجراشده (تا ~۶۰ call پولی) بی‌صدا پاک می‌شود؛ `executor.reset` (که همین کار را می‌کند) فقط در تست صدا می‌شود و این مسیر همان اثر را با UI دارد — کاربر فکر می‌کند «رفرش» است، در واقع پاک‌سازی است | هنگام recompile، اگر برنامهٔ موجود `status!=pending` دارد، statuses را با کلید `addr` merge کن یا صریحاً بپرس «شروع از نو؟» و به `executor.reset` وابسته باش |
| C2 | executor.py:609-612 vs 61-66 | `_verify` هنگام reply غیر JSON فقط FLAWED می‌گذارد؛ `attempts` هرگز زیاد نمی‌شود | دستور VERIFY خراب در هر resume دوباره ۱ call می‌سوزد — تنها مسیری که از `MAX_ATTEMPTS` تصمیم‌گیری‌شده فرار می‌کند | در `_verify` هم `attempts += 1` و همان سقف ۲ را اعمال کن |
| C2 | repair.py:351-355, 401-402, 149-155 | `attempts` پر-فایل **دائمی و persist** است؛ با موفقیت reset نمی‌شود و بازنویسی بعدیِ همان فایل توسط executor هم آن را پاک نمی‌کند | فایلی که دوبار پاسخ بد گرفته تا ابد غیرقابل‌repair است — حتی اگر علت شکست عوض شود؛ راه نجات (حذف `.lazarus/repair_state.json`) هیچ‌جا مستند نیست | attempts را با timestamp یا شماره build نسخه‌دار کن؛ موفقیتِ یک اجرا (import_check سبز) کانتر را نصف/صفر کند |
| C2 | executor.py:757-809 (اثبات: T1/T2) | گیت import: regexها فقط `from X import Y` می‌بینند → plain `import backend.x.y` هیچ‌جا چک نمی‌شود؛ و برای فایل ریشه‌ای (`package=""`→`project_pkg=""`) هر import مطلق skip می‌شود | دقیقاً کلاس NameError/ModuleNotFoundError که این گیت برایش ساخته شد، از همین دو راه تا `pip install`/import_check می‌رود و بودجهٔ repair (۱۵ call) را می‌سوزاند | الگوی `^\s*import\s+X(\.Y)+` را هم اسکن کن؛ ریشهٔ package را از `writes` پروفایل یا اولین جزء مسیر پروژه بگیر نه از dirname فایل |
| C2 | executor.py:845-883 (اثبات: T3) | `_missing_local_names` فقط نام‌های `__init__.py` را می‌بیند → `from backend import services` درست (submodule) را «missing» اعلام می‌کند | false positive → FAILED بی‌گناه → halt در checkpoint → retry و repair برای کدی که کار می‌کرد | اگر `editor.exists(target + ".py")` برای هر جزء مسیر برقرار است، alias را «module-like» بپذیر |
| C2 | executor.py:265-306 (اثبات: T4) | `_undefined_decorators` نامی که فقط داخل تابع bind شده را می‌پذیرد (`app = Flask(...)` داخل `create_app`) | `@app.route` در سطح ماژول با parse موفق رد می‌شود و در اولین import می‌میرد — همان باگِ مستندشده با لباس تازه | decorator rootها را فقط از bindهای سطح ماژول راضی کن، نه `ast.walk` سراسری |
| C2 | session.py:895-909 vs proposal_engine.py:339-358 (اثبات: T9) | `_describe_proposal` خط `core_goal`/`goal` را می‌خواند که در `_BRIEF_KEYS` وجود ندارد (کد مرده)؛ `one_liner` و `core_features` هم هرگز نشان داده نمی‌شوند | کاربر در مهم‌ترین گیت فقط name/type/language/audit می‌بیند و باید چیزی را تأیید کند که یک-خط توصیفش به او نشان داده نشده | خلاصه را به `one_liner` + ۴ feature اول وصل کن؛ خط مرده را حذف کن |
| C2 | app.py:614-658, 690-717, 730-741; config.py:163-167 | قرارداد `model_index`: تست/فعال‌سازی با stale index مدل *اشتباه* را برمی‌دارد (حذف در تب دیگر → شیفت ایندکس)؛ `/api/remove-model` با ایندکس نامعتبر بی‌صدا no-op و `{"ok": True}` برمی‌گرداند؛ `model_index=true` (bool) ایندکس ۱ است | «مدل حذف‌شده» از دید کاربر = فعال‌سازی بی‌صدای کلید/URL اشتباه برای buildهای بعدی؛ remove ناموفق در UI موفق جلوه می‌کند | مدل را با id پایدار (hash از name+url) آدرس بده؛ remove ناموفق را 404/خطا برگردان؛ `isinstance(idx, bool)` را صریح رد کن |
| C2 | app.py:517-519, 587-589, 611-612, 657-658 | چهار مسیر استثنای خام به کاربر (جدول بالا)؛ هیچ `errorhandler` سراسری وجود ندارد | متن انگلیسیِ traceback-مانند در محصول فارسی‌زبان؛ برای «دروغ UI» کافی است کاربر فرمت‌شده را با خام اشتباه بگیرد | یک ترجمهٔ bounded از کلاس‌های شناخته‌شده (AIError/ExecutionError/CompileError) + errorhandler(500) |
| C2 | compiler_engine.py:1703-1732 vs session.py:167/222 (مأموریت ۴) | quick/standard فقط در `_select_frontend/admin/release` و publish (toolchain.py:226-227) واقعی است؛ پروپوزال (۵ stage) و بلوپرینت — که پیام خودِ سیستم می‌گوید «طولانی‌ترین مرحله» — در هر دو عمق یکسان‌اند؛ `depth="demo"` (1707-1720) از هیچ ورودی قابل دسترس نیست (session فقط standard/quick؛ compiler_runner.py:320 بدون depth) | برچسب quick انتظار «کوتاه‌تر» می‌سازد که در نیمهٔ اول خطا برآورده نمی‌شود؛ شاخهٔ demo نگهداری مرده است | انتظارات را در UI صادقانه بگو («نیمهٔ دوم سریع می‌شود»)؛ demo را حذف یا وصل کن |
| C2 | پوشش تست: editor.py صفرِ رفتار محض؛ proposal_engine gates/audit/apply_change صفر؛ intake.IntakeSession صفرِ مستقیم؛ proposal_runner کل فایل صفر (rg گذر ۵) | `rollback/undo/revert_to/symlink/journal-corrupt/MAX_FILES` هیچ تستی ندارند؛ `gate_answer/run_gates/cross_check/apply_change/render_markdown/load_proposal` فقط به‌عنوان وابستگی mock شده‌اند (test_session.py:446,643,732؛ test_artifacts.py:102) | editor بزرگ‌ترین وعدهٔ ایمنی پروژه را می‌دهد (confined/atomic/write-once/reversible) و هیچ رفتارش اثبات‌شده نیست؛ گیت‌های کیفیتِ پراپوزال هم همین‌طور | یک `test_editor.py` و یک `test_proposal_gates.py` با همان سبک fixture-driven موجود |
| C3 | executor.py:886-891 | `executor.reset` فقط در `tests/test_executor.py:143` صدا می‌شود — تولید-مرده | نگهداری API بدون مصرف‌کننده | حذف، یا استفادهٔ واقعی در مسیر recompile (پیشنهاد C1) |
| C3 | session.py:53,98-104 vs intake.py:535; اثبات T10/T11 | `session._LADDER` کپیِ حرف‌به‌حرف intake است؛ `session._YES` (۷۷ واژه) و `proposal_runner._YES` (۳۹) با ۹+۱۳ واژهٔ یک‌طرفه واگرا هستند؛ دو جدول پیام جدا | رفتار «بله» در CLI و وب فرق می‌کند؛ نردبان تشویق دو نسخه می‌شود | یک ماژول واژگان مشترک؛ LADDER را از intake import کن |
| C3 | editor.py:38 | import خصوصی `_atomic_write` از proposal_engine (engine ← module وارونه) | لایه‌بندی؛ مهاجرت proposal_engine سخت‌تر می‌شود | `_atomic_write` به core منتقل شود |
| C3 | editor.py:285-286, 200-209 | `_check_room` برای هر فایل نو کل درخت را می‌پیماید → O(N²) تا MAX_FILES=2000 | فقط CPU لوکال، ولی بی‌دلیل | شمارندهٔ فایل‌ها را cache کن |
| C3 | session.py:249-251 vs 488-490, 394-399 | پیام install_gate می‌گوید «برای پروژهٔ جدید گفتگوی تازه شروع کنید» ولی state=LIVE به `_idle` می‌افتد و همان‌جا brief جدید می‌پذیرد | دروغ کوچک UI؛ بی‌خطر اما متن و رفتار مخالف‌اند | یکی را عوض کن (ترجیحاً رفتار، چون به‌دردبخور است) |
| C3 | session.py:562-563 | هر یادداشت revision به `description` چسبانده می‌شود، بی‌سقف | description بلندبه‌بلند در پرامپت‌های بعدی (brief/repair) تزریق می‌شود | سقف کاراکتر یا نگه‌داری جداگانهٔ notes |
| C3 | proposal_engine.py:82-91 | `load_proposal` روی JSON خراب بی‌صدا blank برمی‌گرداند (بدون backup) | پروپوزال خراب = از دست رفتن سند + confirmedها؛ مقایسه کن با config.py:32-37 که backup می‌گیرد | مثل config: `.broken` backup، بعد blank |
| C3 | executor.py:424+429, 522-529+536-546 | fetch دوبارهٔ instructions؛ وقتی note از قبل بوده، `_CORRECTION` دوتر در پرامپت retry می‌نشیند | بهداشت کد؛ کمی توکن اضافه | پاک‌سازی جزئی |

## آمار خوانش

- ماژول‌های خوانده‌شده: **۶/۶** (خط‌به‌خط کامل: 4,836 خط) + زنجیرهٔ قرارداد: toolchain.py (453) و repair.py (526) کامل، jobs.py (253) و config.py (210) کامل، app.py (مسیرهای /api/chat، poll، مدل‌ها، templates JS)، lib.py (ask_ai/extract_json)، compiler_engine.py (compile_blueprint).
- توابع/کلاس‌های بررسی‌شده: **~۱۴۵** (تمام توابع عمومی ۶ فایل + گیت‌های خصوصی executor و repair).
- ادعاهای راستی‌آزمایی‌شده با **اجرا**: ۱۲ آزمایش (T1-T12: کوربودن گیت‌ها ×۳، false positive، decorator، extract، نردبان intake، آمادگی، خط مردهٔ goal، واگرایی واژگان، کپی LADDER، مرگ executor.reset) — اسکریپت: `scripts/agent_c_verify.py` خارج از repo (طبق briefing کامیت نمی‌شود).
- ادعاهای «کد مرده» با شمارش فراخواننده: `demo` (فقط تعریف، rg=2 در خود فایل)، `executor.reset` (۱ فراخواننده = test)، `core_goal/goal` (صفر در `_BRIEF_KEYS`)، errorhandler (صفر).
- baseline: **221/221 passed** پس از خوانش (کد تغییر نکرده).

## پیشنهاد ساده‌سازی MVP

1. **حفظ progress در recompile (بهای C1).** merge statuses با کلید `addr` در `save_program`/`_compile`، یا قفل recompile وقتی برنامهٔ ناتمام روی دیسک است. هزینه: ~۲۰-۳۰ خط + ۲ تست. فایده: تنها باگِ نابودکنندهٔ کار پولیِ ناحیه بسته می‌شود؛ مسیر resume (که همین امروز نقطهٔ قوت است) قابل اتکا می‌ماند.
2. **بستن سه کوراه + یک false positive گیت‌های import/decorator (۴ پچ اثبات‌شده در T1-T4).** هر پچ <۱۰ خط و بدون API. فایده: کلاس NameError — که کل بازبینی برایش شکل گرفته — قبل از pip install گرفته می‌شود؛ بودجهٔ repair ۱۵-call برای باگ‌های واقعی می‌ماند، نه false positive.
3. **یک‌پارچه‌سازی پشتهٔ گفتگو.** یا proposal_runner (CLI) را freeze/حذف کن، یا واژگان (YES/NO/LADDER/canned) را در یک ماژول مشترک جمع کن. هزینه: حذف/جابه‌جایی ~۵۰۰ خط. فایده: رفتار «بله» یک‌دست می‌شود؛ هر تغییر آیندهٔ intake به‌طور خودکار به وب هم می‌رسد؛ نصفِ سطحِ رفتاریِ گفتگو برای تست کافی می‌شود.

## سؤال‌های باز برای جلسهٔ تیم

1. آیا recompile در گیت blueprint باید اصلاً ممکن باشد وقتی برنامهٔ ناتمام روی دیسک است، یا به مسیر صریحِ «شروع از نو» منتقل شود؟ (تعیین‌کنندهٔ شکل fix برای C1)
2. CLI (`proposal_runner.py`) در MVP سطح پشتیبانی‌شده است یا میراث؟ اگر میراث است، حذفش بهترین ساده‌سازی ناحیه است.
3. بازنشستگی `attempts` در repair: قصد طراحی «بازنشستگی مادام‌العمر» بوده یا باید با موفقیت import یا بازنویسی executor ریست شود؟ (repair_state.json راه نجاتِ مستندنشده)
4. مهاجرت `model_index` به id پایدار — برای D: آیا سناریوی دو-تب در تreat مدل امنیتی حساب شده؟
5. برای D: پیام‌های خطای خام (`❌ {job.error}`) کجا باید به کاتالوگ پیام دوزبانه وصل شوند؟ آیا `_stage_reporter` (regex روی رشتهٔ «[n/m]») با تغییر wording engine ها می‌شکند؟
