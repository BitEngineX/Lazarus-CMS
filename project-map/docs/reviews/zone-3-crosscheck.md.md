# مستند کامل فایل `docs/reviews/zone-3-crosscheck.md`

> تولیدشده در بازبینی عمیق ۴-عاملی LAZARUS · commit 00c699e · tag v5.13.3 · تاریخ 2026-10-16

## ۱) شناسنامه

| ویژگی | مقدار |
|---|---|
| مسیر | `docs/reviews/zone-3-crosscheck.md` |
| تعداد خطوط | ۷۹ (wc: ۸۰ با خط پایانی) |
| نوع فایل | Markdown — بازخوانی مستقل ناحیهٔ ۳ توسط ایجنت A |
| جایگاه در پکیج | جفتِ نقد `zone-3.md`؛ ورودی پیوست الف-۶ِ TASKS.md؛ منبع دو C1 جدید («نعم» عربی و تأکید توقف) |
| خلاصهٔ یک‌خطی | «سالم‌ترین ناحیهٔ محصول اما با دو دروغ/شکاف کاربری فعال» (C1=2، C2=7، C3=6): نقشهٔ جریان ۱۳گامی جدولی با ورودی/خروجی، زنجیرهٔ ضد NameError، probeهای ۳گانه، و مأموریت quick-vs-standard با جدول ۴بخشی تفاوت واقعی |

## ۲) جایگاه در معماری

