# مستند کامل فایل `docs/reviews/zone-3.md`

> تولیدشده در بازبینی عمیق ۴-عاملی LAZARUS · commit 00c699e · tag v5.13.3 · تاریخ 2026-10-16

## ۱) شناسنامه

| ویژگی | مقدار |
|---|---|
| مسیر | `docs/reviews/zone-3.md` |
| تعداد خطوط | ۱۵۸ (wc: ۱۵۹ با خط پایانی) |
| نوع فایل | Markdown — گزارش بازبینی ناحیهٔ ۳ |
| جایگاه در پکیج | گزارش رسمی ایجنت C (چرخهٔ محصول: چت تا build)؛ حاوی «نقشهٔ جریان مرجع مشترک تیم»؛ ورودی پیوست الف-۳ِ TASKS.md |
| خلاصهٔ یک‌خطی | «باهم‌بافته و عموماً صادق، ولی با یک زخم باز و چند دام طراحی» (C1=1، C2=9، C3=8): C1 recompile نابودگر progress، سه کوراه+false positive گیت‌های NameError، quick فقط در compile واقعی، نقشهٔ جریان سرتاسری چت→install |

## ۲) جایگاه در معماری

مهم‌ترین دارایی این گزارش «نقشهٔ جریان (مرجع مشترک تیم)» است (خطوط ۱۶-۹۸): مسیر سرتاسری `POST /api/chat → Session.handle → _idle/_begin → _run_proposal → _review_proposal → _run_blueprint → _review_blueprint → _compile → _review_program → _start_build → executor → toolchain.build → settle(LIVE)` با نام تابع و شماره خط در هر لنگر — دقیقاً همان مأموریت اجباری briefing. این نقشه تا امروز مرجع شناخت پایپ‌لاین است (و فیکس‌های 5.13.1/5.13.2 مستقیماً روی همان لنگرها اعمال شدند: dispatch `_start_blueprint` بر اساس build_depth). یافته‌هایش به T1.3/T3.3/T3.4/T4.1/T4.2/T5.3/T5.4/T3.6/T6.2/T7.11/T2.3 نگاشت شد؛ چند مورد فیکس واقعی شدند (چهار پچ گیت T4.1→#31، test_editor/test_proposal_gates T2.3→#23، کاتالوگ خطا T5.4→#33).

## ۳) وابستگی‌ها (import ها)

Markdown؛ ارجاع‌های مفهومی:

| منبع ارجاع‌شده | نوع | برای چه |
|---|---|---|
| برنچ `review/zone3-C`، baseline 221 @ 9203894 (خط ۳) | نسخه‌بندی | agent-C worktree |
| دامنهٔ ۶ فایل: intake (824)، proposal_engine (1161)، proposal_runner (515)، editor (475)، session (970)، executor (891) ≈ ۴٬۸۳۶ خط | موضوع (خط ۴) | + زنجیرهٔ مصرف‌کننده (toolchain، repair، jobs، config، web/app) |
| `scripts/agent_c_verify.py` | ابزار probe (خط ۱۴۲) | ۱۲ آزمایش T1-T12 — «خارج از repo، کامیت نمی‌شود» |
| compiler_engine.py:1667/1762-1777 | مرجع ناحیهٔ A | C1 و depthها |
| test_session.py:446,643,732؛ test_artifacts.py:102 | شواهد پوشش تست | یافتهٔ C2 پوشش |
| lib.py (ask_ai/extract_json، has_key) | زنجیرهٔ قرارداد | نقشهٔ جریان |
| config.py:163-167، 32-37 | مدرک | model_index و الگوی backup |

## ۴) ثابت‌ها و متغیرهای سطح ماژول

| نام | نوع | مقدار | نقش و اثر |
|---|---|---|---|
| نتیجهٔ ناحیه | شمارش | C1=1، C2=9، C3=8 (خط ۸) | جمع‌بندی |
| حجم دامنه | عدد | ≈۴٬۸۳۶ خط + زنجیرهٔ مصرف‌کننده | DoD |
| MAX_REPAIR_ROUNDS | عدد | ۲ (خط ۴۱ نقشه) | حلقهٔ repair proposal |
| MAX_ATTEMPTS سقف | عدد | ۲ (خط ۱۱۹ — «همان سقف ۲») | گیت attempts executor |
| بودجهٔ repair install | عدد | ۱۵ call (خطوط ۱۲۱، ۱۴۹) | «بودجهٔ repair (۱۵ call)» |
| شمار کال‌های در معرض C1 | عدد زمان‌مند | ~۶۰ call پولی (خط ۱۲ و ۱۱۸) | ریسک recompile |
| واژگان | اعداد | session._YES = ۷۷ واژه، proposal_runner._YES = ۳۹، ۹+۱۳ واژهٔ یک‌طرفه (خط ۱۳۰) | اثبات واگرایی |
| MAX_FILES | عدد | 2000 (خط ۱۳۲) | O(N²) editor |
| آمار | اعداد | ۶/۶ ماژول خط‌به‌خط؛ ~۱۴۵ تابع/کلاس؛ ۱۲ آزمایش اجرایی T1-T12؛ baseline 221/221 (خطوط ۱۴۰-۱۴۴) | DoD |
| probes | لیست | T1-T12: «کوربودن گیت‌ها ×۳، false positive، decorator، extract، نردبان intake، آمادگی، خط مردهٔ goal، واگرایی واژگان، کپی LADDER، مرگ executor.reset» | اثبات‌ها |

## ۵) فهرست کامل بخش‌های سند + خلاصهٔ وفادار هر بخش (هر یافته منتقل شود)

### هدر + دامنه (خطوط ۱-۴)
«برنچ: review/zone3-C • baseline: pytest -q → 221 passed (agent-C worktree، 9203894)»؛ دامنه ۶ فایل ≈ ۴٬۸۳۶ خط + زنجیرهٔ مصرف‌کننده «برای ردیابی قراردادها».

### خلاصهٔ اجرایی (خطوط ۶-۱۴)
«باهم‌بافته و عموماً صادق، ولی با یک زخم باز و چند دام طراحی • C1=1، C2=9، C3=8». سه خطر: (۱) «C1 — کامپایل دوباره، پیشرفتِ پول‌ساخته را نابود می‌کند. "نه" در گیت program و سپس "بله" در گیت blueprint → _compile یک برنامهٔ نو می‌سازد و save_program روی program.json می‌نویسد؛ همهٔ status/attempts/todوی ۶۰ دستورِ اجراشده پاک می‌شود. بدون هشدار، بدون تأیید»؛ (۲) «دو heuristic ضد NameError همان زخمی را که برایش ساخته شده‌اند از سه راه عبور می‌دهند (با اجرا اثبات شد): plain import x.y هیچ‌جا چک نمی‌شود؛ فایل ریشه‌ای از گیتِ importِ مطلق می‌گذرد؛ نامِ فقط-داخل-تابع از گیتِ decorator. و یک false positive اثبات‌شده: from package import submodule درست را FAILED می‌کند»؛ (۳) «هستهٔ quick/standard فقط در compile است؛ پروپوزال و بلوپرینت (طولانی‌ترین مرحله) در هر دو عمق یکسان‌اند — و عمق سوم (demo) از هیچ ورودی قابل دسترس نیست: کد مرده».

### «نقشهٔ جریان (مرجع مشترک تیم)» (خطوط ۱۶-۹۸)
- **مسیر وب (خطوط ۲۰-۹۴):** درخت کامل با خط‌ها: `POST /api/chat (app.py:492) → Session(cfg()).handle (session.py:375) → busy (384) → detect_language (389→intake.py:103) → route by state (394-399) → IDLE → _idle (411) → screen_message (intake.py:284، لوکال رایگان) → _weigh (438→intake.local_readiness:334) → _begin (497) → _ready (366→lib.has_key) → projects.get/set_current (503-504) → _run_proposal (518) → _launch("proposal") (819→jobs.Registry.start:197، Thread) → work(job) (522) → proposal_engine.build_proposal (:921) با ۵ stage: [1/5] build_brief (934→361 → _bind_stack_to_profile:864 "Flask/React/SQLite اجباری")، [2/5] fill_all (ThreadPool 6، 940→528→_fill_section:474)، [3/5] run_gates (943→322→gate_answer:253)، [4/5] audit (947→622؛ cross_check:588 لوکال + pass مدل:670)، [5/5] repair ×MAX_REPAIR_ROUNDS=2 (952→777→_repair_one:723) → save_proposal (atomic+markdown، 965→131→_atomic_write:60) → _settle(PROPOSAL_REVIEW) (542) → _say("proposal_ready") (543)`؛ «GET /api/build/<job_id> (poll) (app.py:542 → job.snapshot jobs.py:115)»؛ «کاربر "بله" → _review_proposal (548) → _run_blueprint (571) → work: load_proposal → [retry: clear_attempts 589-595] → build_blueprint (ناحیهٔ B، 597) → remaining_units? → stuck/partial → settle(PROPOSAL_REVIEW) (621-635) → کامل → settle(BLUEPRINT_REVIEW) (637)»؛ «کاربر "بله" → _review_blueprint (644) → _compile (آفلاین، در request) (659): depth = config.build_depth، غیر از standard/quick → quick (669-671)؛ compiler_engine.compile_blueprint(depth=…) (:1667)؛ save_program ← ⚠ روی program.json می‌نویسد (C1) (678)؛ state=PROGRAM_REVIEW + تعداد فراخوانی (679-684)»؛ «کاربر "بله" → _review_program (690) → _start_build (737) → work: executor.Executor(project, job).run() (747→executor.py:415): _reload_artifacts (resume از دیسک، 428→401)؛ حلقه به ترتیب کامپایلر (442): skip DONE (443)، skip FAILED/FLAWED با attempts≥2 (450-454)، job.stopping فقط بین دستورها (455-457)، _execute (481): CHECKPOINT → _checkpoint (623) [گیت import (ماژول+نام) 646-670 (_missing_local_imports:763، _missing_local_names:845)؛ broken → FAILED + halt (682-695)؛ permanently broken → "passing over" بدون halt (674-689)]؛ VERIFY → _verify (600) «(یک call؛ فلشدن → FLAWED بدون attempts!) (609-612)»؛ EMIT/EXTEND → _emit (508) [assemble → ask → extract_code (533→182) → check_file (534→219)؛ یک retry با _CORRECTION (536-546)؛ _write با فعل درست opcode (556→575؛ editor.create/overwrite/extend)؛ status DONE/FLAWED/FAILED + attempts + todo (548-573)]»؛ «_save بعد از هر دستور → program.json (474)؛ report() (728)»؛ «halted → settle(PROGRAM_REVIEW)+"failed"+"resume" (753-757)؛ pending → "stopped"+"resume" (758-761)؛ کامل → settle(BUILT) → built/built_flawed (763-770)»؛ «کاربر "نصب کن" → _review_built (467) → _matches(_YES) یا _contains_install → _start_install (486→777) → work: lib.use_config → toolchain.build(…, ask=lib.ask_ai) (787-791) → toolchain.build (:284): pip / npm install / npm run build (هرکدام + repair) (353-361→run_with_repair:335)؛ else: runtime.import_check + حلقهٔ همگرایی repair (365-385؛ while not ok and calls_left>0 و هر pass ≥۱ فایل 379-384)؛ runtime.run_tests + repair (392-399)؛ fixer.from_todo (یافته‌های VERIFY) (406-421→repair.py:213)؛ publish → runtime.start → smoke_probe (423-426)؛ program["repairs"] + result{ok,steps,url,repairs} (435-452)»؛ «ok? → settle(LIVE) + fixed از result["repairs"] (799-810)؛ نه → failed + "resume" (792-798)».
- **مسیر CLI (خطوط ۹۶-۹۹):** «proposal_runner.main:468 → run_full_pipeline:296 → collect_description:256 → IntakeSession.feed (intake.py:746) → build_proposal:317 → حلقهٔ review با classify_intent:352→147 و جدول _YES خودش (136) → apply_change:389 → run_blueprint:400. دو پشتهٔ گفتگو، دو جدول بله/خروج، دو نردبان تشویق — وابسته و واگرا (اثبات در C3-2)».
- **«قرارداد result["repairs"] (مأموریت ۲)» (خطوط ۱۰۱-۱۰۳):** «تولید: toolchain.build مقدار repairs[name] = fixer.run(check) می‌گذارد؛ خروجی Repair.run همیشه {ok, rounds, fixed: list, reason} است (repair.py:188-211) و from_todo هم {ok, fixed, considered, skipped} (repair.py:250). مصرف‌کننده: session.py:800-804 فقط outcome.get("fixed") را می‌خواند — قرارداد فعلی سالم است (برخلاف حالت‌های None که docstring hazard می‌دید، خط 435-441 toolchain هنگام نوشتن program.json خودش non-dict را نرمال می‌کند). نکتهٔ واقعی زخم جای دیگر است: اگر وسط install استثنا بلند شود (مثلاً از runtime.*)، هیچ repairsی به مصرف‌کننده نمی‌رسد؛ کل result جای پیام فرمت‌شده را می‌گیرد و متن خام استثنا از راه jobs._run (jobs.py:224-231) → poll: ❌ {job.error} (app.py:587-589) به کاربر می‌رسد».
- **«استثنای خامی که هنوز به کاربر می‌رسد» (خطوط ۱۰۵-۱۱۲):** جدول ۴ مسیر: «کارِ پس‌زمینه استثنا بلند کند: jobs.py:224-231 → app.py:587-589 — ❌ {str(exc)} — متن انگلیسیِ خام ("failed after 4 attempts: HTTP 429: …"، "no usable program at …")»؛ «هر استثنای دیگر در Session.handle (از جمله _compile در request): app.py:515-519 — ❌ خطا: {e} — کچ‌آل با هیچ errorhandler سراسری (rg: هیچ)»؛ «/api/fetch-models و /api/test-model: app.py:611-612, 657-658 — str(e) خام خطای شبکه»؛ «AIError وسط build: executor.py:468-473 re-raise — بدون پیام "resume" فرمت‌شدهٔ session.py:753؛ کاربر باید از hint صفحه (باز-بارگذاری → resume_hint session.py:700) بفهمد».

### جدول یافته‌ها (خطوط ۱۱۴-۱۳۶) — ۱۸ ردیف
- **C1 session.py:644-646, 659-684; compiler_engine.py:1762-1777 (recompile)** — «"نه" گیت program → state=BLUEPRINT_REVIEW (694)؛ "بله" بعدی → _compile برنامهٔ نو و save_program روی همان program.json؛ همهٔ status/attempts/note/todوی دستورهای اجراشده (تا ~۶۰ call پولی) بی‌صدا پاک می‌شود؛ executor.reset (که همین کار را می‌کند) فقط در تست صدا می‌شود و این مسیر همان اثر را با UI دارد — کاربر فکر می‌کند "رفرش" است، در واقع پاک‌سازی است»؛ پیشنهاد: «اگر برنامهٔ موجود status!=pending دارد، statuses را با کلید addr merge کن یا صریحاً بپرس "شروع از نو؟"».
- **C2 executor.py:609-612 vs 61-66 (_verify بدون attempts)** — «reply غیر JSON فقط FLAWED؛ attempts هرگز زیاد نمی‌شود؛ دستور VERIFY خراب در هر resume دوباره ۱ call می‌سوزد — تنها مسیری که از MAX_ATTEMPTS فرار می‌کند»؛ پیشنهاد: attempts += 1 با همان سقف ۲.
- **C2 repair.py:351-355, 401-402, 149-155 (attempts دائمی)** — «attempts پر-فایل دائمی و persist؛ با موفقیت reset نمی‌شود و بازنویسی بعدیِ همان فایل توسط executor هم پاک نمی‌کند؛ فایلی که دوبار پاسخ بد گرفته تا ابد غیرقابل‌repair است؛ راه نجات (حذف .lazarus/repair_state.json) هیچ‌جا مستند نیست»؛ پیشنهاد: نسخه‌دار با timestamp/شماره build؛ موفقیت نصف/صفر کند.
- **C2 executor.py:757-809 (T1/T2) (گیت import کور)** — «regexها فقط from X import Y می‌بینند → plain import backend.x.y هیچ‌جا چک نمی‌شود؛ برای فایل ریشه‌ای (package=""→project_pkg="") هر import مطلق skip می‌شود؛ دقیقاً کلاس NameError/ModuleNotFoundError که گیت برایش ساخته شد، تا pip install/import_check می‌رود و بودجهٔ repair (۱۵ call) را می‌سوزاند»؛ پیشنهاد: الگوی `^\s*import\s+X(\.Y)+` + ریشهٔ package از writes پروفایل.
- **C2 executor.py:845-883 (T3) (false positive)** — «_missing_local_names فقط نام‌های __init__.py را می‌بیند → from backend import services درست (submodule) را "missing" اعلام؛ false positive → FAILED بی‌گناه → halt → retry و repair برای کدی که کار می‌کرد»؛ پیشنهاد: editor.exists(target + ".py").
- **C2 executor.py:265-306 (T4) (decorator)** — «_undefined_decorators نامی که فقط داخل تابع bind شده را می‌پذیرد (app = Flask(...) داخل create_app)؛ @app.route در سطح ماژول با parse موفق رد می‌شود و در اولین import می‌میرد»؛ پیشنهاد: bindهای سطح ماژول.
- **C2 session.py:895-909 vs proposal_engine.py:339-358 (T9)** — «_describe_proposal خط core_goal/goal را می‌خواند که در _BRIEF_KEYS نیست (کد مرده)؛ one_liner و core_features هم هرگز نشان داده نمی‌شوند؛ کاربر در مهم‌ترین گیت فقط name/type/language/audit می‌بیند»؛ پیشنهاد: خلاصه = one_liner + ۴ feature اول.
- **C2 app.py:614-658, 690-717, 730-741; config.py:163-167 (model_index)** — «تست/فعال‌سازی با stale index مدل اشتباه را برمی‌دارد؛ /api/remove-model با ایندکس نامعتبر بی‌صدا no-op و {"ok": True}؛ model_index=true (bool) ایندکس ۱ است؛ "مدل حذف‌شده" از دید کاربر = فعال‌سازی بی‌صدای کلید/URL اشتباه برای buildهای بعدی؛ remove ناموفق در UI موفق جلوه می‌کند»؛ پیشنهاد: id پایدار (hash name+url)؛ 404 برای remove ناموفق؛ ردّ bool.
- **C2 app.py:517-519, 587-589, 611-612, 657-658 (چهار مسیر استثنای خام)** — «هیچ errorhandler سراسری؛ متن انگلیسیِ traceback-مانند در محصول فارسی‌زبان»؛ پیشنهاد: ترجمهٔ bounded (AIError/ExecutionError/CompileError) + errorhandler(500).
- **C2 compiler_engine.py:1703-1732 vs session.py:167/222 (مأموریت ۴)** — «quick/standard فقط در _select_frontend/admin/release و publish (toolchain.py:226-227) واقعی است؛ پروپوزال (۵ stage) و بلوپرینت — که پیام خودِ سیستم می‌گوید "طولانی‌ترین مرحله" — در هر دو عمق یکسان‌اند؛ depth="demo" (1707-1720) از هیچ ورودی قابل دسترس نیست (session فقط standard/quick؛ compiler_runner.py:320 بدون depth)»؛ پیشنهاد: «انتظارات را در UI صادقانه بگو ("نیمهٔ دوم سریع می‌شود")؛ demo را حذف یا وصل کن».
- **C2 پوشش تست** — «editor.py صفرِ رفتار محض؛ proposal_engine gates/audit/apply_change صفر؛ intake.IntakeSession صفرِ مستقیم؛ proposal_runner کل فایل صفر (rg گذر ۵)؛ rollback/undo/revert_to/symlink/journal-corrupt/MAX_FILES هیچ تستی ندارند؛ gate_answer/run_gates/cross_check/apply_change/render_markdown/load_proposal فقط mock (test_session.py:446,643,732؛ test_artifacts.py:102)»؛ «editor بزرگ‌ترین وعدهٔ ایمنی پروژه را می‌دهد (confined/atomic/write-once/reversible) و هیچ رفتارش اثبات‌شده نیست»؛ پیشنهاد: test_editor.py و test_proposal_gates.py.
- **C3 executor.py:886-891** — «executor.reset فقط در tests/test_executor.py:143 صدا می‌شود — تولید-مرده»؛ حذف یا استفاده در مسیر recompile.
- **C3 session.py:53,98-104 vs intake.py:535 (T10/T11)** — «session._LADDER کپیِ حرف‌به‌حرف intake؛ session._YES (۷۷) و proposal_runner._YES (۳۹) با ۹+۱۳ واژهٔ یک‌طرفه واگرا؛ دو جدول پیام جدا؛ رفتار "بله" در CLI و وب فرق می‌کند»؛ پیشنهاد: ماژول واژگان مشترک.
- **C3 editor.py:38** — «import خصوصی _atomic_write از proposal_engine (engine ← module وارونه)»؛ به core منتقل شود.
- **C3 editor.py:285-286, 200-209** — «_check_room برای هر فایل نو کل درخت را می‌پیماید → O(N²) تا MAX_FILES=2000؛ فقط CPU لوکال، ولی بی‌دلیل»؛ شمارندهٔ کش.
- **C3 session.py:249-251 vs 488-490, 394-399** — «پیام install_gate می‌گوید "برای پروژهٔ جدید گفتگوی تازه شروع کنید" ولی state=LIVE به _idle می‌افتد و همان‌جا brief جدید می‌پذیرد؛ دروغ کوچک UI»؛ یکی عوض شود.
- **C3 session.py:562-563** — «هر یادداشت revision به description چسبانده می‌شود، بی‌سقف؛ description بلندبه‌بلند در پرامپت‌های بعدی تزریق می‌شود»؛ سقف کاراکتر.
- **C3 proposal_engine.py:82-91** — «load_proposal روی JSON خراب بی‌صدا blank برمی‌گرداند (بدون backup)؛ پروپوزال خراب = از دست رفتن سند + confirmedها؛ مقایسه کن با config.py:32-37 که backup می‌گیرد»؛ `.broken` backup.
- **C3 executor.py:424+429, 522-529+536-546** — «fetch دوبارهٔ instructions؛ وقتی note از قبل بوده، _CORRECTION دوتر در پرامپت retry می‌نشیند»؛ پاک‌سازی جزئی.

### «آمار خوانش» (خطوط ۱۳۸-۱۴۴)
«۶/۶ ماژول (خط‌به‌خط کامل: 4,836 خط) + زنجیرهٔ قرارداد: toolchain.py (453) و repair.py (526) کامل، jobs.py (253) و config.py (210) کامل، app.py (مسیرهای /api/chat، poll، مدل‌ها، templates JS)، lib.py (ask_ai/extract_json)، compiler_engine.py (compile_blueprint)»؛ «~۱۴۵ تابع/کلاس»؛ «۱۲ آزمایش اجرایی (T1-T12: کوربودن گیت‌ها ×۳، false positive، decorator، extract، نردبان intake، آمادگی، خط مردهٔ goal، واگرایی واژگان، کپی LADDER، مرگ executor.reset) — اسکریپت: scripts/agent_c_verify.py خارج از repo»؛ «ادعاهای "کد مرده" با شمارش فراخواننده: demo (فقط تعریف، rg=2 در خود فایل)، executor.reset (۱ فراخواننده = test)، core_goal/goal (صفر در _BRIEF_KEYS)، errorhandler (صفر)»؛ «baseline: 221/221 passed پس از خوانش».

### «پیشنهاد ساده‌سازی MVP» (خطوط ۱۴۶-۱۵۰)
(۱) «حفظ progress در recompile (بهای C1) — merge statuses با کلید addr در save_program/_compile، یا قفل recompile وقتی برنامهٔ ناتمام روی دیسک است. ~۲۰-۳۰ خط + ۲ تست. تنها باگِ نابودکنندهٔ کار پولیِ ناحیه بسته می‌شود»؛ (۲) «بستن سه کوراه + یک false positive گیت‌های import/decorator (۴ پچ اثبات‌شده در T1-T4) — هر پچ <۱۰ خط و بدون API. کلاس NameError قبل از pip install گرفته می‌شود؛ بودجهٔ repair ۱۵-call برای باگ‌های واقعی می‌ماند»؛ (۳) «یک‌پارچه‌سازی پشتهٔ گفتگو — یا proposal_runner را freeze/حذف کن، یا واژگان (YES/NO/LADDER/canned) را در یک ماژول مشترک جمع کن. ~۵۰۰ خط. رفتار "بله" یک‌دست می‌شود».

### «سؤال‌های باز» (خطوط ۱۵۲-۱۵۸)
پنج سؤال: (۱) «recompile در گیت blueprint اصلاً ممکن باشد وقتی برنامهٔ ناتمام روی دیسک است، یا مسیر صریحِ "شروع از نو"؟ (تعیین‌کنندهٔ شکل fix برای C1)»؛ (۲) «CLI (proposal_runner.py) در MVP پشتیبانی‌شده است یا میراث؟ اگر میراث است، حذفش بهترین ساده‌سازی ناحیه است»؛ (۳) «بازنشستگی attempts در repair: قصد طراحی بوده یا باید ریست شود؟ (repair_state.json راه نجاتِ مستندنشده)»؛ (۴) «مهاجرت model_index به id پایدار — برای D: آیا سناریوی دو-تب در تreat مدل امنیتی حساب شده؟» [غلط تایپی «تreat» به‌جای threat]؛ (۵) «برای D: پیام‌های خطای خام کجا به کاتالوگ پیام دوزبانه وصل شوند؟ آیا _stage_reporter (regex روی رشتهٔ "[n/m]") با تغییر wording engineها می‌شکند؟».

## ۶) پوشش ترتیبی فایل (هیچ بازه‌ای جا نیفتد)

| خطوط | چه چیزی هست | چرا لازم است |
|---|---|---|
| ۱-۴ | هدر برنچ/baseline/دامنه | نسخه‌بندی |
| ۶-۱۴ | خلاصهٔ اجرایی + ۳ خطر | قضاوت کلان |
| ۱۶-۹۸ | نقشهٔ جریان کامل (وب ۲۰-۹۴، CLI ۹۶-۹۹) | مأموریت اجباری — مرجع مشترک تیم |
| ۱۰۱-۱۰۳ | قرارداد result["repairs"] | مأموریت ۲ (زخم NameError) |
| ۱۰۵-۱۱۲ | جدول ۴ مسیر استثنای خام | مأموریت ۳ (رفتار خطا به کاربر) |
| ۱۱۴-۱۳۶ | جدول ۱۸ یافته (۱ C1 + ۱۰ C2 + ۸ C3) | محتوای اصلی |
| ۱۳۸-۱۴۴ | آمار خوانش + ۱۲ probe | DoD |
| ۱۴۶-۱۵۰ | سه MVP | ورودی تصمیم |
| ۱۵۲-۱۵۸ | پنج سؤال باز | مواد جلسه |

## ۷) بازبینی سخت‌گیرانه

- **خط ۱۲ و ۱۱۸ — «~۶۰ call پولی»: عدد زمان‌مند (وابسته به اندازهٔ blueprint آن دوره)؛ بدون «~»-فهمی می‌تواند بیش‌برآورد امروز باشد؛ ولی صیغهٔ تقریبی دارد (قبول).**
- **خط ۱۵۷ — «تreat»: غلط تایپی threat (C3).**
- **خط ۱۲۸ — شمارش C2 در خلاصه «C2=9» در برابر جدول که ۱۰ ردیف C2 دارد (به‌علاوهٔ ردیف پوشش تست):** شمارش جدول: C1=1؛ C2 ردیف‌ها: _verify، repair، گیت import، false positive، decorator، _describe_proposal، model_index، استثنای خام، quick/demo، پوشش تست = ۱۰ ردیف؛ خلاصه می‌گوید ۹. TASKS الف-۳ هم «C2=9» ثبت کرده (۲ یافتهٔ ZC-10 دو تسک‌مقصد دارد). احتمال ادغام دو یافته در شمارش — تناقض شمارشی جزئی (C3).
- **خط ۵۴ — «_run_blueprint … session.py:571» و خط ۲۲ «session.py:375»: این شماره‌ها مربوط به نسخهٔ 970-خطی آن دوره‌اند؛ در commit فعلی (۱۳۵۳ خط) جای توابع جابه‌جا شده — نقشهٔ جریان برای خوانش کد فعلی باید با شماره‌های جدید به‌روز شود (طبیعت زمان‌مند نقشه؛ به‌عنوان C3 ثبت می‌شود چون سند خودش را «مرجع مشترک» می‌نامد).**
- **خط ۹۸ — «دو نردبان تشویق»: _LADDER — بعداً T7.2 (PR #44) واژگان مشترک ساخت؛ وضعیت فعلی از کد قابل تأیید است (فایل‌های گیت).**
- **هم‌پوشانی با crosscheck (XC-1..XC-15): سازگار؛ «نعم» در crosscheck C1 شد ولی اینجا فقط C3 واگرایی واژگان ثبت شده — crosscheck شدت را بالا برد (فرایند درست: شدت‌بالا شدن با دلیل جدید).**
- سایر موارد: یافت نشد.

## ۸) اتصال‌ها

- **چه چیزهایی به آن ارجاع می‌دهند:** `docs/TASKS.md` (پیوست الف-۳: ZC-1..ZC-19؛ تسک‌های T1.3/T2.3/T2.4/T3.3/T3.4/T3.6/T4.1/T4.2/T4.3/T5.3/T5.4/T6.1/T6.2/T7.2/T7.3/T7.10/T7.11)؛ `crosscheck-A.md` (اجماع ۱ و ۶؛ یافته‌های یکتای C؛ آمار §۱)؛ `REVIEW_PLAN.md` (ناحیهٔ ۳ — نقشهٔ جریان اجباری). در `src/`/`tests/` هیچ.
- **چه چیزهایی را ارجاع می‌دهد:** session.py (ده‌ها لنگر 167/222/249-251/366/375/384/389/394-399/411/438/467/486/488-490/497/503-504/517-542/548/562-563/571/589-595/597/621-635/637/644-684/690/694/700/737/747/753-770/777/787-810/819/841/895-909)، app.py (492، 515-519، 542، 587-589، 611-612، 614-658، 657-658، 690-717، 730-741)، intake.py (103، 284، 334، 535، 746)، proposal_engine.py (82-91، 131، 253، 317، 322، 339-358، 352، 389، 400، 474، 528، 588، 622، 670، 723، 777، 921، 934-965)، editor.py (38، 200-209، 285-286)، executor.py (61-66، 265-306، 401، 415، 424+429، 428، 442-457، 468-473، 481، 508، 522-573، 600-612، 623، 646-695، 728، 736، 757-809، 845-883، 886-891)، proposal_runner.py (136، 147، 256، 296، 317، 352، 389، 400، 468)، toolchain.py (226-227، 284، 335، 353-361، 365-385، 392-399، 406-421، 423-426، 435-452)، repair.py (149-155، 188-211، 213، 250، 351-355، 401-402)، jobs.py (115، 137، 188، 197، 224-231)، config.py (32-37، 163-167)، lib.py (has_key، ask_ai، extract_json)، compiler_engine.py (1667، 1703-1732، 1762-1777)، compiler_runner.py:320، test_session.py (446، 643، 732)، test_artifacts.py:102، test_executor.py:143، scripts/agent_c_verify.py.
- **سرنوشت:** C1 → T1.3 (باز — بعداً سطح ریسک با فیکس 5.13.1 تغییر کرد)؛ ۴ پچ گیت → T4.1 ✅ (#31) + T4.2 ✅ (#34)؛ VERIFY → T3.3 ✅ (#27)؛ test_editor/gates → T2.3 ✅ (#23)؛ کاتالوگ خطا → T5.4 ✅ (#33)؛ واژگان → T7.2 ✅ (#44)؛ _describe_proposal → T7.11 ✅ (#47).