این گزارش همان ناحیهٔ ۳ را مستقلاً خوانده و سه اثر متمایز گذاشته: (۱) نقشهٔ جریانِ جدولیِ ۱۳ گام با ستون ورودی/خروجی — دقیق‌تر از نسخهٔ zone-3.md و داور نهایی «کجا quick تفاوت دارد»؛ (۲) کشف C1 «نعم» عربی (`intake.py:525,528` vs `session._YES`) که کلاس جدیدی از باگ واژگان دوگانه را باز کرد و مستقیماً به T2.4 (تست جدولی) و T7.2 (ماژول واژگان مشترک، PR #44) تبدیل شد؛ (۳) اثبات probe-2 با ۹ درخواست HTTP واقعی روی `create_app` برای قرارداد شل `model_index` که T5.3 شد. اثر تاریخی مهم دیگر: «نکتهٔ روش» (خط ۶۴) — باز-اثبات ادعاهای Task 6 دستورالعمل نجات که «سه مورد اول درست‌اند؛ دو مورد درست اما با شکاف‌های جدید».

## ۳) وابستگی‌ها (import ها)

Markdown؛ ارجاع‌های مفهومی:

| منبع ارجاع‌شده | نوع | برای چه |
|---|---|---|
| `crosscheck-A.md` | پیوند (خط ۳) | محل حل تناقض با گزارش اصلی |
| برنچ `review/zone3-C` | قیاس (خط ۳) | گزارش اصلی ایجنت C |
| دامنهٔ ۶ فایل + ۷ فایل پیوندی (toolchain، repair، jobs، runtime، projects، app.py، config) | دامنه (خط ۵) | ردیابی قراردادها |
| `create_app` (web/app.py) | بستر probe 2 | «۹ درخواست واقعی HTTP» |
| STAGE_COUNT=10 (blueprint_engine.py:2029)، MAX_REPAIR «سقف کل ۱۵ کال (repair.py:58)» | اعداد کد | نقشهٔ جریان |
| settings.html:119 | مدرک label «~5 min» | یافتهٔ quick |
| pyproject.toml:22-24 | مدرک | proposal_runner در پکیج |
| Task 6 (دستورالعمل نجات) | مرجع فرایند (خط ۶۴) | باز-اثبات ادعاها |

## ۴) ثابت‌ها و متغیرهای سطح ماژول

| نام | نوع | مقدار | نقش و اثر |
|---|---|---|---|
| نتیجهٔ ناحیه | شمارش | C1=2، C2=7، C3=6 (خط ۹) | جمع‌بندی |
| STAGE_COUNT | عدد | ۱۰ (خط ۱۲، ۳۲) | طول blueprint |
| سقف repair کل | عدد | ۱۵ کال (repair.py:58 — خط ۳۸) | حلقهٔ همگرایی |
| ThreadPool proposal | عدد | ۶ (خط ۳۰) | fill_all |
| token-bucket چت | عدد | 10/min (خط ۲۴) | api_chat |
| سقف پرسش _weigh | عدد | ۲ پرسش بعد build اجباری (خط ۲۷) | idle |
| probes | ۳ عدد | probe 1: ۶ کیس گیت‌ها؛ probe 2: ۹ درخواست HTTP؛ probe 3: توقف‌نشدنی بودن blueprint | خط ۶۲ |
| آمار | اعداد | 6/6 ماژول (~4,840 خط) + ۷ فایل پیوندی؛ ~۱۲۰ تابع؛ ۱۶ ادعای اجرایی + ~۲۰ rg؛ baseline 221 قبل/بعد (خط ۶۲) | DoD |
| تعداد روت app.py | عدد | «همهٔ ۲۴ route» (خط ۶۲) | پوشش خوانش |

## ۵) فهرست کامل بخش‌های سند + خلاصهٔ وفادار هر بخش (هر یافته منتقل شود)

### هدر + یادداشت (خطوط ۱-۵)
عنوان «بازخوانیِ مستقل و موازی ناحیهٔ 3» + دامنهٔ ۶ فایل + ۷ فایل پیوندی برای «ردیابی قراردادها».

### خلاصهٔ اجرایی (خطوط ۷-۱۶)
«سالم‌ترین ناحیهٔ محصول اما با دو دروغ/شکاف کاربری فعال • C1=2، C2=7، C3=6». سه خطر: (۱) «توقف فقط برای build/install واقعی است. در طول proposal و blueprint (بلندترین مرحله، STAGE_COUNT=10) هیچ‌کدوم job.stopping را نمی‌بینند؛ دکمهٔ توقف برای این مراحل تئاتر است و "متوقف شد" می‌گوید در حالی که کال‌ها خرج می‌شوند (probe 3)»؛ (۲) «intake به کاربر عربی می‌گوید "نعم" بنویس و gateهای وب همان کلمه را نمی‌فهمند — در گیت پروپوزال، "نعم" به‌عنوان درخواست تغییر تفسیر می‌شود و یک job تعمیر واقعی با خرج API راه می‌اندازد. CLI همان کلمه را می‌فهمد؛ واژگان دو نسخهٔ واگرا دارد»؛ (۳) «دو heuristic ضد NameError پنج کلاس خطای واقعی را از دست می‌دهند (بدنهٔ تابع، سطح ماژول، star-import، دکوراتور تو در تو، JSX) — کلاس B فقط بعد از پایان کل build توسط runtime.import_check دیده می‌شود (probe 1)». خبر خوب: «resume واقعاً وجود دارد و محکم است، زخم NameError از جنس قبلی (آبشار بی‌پایان) بسته شده، و قرارداد result["repairs"] بین toolchain.build و session._start_install سازگار است».

### «نقشهٔ جریان چت → proposal → blueprint → build (اجباری)» (خطوط ۱۸-۳۸)
جدول ۱۳ گام با ستون «مرحله | تابع/محل | ورودی | خروجی»: (۱) ورود پیام: `POST /api/chat → api_chat (app.py:492)؛ CSRF (app.py:276-297)، token-bucket 10/min (92-93,504)؛ خروجی: Session.handle در 516؛ هر استثنای خام → ❌ خطا: {e} با 500 (517-519)»؛ (۲) ماشین‌حالت: handle (375-405)، busy-check (384-387)، مسیریابی state (394-399)؛ payload استاندارد `{response,status,state,files,job}` (344-357)؛ (۳) idle — طبقه‌بندی محلی: _idle (411-436) → intake.screen_message (intake.py:284-331، بدون API)؛ نردبان _LADDER (53,426-432)؛ خروجی kind: greeting/about/…/signal/force/quit؛ (۴) توزین پیام مبهم: _weigh (438-465) → intake.local_readiness (334-349)؛ «سقف ۲ پرسش بعد build اجباری (459-463)»؛ (۵) ساخت پروژه: _begin (497-516) → projects.get (175)، set_current (206)؛ «ذخیرهٔ session.json قبل از thread (832)»؛ (۶) اجرای job: _launch (819-839) → jobs.Registry.start (183-199؛ «فقط یک job هم‌زمان، 186-190»)؛ poll با GET /api/build/<id> (542-591)؛ (۷) proposal: work (522-544) → build_proposal (921-966): build_brief (361) → fill_all (528، ThreadPool=6) → run_gates (322) → audit (622) → حلقهٔ repair ×2 (952-961) → save_proposal (131)؛ «گام‌ها با _stage_reporter به progress bar (857-884)»؛ خروجی: proposal.json schema-2؛ _settle(PROPOSAL_REVIEW) (542)؛ (۸) گیت پروپوزال: _review_proposal (548-565): «بله→blueprint؛ نه→nudge؛ هر چیز دیگر = تغییر → apply_change (974-1096) (brief به‌روز، فقط پاسخ‌های affected بازنویسی، confirmed ریست 1088-1089)»؛ (۹) blueprint: _run_blueprint (571-642) → build_blueprint (2032)؛ «retry واحدهای written-off (581-595 + clear_attempts:230)؛ استثنا → _settle(PROPOSAL_REVIEW) قابل-resume (603-613)؛ نیمه‌کاره → blueprint_partial/blueprint_stuck (621-635 + exhausted_units:211)»؛ (۱۰) compile (درون-درخواست، آفلاین): _review_blueprint (644-653) → _compile (659-684): «خواندن build_depth (669-671) → compile_blueprint (compiler_engine.py:1667-1789) → save_program (101)؛ CompileError گرفته می‌شود (675-677)»؛ خروجی program.json + PROGRAM_REVIEW + «شمارش کال‌های پیشِ رو (679-684)»؛ (۱۱) build: _review_program (690-698) → _start_build (737-775) → Executor.run (415-479): «CHECKPOINT (623-697) / VERIFY (600-621) / EMIT (508-573): assembler.assemble (assembler.py:955) → lib.ask_ai (lib.py:223) → extract_code (182) → check_file (219) → نوشتن اتمیک در Editor → _save بعد از هر دستور (474)؛ AIError → save + re-raise (468-473)»؛ report (728-748)؛ «halted/pending → PROGRAM_REVIEW + پیام resume (753-761)؛ کامل → BUILT (763)»؛ (۱۲) install: _review_built (467-491؛ «فعل نصب در هر جای پیام → install، 130-146») → _start_install (777-813) → toolchain.build (284-452): «pip → npm install → npm run build با run_with_repair (335-351) → runtime.import_check (runtime.py:271-310) + حلقهٔ همگرایی "تا وقتی هر گذر فایلی را تعمیر کند و بودجه باشد" (379-384) → run_tests (runtime.py:333-373) → Repair.from_todo (repair.py:213-251) → publish (toolchain.py:209-257) → runtime.start + smoke probe؛ نتیجهٔ per-step در result["repairs"] (451؛ نوشتن در program.json 435-442)»؛ مصرف‌کنندهٔ repairs در session.py:800-804 → پیام «repaired»؛ _settle(LIVE)؛ (۱۳) جمع‌کردن پاسخ‌ها: api_build (542-591؛ «snapshot + نتیجهٔ نهایی، dedupe با _remember_once»)؛ _collect_finished (338-353)؛ «بعد از restart: job 404 ولی resume_hint از Session.resume_hint (700-720) روی /api/chat-history (743-763)».
**«زنجیرهٔ ضد NameError (نقشهٔ فرعی)» (خط ۳۸):** «check_file (executor.py:219-262؛ parse + _undefined_decorators:265-306) → گیت import/name در CHECKPOINT (_missing_local_imports:763-809 + _missing_local_names:845-883) → بعد از build کامل: runtime.import_check (runtime.py:271) → _blame (repair.py:277-333؛ «مالک نام، نه importer») → _rewrite (359-424؛ «با assertions دستور اصلی، بودجهٔ ۲ تلاش per-file، شمارش فقط reply واقعی:401») → حلقهٔ همگرایی toolchain.py:379-384 (سقف کل ۱۵ کال repair.py:58)».

### «یافته‌ها» (خطوط ۴۰-۵۸) — ۱۵ ردیف
- **C1 session.py:841-847 + app.py:527-540 + chat.html:292 (توقف)** — «دکمهٔ توقف برای همهٔ jobها نمایش داده می‌شود ولی فقط executor (455) و toolchain (343,357) سیگنال را poll می‌کنند؛ rg "stopping" src/lazarus/engine/ فقط یک رشتهٔ لاگ (blueprint_engine.py:2135) — proposal/blueprint هرگز متوقف نمی‌شوند. probe 3 اجرا شد: فلگ ست شد، هر ۳۰ واحد "اجرا" شد و job کامل با state=stopped تمام شد»؛ «کاربر در طولانی‌ترین مرحله "متوقف شد" می‌بیند (session.py:206) ولی کار ادامه دارد و پول می‌سوزد»؛ پیشنهاد: stop-event به دو engine یا «UI دکمه را فقط برای build/install نشان دهد».
- **C1 intake.py:525,528 vs session.py:60-77 («نعم»)** — «intake در جدول عربی می‌گوید "اكتب «نعم» للتأكيد" ولی session._YES «نعم» ندارد (rg: صفر hit در session.py)؛ _matches (107-123) رد می‌شود → در _review_proposal (554-565) "نعم" = درخواست تغییر → job واقعی apply_change با خرج API و ریست confirm؛ CLI همان کلمه را می‌فهمد (proposal_runner.py:142)»؛ «باگ فعال برای مخاطب عربی‌زبان که خودِ intake آن را هدایت کرده؛ خرج پولی و چرخهٔ بی‌پایان؛ نمودِ زندهٔ واژگان دوگانه»؛ پیشنهاد: ماژول مشترک + تست جدولی («اكتب X در canned ⟹ X ∈ _YES»).
- **C2 executor.py:265-306, 763-809, 845-883 (۵ کلاس NameError)** — «probe 1 (اجرا شد): (A) نام تعریف‌نشده در بدنهٔ تابع، (B) نام تعریف‌نشده در سطح ماژول (bp = admin_blueprint)، (C) star-import (from backend.services import * → نامِ importشده هیچ‌جا چک نمی‌شود، 878-880)، (E) دکوراتور روی def تو در تو (گیت فقط tree.body را می‌گردد :296)، (F) import JSX (برای .jsx هیچ گیت parse/contentای نیست)»؛ «کلاس A تا لحظهٔ request کاربر دیده نمی‌شود (smoke_probe فقط /__alive)؛ کلاس B فقط بعد از پایان پرداختِ کل build توسط import_check»؛ پیشنهاد: گیت سطح ماژولِ B ارزان؛ «برای A حداقل importهای درون-تابعی را به گیت نام‌ها اضافه کنید».
- **C2 editor.py:19-21, 350-432 (undo مرده)** — «کل لایهٔ reversibility (undo/rollback/revert_to/mark/delete) در کد محصول صفر فراخواننده دارد — فقط engine/test_runner.py:1187-1244. rg … خارج از test_runner/editor: بدون نتیجه. در عوض هزینهٔ journal + backup + prune روی هر write پرداخت می‌شود (228-254,288-293) و docstring ادعا می‌کند "build خراب‌شده در فایل ۴۱ با rollback برطرف می‌شود، نه با دست"»؛ «نه هیچ halt به rollback می‌رسد، نه import_check فایل‌ها را برمی‌گرداند (repair رو به جلو overwrite می‌کند)؛ ~۱۵۰ خط انتزاع مرده + docstring وعده‌دار»؛ پیشنهاد: «یا یک فراخوانی واقعی: در Executor.run هنگام halted، rollback تا mark() شروع section؛ یا حذف undo/rollback/mark/revert_to/delete و نگاه داشتن journal صرفاً به‌عنوان ledger».
- **C2 repair.py:351,137-163 (retirement ابدی)** — «attempts >= 2 در .lazarus/repair_state.json persist می‌شود و هیچ مسیر کدی آن را پاک نمی‌کند (rg روی repair/session/toolchain: فقط load/save/increment)»؛ «دو شکست در یک بحران موقت یعنی آن فایل تا ابد در هر install آیندهٔ همین پروژه از repair محروم؛ راه‌حل کاربر (دست‌کاری JSON) هیچ‌جا مستند نشده»؛ پیشنهاد: TTL/ریست با build موفق/متد documented reset_repairs.
- **C2 app.py:627-635, 701-708 + :210-223 (model_index شل)** — «probe 2 (اجرا شد روی app واقعی): {"model_index": true} → isinstance(True, int) برقرار → مدل شمارهٔ ۱ فعال شد (config نهایی = provider-c)؛ "0" و 1.0 → سقوط بی‌صدا به مدل/کلید فعال (دقیقاً همان "تست کلید اشتباه" که کامنت :623-626 ادعا می‌کند قرارداد آن را کشته)؛ saved.get("key") or api_key (634) کلید خالیِ مدل ذخیره‌شده را با کلید فعال جایگزین می‌کند»؛ پیشنهاد: «isinstance(idx, int) and not isinstance(idx, bool)؛ خطای صریح نه fallback؛ or با if "key" in saved».
- **C2 compiler_engine.py:1703-1732 vs blueprint_engine.py:2029 (quick جدولی)** — «quick واقعاً کوتاه‌تر است اما فقط در compile+install. جدول تفاوت واقعی: (۱) proposal: هیچ تفاوتی — build_proposal پارامتر depth ندارد (921-924)؛ (۲) blueprint: هیچ تفاوتی — build_blueprint depth نمی‌گیرد و rg "depth" → خالی؛ کل طراحی (شامل screens/admin که در quick هرگز compile نمی‌شوند) خرج کال می‌شود؛ (۳) compile: quick بخش‌های frontend/admin/release را حذف و فایل‌های fs:frontend/* را می‌ریزد و tests را نگه می‌دارد (1721-1732)؛ (۴) install: بدون package.json → npm کامل skip (toolchain.py:166-169,185-188)، publish بدون dist = موفقیت no-op (221-228)؛ پیش‌فرض quick در config.py:55,87 و session.py:669-671»؛ «برچسب "~5 min" (settings.html:119) به اندازهٔ blueprint حساس است نه depth؛ کاربر quick هنوز پرهزینه‌ترین مرحله را کامل می‌پردازد»؛ پیشنهاد: «blueprint کوتاه برای quick (فقط واحدهای backend-core) یا شفاف‌سازی UI: "quick فقط نیمهٔ دوم را کوتاه می‌کند"» — (یادداشت: Fast Mode بعداً مسیر اول را برگزید).
- **C2 session.py:536-538 (شکست proposal بی‌گره)** — «work پروپوزال build_proposal را بدون try/except صدا می‌زند؛ AIError → job FAILED → کاربر پیام خام ❌ {error} می‌گیرد (app.py:587-589) و state در idle می‌ماند (توضیح در session.json هست ولی هیچ gate و resume-hintای مثل blueprint:603-613 / build:753-761 / install:792-798 وجود ندارد)»؛ «تنها مرحله‌ای که شکستش کاربر را بدون گره و بدون "دوباره بگو" رها می‌کند»؛ پیشنهاد: «الگوی blueprint را کپی کنید: catch → پیام failed + راهنمای "توضیح را دوباره بفرست"».
- **C2 proposal_runner.py (کل ۵۱۵ خط) + pyproject.toml:22-24** — «پوستهٔ CLI دوم conversation (منوی main:468-515، run_full_pipeline:296، run_blueprint:400) با سیستم حافظهٔ سوم (MEMORY_PATH → memory.json:52) — تنها entry point پروژه lazarus.__main__:main است که فقط web را بالا می‌آورد؛ هیچ route/تمستی به آن نیست؛ واژگان gate آن با session واگرا شده ("نعم":142)»؛ «۵۱۵ خط منطق موازی که فقط می‌تواند واگرا شود (و شده)؛ حافظهٔ سوم همان بیماری سه‌سیستمی»؛ پیشنهاد: «اگر CLI محصول است، entry point بگیرد و از واژگان مشترک استفاده کند؛ اگر نیست، حذف یا به examples/ منتقل شود».
- **C3 intake.py:50** — «USEFUL_KINDS صفر مصرف‌کننده (rg: فقط تعریف)؛ کد مردهٔ گمراه‌کننده در کنار USELESS_KINDS زنده»؛ حذف.
- **C3 toolchain.py:57** — «ToolchainError تعریف شده و هیچ‌جا raise/catch نمی‌شود»؛ حذف.
- **C3 executor.py:6 و :25** — «docstring "eighty-one instructions" / "Sixty-five of the eighty-one" — عدد واقعی وابسته به depth است (standard=84، quick≈نصف، بر اساس شمارش zone-1)»؛ «per program.json» بنویسید.
- **C3 intake.py:535 / session.py:53** — «_LADDER دوبار کپی شده (کامنت session می‌گوید "Mirrors")؛ دو کپی روزی واگرا می‌شوند؛ canned() همان‌جا مشترک است»؛ یک کپی در intake و import.
- **C3 session.py:489** — «"نه" در گیت install → state = LIVE با پیام "cancelled" — در حالی که در بقیهٔ کد LIVE یعنی "سایت در حال اجرا روی URL" (199-202)؛ بار معنایی دوگانهٔ state»؛ state سوم (e.g. ARCHIVED) یا فقط پیام.
- **C3 session.py:895-909** — «_describe_proposal فقط audit را نشان می‌دهد؛ شکست‌های gate (run_gates، proposal_engine.py:322-332) و quality_report.gate_passed (828-861) در چت نامرئی‌اند — پروپوزالی با N پاسخ خالی "تأیید می‌کنید؟" می‌گیرد (فایل proposal.md دارد ولی کسی بازش نمی‌کند)»؛ خط «X/58 پاس ناموفق از گیت‌ها».

### «آمار خوانش» (خطوط ۶۰-۶۴)
«6/6 ماژول (intake 825 / proposal_engine 1162 / proposal_runner 516 / editor 476 / session 971 / executor 892 — مجموع ~4,840 خط) + خوانش هدفمند ۷ فایل پیوندی (toolchain 452، repair 525، jobs 252، runtime بخش‌های import_check/run_tests، projects توابع state، app.py همهٔ ۲۴ route، config) • ~۱۲۰ تابع • ۱۶ ادعای اجرایی (probe 1: ۶ کیس گیت‌ها؛ probe 2: ۹ درخواست واقعی HTTP روی create_app شامل اثبات فعال‌شدن مدل ۱ با model_index:true؛ probe 3: اثبات توقف‌نشدنی بودن حلقهٔ blueprint-شکل) + ~۲۰ ادعای rg • baseline قبل و بعد: 221 passed». «نکتهٔ روش: ادعاهای Task 6 (توقف سیم‌کشی‌شده، quick پیش‌فرض، redact کلیدها، همگرایی repair، قرارداد per-step repairs) همه مستقل باز-اثبات شدند — سه مورد اول درست‌اند؛ دو مورد درست اما با شکاف‌های جدید بالا (C1 اول، C2 قرارداد شل)».

### «پیشنهاد ساده‌سازی MVP» (خطوط ۶۶-۷۰)
(۱) «صداقت و واقعیت دکمهٔ توقف — ~۲۰-۴۰ خط؛ stop_event به دو تابع engine + تست شبیه probe 3؛ جایگزین حداقلی: شرط نمایش دکمه فقط برای build/install»؛ (۲) «یک واژگان gate برای همهٔ زبان‌ها — ماژول کوچک gates_vocabulary با _YES/_NO/_BACK/_FILLER و تست جدولی "هر canned که می‌گوید بنویس X، باید X در _YES باشد" (فارسی/عربی/انگلیسی)»؛ (۳) «گریت سطح-ماژول ارزان + پاک‌سازی مرده‌ها — (الف) نام‌های ast.Name(Store) سطح ماژول هم چک شود (کلاس B همان لحظهٔ نوشتن فایل)؛ (ب) حذف proposal_runner.py، USEFUL_KINDS، ToolchainError، executor.reset (فقط تست، tests/test_executor.py:140) و تصمیم دربارهٔ undo مردهٔ editor — مجموعاً ~۶۵۰+ خط کمتر و یک سیستم حافظه و یک واژگان کمتر».

### «سؤال‌های باز» (خطوط ۷۲-۷۹)
شش سؤال: (۱) «checkpoint وسط-stage یا UI فقط برای build/install دکمه بدهد؟»؛ (۲) «retirement ابدی repair: TTL، ریست با build جدید، یا دستور documented؟ (زون ۴ مالک repair است؛ این فقط دید مصرف‌کننده است)»؛ (۳) «آیا quick باید blueprint را هم کوتاه کند (پروفایل blueprint-کوتاه)، یا label "~5 min" اصلاح شود؟ عدد دقیق کال‌ها را zone-2 باید بدهد»؛ (۴) «تکلیف proposal_runner.py: محصول CLI زنده است یا حذف/انتقال؟»؛ (۵) «مسیر رسمی زبان عربی چیست؟ intake جواب عربی دارد (intake.py:487-531) ولی session عمداً انگلیسی جواب می‌دهد (session.py:267-269) و گیت‌ها نصف کلمات عربی canned را نمی‌فهمند — تصمیم محصول لازم است، نه پچ نقطه‌ای»؛ (۶) «کلاس A اساساً خارج از توان گیت‌های استاتیک فعلی است — آیا run_tests تولیدشده (runtime.py:333) به‌عنوان لایهٔ اصلی گرفتنش ارتقا یابد (تست‌های سمی smoke برای هر endpoint)؟».

## ۶) پوشش ترتیبی فایل (هیچ بازه‌ای جا نیفتد)

| خطوط | چه چیزی هست | چرا لازم است |
|---|---|---|
| ۱-۵ | هدر + یادداشت A + دامنه | هویت بازخوانی مستقل |
| ۷-۱۶ | خلاصهٔ اجرایی + خبر خوب | قضاوت کلان |
| ۱۸-۳۸ | نقشهٔ جریان ۱۳گامی جدولی + زنجیرهٔ ضد NameError | مأموریت اجباری — دقیق‌ترین نسخهٔ نقشه |
| ۴۰-۵۸ | جدول ۱۵ یافته (۲ C1 + ۷ C2 + ۶ C3) | محتوای اصلی |
| ۶۰-۶۴ | آمار خوانش + باز-اثبات Task 6 | DoD و اعتبارسنجی فرایند قبلی |
| ۶۶-۷۰ | سه MVP | ورودی تصمیم |
| ۷۲-۷۹ | شش سؤال باز | مواد جلسه |

## ۷) بازبینی سخت‌گیرانه

- **خط ۱۴ — فهرست کلاس‌ها «بدنهٔ تابع، سطح ماژول، star-import، دکوراتور تو در تو، JSX» = ۵ کلاس ولی جدول یافته‌ها کلاس‌های A/B/C/E/F می‌شمارد (حرف D پریده):** شکل‌بندی حروف ناپیوسته است (A, B, C, E, F) — احتمالاً D در میان حذف/ادغام شده بدون توضیح؛ شمارش ۵ با فهرست سازگار است ولی حرف‌گذاری گمراه‌کننده (C3).
- **خط ۵۰ — «rg "depth" blueprint_engine.py proposal_engine.py → خالی»: ادعای منفی قوی؛ با کد فعلی (بعد از Fast Mode) دیگر برقرار نیست — build_depth در session و quick Blueprint مسیرهای عمق‌دار دارد؛ این یافته نقطهٔ زمانی است و بعداً با T3.6/Fast Mode حل شد (سند به‌روز نشده — طبیعی).**
- **خط ۶۲ — شمار خطوط فایل‌ها +۱ (intake 825، session 971 و…) در برابر zone-3.md (824، 970): اختلاف قرارداد شمارش newline پایانی بین دو گزارش (C3 ظریف).**
- **خط ۷۰ — «tests/test_executor.py:140» در برابر zone-3.md خط ۱۲۹ «:143»: دو گزارش دو شمارهٔ خط برای فراخوانی executor.reset می‌گویند (۱۴۰ vs ۱۴۳) — یکی از دواشتباه است؛ نسخهٔ فعلی فایل را باید چک کرد (نامشخص؛ تناقض بین‌سندی).**
- **خط ۴۴ — probe 3 با state=stopped در پایان: سازگار با jobs.py:232 گزارش B (state=STOPSED با اجرای کامل) — سه گزارش مستقل هم‌نظر؛ قوی‌ترین اجماع.**
- سایر موارد: یافت نشد — گزارش از نظر متد (probeهای اجرایی روی app واقعی) الگوی خوبی برای همه‌ست.

## ۸) اتصال‌ها

- **چه چیزهایی به آن ارجاع می‌دهند:** `crosscheck-A.md` (§۲ اجماع ۱؛ §۳ یافته‌های یکتای C-cross: «نعم» و ۵ کلاس NameError؛ §۱ آمار)؛ `docs/TASKS.md` (پیوست الف-۶: XC-1..XC-15؛ T2.4، T7.2، T4.1-T4.3، T7.10، T3.4، T5.3، T3.6، T7.11، T6.1). در `src/`/`tests/` هیچ.
- **چه چیزهایی را ارجاع می‌دهد:** app.py (492، 92-93، 210-223، 276-297، 338-353، 504، 516-519، 527-540، 542-591، 587-589، 623-626، 627-635، 690-717، 730-741، 743-763)، session.py (53، 60-77، 107-123، 130-146، 199-202، 206، 267-269، 344-357، 375-405، 411-436، 426-432، 438-465، 459-463، 497-516، 522-544، 536-538، 548-565، 554-565، 571-642، 581-595، 603-613، 621-635، 644-653، 659-684، 669-671، 675-677، 690-698، 700-720، 737-775، 753-761، 763، 777-813، 792-798، 800-804، 819-839، 832، 841-847، 857-884، 895-909)، intake.py (487-531، 50، 284-331، 334-349، 525، 528، 535)، proposal_engine.py (131، 322-332، 361، 528، 622، 828-861، 921-924، 921-966، 952-961، 974-1096، 1088-1089)، proposal_runner.py (52، 142، 296، 400، 468-515)، executor.py (6، 25، 182، 219-262، 265-306، 296، 415-479، 468-473، 474، 508-573، 600-621، 623-697، 728-748، 763-809، 845-883، 878-880)، editor.py (19-21، 228-254، 288-293، 350-432)، toolchain.py (57، 166-169، 185-188، 209-257، 221-228، 284-452، 335-351، 379-384، 435-442، 451)، repair.py (58، 137-163، 213-251، 277-333، 351، 359-424، 401)، jobs.py (183-199، 186-190)، runtime.py (271-310، 333-373)، projects.py (175، 206)، compiler_engine.py (101، 1667-1789، 1703-1732، 1721-1732)، blueprint_engine.py (211، 230، 2029، 2032، 2135)، assembler.py:955، lib.py:223، config.py (55، 87)، pyproject.toml:22-24، settings.html:119، chat.html:292، test_executor.py:140، test_runner.py:1187-1244، smokprobe/smoke_probe، create_app.
- **سرنوشت:** «نعم» → T2.4 ✅ (#24) + T7.2 ✅ (#44)؛ ۵ کلاس → T4.1 ✅ + T4.2 ✅ + T4.3 (باز)؛ undo مرده → T7.10 (باز)؛ model_index → T5.3 (باز)؛ proposal_runner → T6.1 (بخش تصمیم، باز)؛ quick جدولی → T3.6 → Fast Mode ✅.
