# مستند کامل فایل `tests/test_quick_mode.py`

> تولیدشده در بازبینی عمیق ۴-عاملی LAZARUS · commit 00c699e · tag v5.13.3 · 2026-10-16

## ۱) شناسنامه

| ویژگی | مقدار |
|---|---|
| مسیر نسبی | `tests/test_quick_mode.py` |
| تعداد خطوط واقعی | ۴۰۱ خط (wc -l) |
| حجم بایت | ۱۶٬۴۲۸ بایت (stat) |
| نوع فایل | pytest — ماژول تست یکپارچگیِ آفلاین |
| جایگاه در پکیج | لایهٔ تست‌های موتور (`tests/`)، مالک قراردادهای «مود quick» برای سه زیرسیستم: بودجهٔ stage-محور (`lib.Budget`)، پراپوزال تک‌کاله (`proposal_engine.quick`) و intake/پروفایل quick |
| نقش یک‌خطی | قفل‌کردن رفتار قطعیِ مود Fast/Quick بدون هیچ کال واقعی مدل: سقف‌های بودجه، watchdog، telemetry، degrade صادقانه و بلا‌تغییر-ماندنِ مسیرهای standard |

## ۲) جایگاه در معماری

این فایل قراردادهای لایهٔ بودجه و مسیر quick پایپ‌لاین (chat → Proposal) را قفل می‌کند؛ یعنی دقیقاً همان مرزی که spec مود سریع (docs/fast-mode-spec.md §2 و §3.3) تعریف می‌کند. هیچ‌چیز از وب یا executor صدا نمی‌زند — فقط `lazarus.engine.lib` (Budget/StageMeter/QUICK_STAGE_LIMITS)، `proposal_engine.quick`، `intake.quick_admission/quick_summary` و `profiles/quick.py` را می‌سنجد و در دو تستِ آخر به `compiler_engine` و `reference_rom` هم دست می‌گذارد تا ثابت شود کامپایلر از مود quick بی‌خبر است. فراخوانی‌کنندهٔ آن فقط pytest/CI است؛ خود محصول به آن وابسته نیست. مالکیت معنایی: «سقف‌ها قابل‌راستی‌آزماییِ آفلاین‌اند، degrade هرگز استثنای خام به کاربر نمی‌دهد و پروفایل quick سطح قراردادِ پروفایل استاندارد را عیناً حفظ می‌کند».

## ۳) وابستگی‌ها

| واردشده | از کجا | دقیقاً برای چه |
|---|---|---|
| `json` | stdlib | پارس JSON فایل‌های telemetry و proposal ذخیره‌شده (خطوط 173، 212-217) |
| `threading` | stdlib | ساخت ۸ رشتهٔ هم‌زمان برای تست thread-safety متر (خط 127) |
| `pytest` | pytest | `pytest.raises` و fixture `monkeypatch`/`tmp_path` |
| `intake, lib, proposal_engine` | `lazarus.engine` | admission/summary سریع، بودجه و ثابت‌های سقف، پراپوزال تک‌کاله |
| `AIError, Budget, BudgetExceeded` | `lazarus.engine.lib` | استثنای خرابی مدل، سازندهٔ بودجه quick/standard، استثنای عبور از سقف |
| `quick as quick_profile` | `lazarus.engine.profiles` | پروفایل quick برای تست‌های قرارداد پروفایل (خطوط 345-401) |
| `available as available_profiles` | `lazarus.engine.profiles` | اطمینان از ثبت‌شدن نام پروفایل quick در فهرست پروفایل‌های موجود (خط 350) |
| `paths` (داخل تست، خط 205) | `lazarus.engine` | monkeypatch `_workspace` برای هدایت خروجی telemetry به tmp |
| `flask_react_sqlite as base` (داخل تست، خطوط 346، 367، 352) | `lazarus.engine.profiles` | مقایسهٔ سطح قرارداد پروفایل quick با پروفایل پایه |
| `compiler_engine, reference_rom` (داخل تست، خطوط 373، 387) | `lazarus.engine` | کامپایل blueprint مرجع با پروفایل/عمق quick و مقایسه با استاندارد |
| `_normalize_brief` (داخل تست، خط 288) | `lazarus.engine.proposal_engine` | اثبات اشتراک normalizer بین مسیر standard و quick |

نکته: هیچ import از `conftest.py` یا fixture مشترک وجود ندارد؛ فایل کاملاً self-contained است.

## ۴) ثابت‌ها و متغیرهای سطح ماژول

| نام | نوع | مقدار/پیش‌فرض | نقش و اثر |
|---|---|---|---|
| `LONG_DESCRIPTION` (خط 76-79) | `str` | توضیح سه‌جمله‌ای انگلیسی «cookbook community» با ادمین و اکانت کاربر | ورودی استاندارد همهٔ تست‌های proposal/intake؛ عمداً بلندتر از آستانهٔ `QUICK_MIN_CHARS` و «substantive» تا گیت admission پاس شود؛ حاوی لغات سیگنال پروژه تا `is_substantive` True بدهد |
| (بدون ثابت دیگر) | — | — | بقیهٔ داده‌ها محلیِ توابع‌اند (`one_call_reply` هر بار fresh می‌سازد) |

دیکشنری درون‌خطی مهم: `brief` در `one_call_reply` (خطوط 52-72) با کلیدهای `project_name="Cookbook Circle"`, `project_type="blog"`, `one_liner`, `target_audience`, `content_language="English"`, `ui_language="English"`, `ui_direction="ltr"`, `core_features=["recipes","search","comments"]`, `explicitly_out_of_scope=["payments"]`, `has_payments=False`, `has_user_accounts=True`, `has_admin_panel=True`, `is_multilingual=False`, `stack={frontend: React, backend: Flask, database: SQLite, hosting: self-hosted}`, `scale={concurrent_users:"200", uptime:"99%"}`, `budget_band="$0-500"`, `timeline="2 weeks"`, `assumptions=[]` — نمای «پاسخ مدل سالم» است که `_normalize_brief` باید دست‌نخورده عبور دهد.

## ۵) کلاس‌ها و توابع

### کلاس `ScriptedJSON` (خطوط 24-36)

Stub تزریق‌شده به‌جای `proposal_engine.ask_json`. صفات:

| صفت | نوع | نقش |
|---|---|---|
| `replies` | `list` | کپی لیست ورودی؛ هر `__call__` یک عنصر از سر می‌گیرد (`.pop(0)`) |
| `calls` | `int` | شمارندهٔ کال‌ها؛ هستهٔ همهٔ ادعاهای «فقط n کال» |

| امضا | منطق |
|---|---|
| `__init__(self, replies)` (خط 27-29) | `self.replies = list(replies)`؛ `self.calls = 0` |
| `__call__(self, prompt, system="", **_)` (خط 31-36) | `calls += 1`؛ اگر صف خالی باشد `None` برمی‌گرداند؛ اگر عنصر یک Exception باشد آن را raise می‌کند (راه شبیه‌سازی `AIError`)؛ وگرنه عنصر را برمی‌گرداند |

عوارض جانبی: تغییر state داخلی خودش؛ هیچ IO ندارد.

### تابع `one_call_reply(answer_over=None)` (خطوط 39-73)

| ورودی | خروجی | raises |
|---|---|---|
| `answer_over: dict \| None` — override انتخابی پاسخ‌ها | `dict` شکل `{"brief": ..., "answers": ...}` | ندارد (اگر `blank_proposal` باشد) |

منطق گام‌به‌گام: (۱) از `proposal_engine.blank_proposal()["project_proposal"]` همهٔ سکشن‌ها و آیتم‌ها را می‌گردد و برای هر `id` یک پاسخ قطعی قالبی می‌سازد؛ (۲) در سکشن `overview` پاسخ `ov1` را به `"Cookbook Circle"` override می‌کند (نام پروژه)؛ (۳) اگر `answer_over` داده شده باشد با `answers.update` رویش سوار می‌شود؛ (۴) `brief` ثابت بالا را کنار `answers` در dict می‌پیچد. این تابعِ «مدلِ خوش‌رفتار» است که همهٔ تست‌های happy-path از آن مشتق می‌گیرند.

### تست‌ها (به ترتیب فایل)

| نام | سناریو | گام‌ها | assertهای کلیدی | چه قراردادی قفل می‌شود |
|---|---|---|---|---|
| `test_quick_budget_call_cap_blocks_and_degrades` (خط 85-94) | سقف ۱-کالهٔ proposalquick | `Budget.quick().meter("proposal")`؛ `charge()` اول (مجاز)؛ `charge()` دوم داخل `pytest.raises(BudgetExceeded)`؛ سپس `snapshot()` | `calls==1` (شارژ ردشده شمرده نمی‌شود)؛ `degraded is True`؛ `"call cap 1 reached" in degrade_reasons[0]` | charge «قبل از خرج» raise می‌کند، متر را degrade علامت می‌زند و دلیل انسانی ثبت می‌شود (lib.py:687-694) |
| `test_quick_budget_stage_table_matches_spec` (خط 97-106) | جدول سقف‌های quick با spec | خواندن مستقیم `lib.QUICK_STAGE_LIMITS` و `QUICK_TOTAL_SECONDS` | `proposal==(1,180)`؛ `blueprint==(3,420)`؛ `build==(8,720)`؛ `runtime_agent==(4,240)`؛ `QUICK_TOTAL_SECONDS==2000.0`؛ `compile==(0,90)`؛ `assemble==(0,60)` | جدول سقف quick عین spec §2 است؛ compile/assemble صفر کال (لوکال‌اند) |
| `test_standard_budget_has_no_caps` (خط 109-116) | بودجه standard بدون سقف | `Budget.standard().meter("anything")`؛ ۱۰۰۰ بار `charge()` | `calls==1000`؛ `total_over() is False`؛ `seconds_left() is None` | مسیر standard هیچ گیت‌شکنی نمی‌خورد — تغییری در رفتار فعلی پایپ‌لاین رخ نداده |
| `test_meter_is_thread_safe` (خط 119-132) | هم‌زمانی ۸ رشته روی یک متر | ۸ رشته × ۲۰۰ `charge()` روی متر standard؛ join همه | `snapshot()["calls"] == 1600` (نه کمتر، نه بیشتر) | شمارش کال زیر قفل `budget._lock` اتمی است — هیچ خرجی گم یا دوباره شمرده نمی‌شود |
| `test_meter_time_cap_beat` (خط 135-142) | سقف زمانی stage با `beat()` | `Budget.quick().meter("intake")` (سقف ۶۰s)؛ `meter.start()`؛ `meter.max_seconds = 0.0` (پoke سفید-جعبه)؛ `beat()` در `pytest.raises` | پس از raise: `snapshot()["degraded"] is True` | `beat()` عبور از سقف زمان را با BudgetExceeded + degrade ثبت می‌کند (lib.py:703-714) |
| `test_watchdog_fires_total_cap_and_degrades_all` (خط 145-164) | watchdog سقف کلِ run | `Budget.quick(total_seconds=0.05)`؛ یک `charge(1)` روی meter build؛ `watchdog_start(callback=...)`؛ حلقهٔ poll تا ۲ ثانیه با `total_over()`؛ سپس `snapshot()` و `watchdog_stop()` | `total_over() is True`؛ `fired` خالی نیست؛ `stages.build.degraded is True`؛ `"run total cap" in یکی از degrade_reasons build` | timer daemon تمام مترهای باز را degrade می‌کند و callback به UI اعلام degrade می‌دهد؛ هرگز استثنا از watchdog بیرون نمی‌زند (lib.py:826-860) |
| `test_telemetry_save_writes_project_json` (خط 167-176) | ذخیرهٔ JSON telemetry با مسیر صریح | شارژ + `m.degrade("schema retry burned")`؛ `budget.save(str(tmp_path/"budget_telemetry.json"))`؛ خواندن و پارس فایل | `data["mode"]=="quick"`؛ `stages.proposal.calls==1`؛ `stages.proposal.degraded is True` | خروجی `Budget.save` JSON معتبر و هم‌ساخت `snapshot` است |
| `test_quick_proposal_happy_path_is_one_call` (خط 182-201) | مسیر خوش quick proposal | `ScriptedJSON([one_call_reply()])` به‌جای `ask_json`؛ `proposal_engine.quick(LONG_DESCRIPTION, save=False, budget=...)` | `fake.calls==1`؛ `mode=="quick"`؛ `quick_mode is True`؛ `quick_degraded is False`؛ `project_brief.project_name=="Cookbook Circle"`؛ `detected_language=="English"`؛ `stack.database=="SQLite"` (binding)؛ تعداد پاسخ‌های پر == `count_questions`؛ `audit.status=="local_only_quick"`؛ `"contradictions" in audit`؛ `snapshot proposal.calls==1` | کل قرارداد پراپوزال تک‌کاله: ۱ کال مدل + گیت‌های لوکال رایگان + stack bound + telemetry شارژشده (proposal_engine.py:1126-1223) |
| `test_quick_proposal_writes_telemetry_to_workspace` (خط 204-218) | ذخیرهٔ خودکار telemetry + proposal در workspace | `monkeypatch paths._workspace → tmp_path`؛ `quick(..., path=tmp_path/"proposal.json", budget=...)` با save پیش‌فرض | فایل `budget_telemetry.json` در ریشهٔ workspace: `mode=="quick"`، `proposal.calls==1`؛ فایل `proposal.json`: `quick_mode is True` | telemetry کنار proposal در ریشهٔ پروژه نوشته می‌شود (lib.py:884-886 → paths.artifact)؛ مصرف‌کنندهٔ نهایی این فایل UI/گزارش است |
| `test_quick_proposal_schema_retry_only_once` (خط 221-228) | retry اصلاحی اسکیمای تک‌بار | صف stub: `["this is not json at all", one_call_reply()]`؛ `quick(save=False)` | `fake.calls==2`؛ `quick_degraded is False`؛ `project_name=="Cookbook Circle"` | شکست پارس/اسکیما دقیقاً یک retry اصلاحی دارد و degrade محسوب نمی‌شود؛ محتوا هرگز بازنویسی نمی‌شود (proposal_engine.py:1168-1184) |
| `test_quick_proposal_missing_answers_are_flagged_not_fatal` (خط 231-244) | پاسخ‌های خالی/مفقود | `one_call_reply({"ov2":"", "fr1":None})` + `del reply["answers"]["dm1"]`؛ `quick(save=False)` | `set(empty)=={"ov2","fr1","dm1"}`؛ برای هر آیتم خالی `item["issues"]` ناخالی | پاسخ مفقود هرگز fatal نیست؛ گیت لوکال هر خالی را صادقانه flag می‌کند (run_gates → gate_answer) |
| `test_quick_proposal_degrades_without_ai` (خط 247-260) | endpoint مرده → skeleton قاعده‌محور فارسی | stub که `AIError("endpoint down")` raise می‌کند؛ ورودی فارسی («فروشگاه اینترنتی کتاب… زرین‌پال»)؛ `quick(save=False)` | `quick_degraded is True`؛ `quick_mode is True`؛ `content_language=="Persian"`؛ `ui_direction=="rtl"`؛ `stack.backend=="Flask"`؛ همهٔ پاسخ‌ها خالی | مسیر fallback قاعده‌محور: تشخیص زبان لوکال، rtl برای فارسی، stack bound به پروفایل، هیچ پاسخی جعل نمی‌شود (`_quick_fallback_brief`, proposal_engine.py:1097-1123) |
| `test_quick_proposal_respects_exhausted_budget` (خط 263-270) | بودجهٔ مصرف‌شده قبل از quick | `budget.meter("proposal").charge()` اول؛ سپس `quick(..., budget=budget)` | `quick_degraded is True`؛ `fake.calls==0` (کال اصلاً زده نشد) | شارژ قبل از خرج: وقتی سقف پر است `ask_json` هرگز صدا نمی‌شود و degrade بی‌صدا رخ می‌دهد (proposal_engine.py:1159-1192) |
| `test_quick_proposal_persian_brief_rtl` (خط 273-282) | brief فارسیِ مدل → rtl | `one_call_reply()` با `content_language="Persian"`, `ui_direction="rtl"`؛ `quick(..., language="Persian")` | `detected_language=="Persian"`؛ `ui_direction=="rtl"` | normalizer/مسیر quick جهت UI را از brief مدل عبور می‌دهد (بدون اجبار ltr) |
| `test_standard_paths_untouched` (خط 285-291) | normalizer مشترک standard/quick | `_normalize_brief(dict(raw), "")` روی brief خام | `stack.backend=="Flask"`؛ `project_name=="Cookbook Circle"` | مسیر standard (`build_brief`) از همان normalizer quick استفاده می‌کند — quick نرمال‌سازی موازی نساخته |
| `test_quick_admission_zero_calls` (خط 297-311) | گیت ورود quick با صفر کال | سه ورودی: «یه سایت میخوام»، `LONG_DESCRIPTION`، متن فارسی بلند وبلاگ آشپزی | کوتاه: `ready is False`، `"too short" in reasons[0]`؛ انگلیسی بلند: `ready is True`, `reasons==[]`, `language=="English"`؛ فارسی: `ready is True`, `language=="Persian"` | admission کاملاً لوکال است؛ متنِ زیر حداقل کاراکتر رد می‌شود و زبان از اسکریپت تشخیص داده می‌شود (intake.py:610-632) |
| `test_quick_summary_spends_exactly_one_call` (خط 314-327) | خلاصه‌ساز quick = دقیقاً یک کال | `monkeypatch intake.ask_ai` با fake ضبط‌کنندهٔ prompt؛ `quick_summary("وبلاگ آشپزی", budget=budget)` | `"cook" in out`؛ `len(seen)==1`؛ `stages.intake.calls==1`؛ `degraded is False` | quick_summary حداکثر یک کال مصرف می‌کند و شارژش روی متر intake ثبت است (intake.py:635-666) |
| `test_quick_summary_degrades_to_raw_text` (خط 330-339) | خرابی مدل در خلاصه‌ساز | fake که `AIError("no key")` می‌دهد؛ `quick_summary(LONG_DESCRIPTION)` | `out == LONG_DESCRIPTION` (متن خام برگشت)؛ `stages.intake.degraded is True` | مرده‌ترین حالت هم همیشه متنی برای build باقی می‌گذارد و متر degrade صادق ثبت می‌کند (intake.py:667-670) |
| `test_quick_profile_contract` (خط 345-358) | قرارداد پروفایل quick | مقایسهٔ مستقیم با `flask_react_sqlite` و `DEFAULT` و `available_profiles()` | `NO_VENV is True`؛ `NAME=="flask_react_sqlite_quick"`؛ نام در `available()`؛ `DEFAULT == base.NAME`؛ `route_file("posts")` و `model_file("Post")` و `LAUNCHER_FILE` و `PROTECTED_FILES` یکسان با base | پروفایل quick همان سطح نگاشت پروفایل استاندارد را re-export می‌کند؛ فقط `NAME`/`NO_VENV`/`describe` تازه‌اند (profiles/quick.py:27-38) |
| `test_quick_profile_describe_marks_mode` (خط 361-368) | describe پروفایل quick | `quick_profile.describe()`؛ مقایسهٔ `stack` با `base.describe()["stack"]` | `profile=="flask_react_sqlite_quick"`؛ `mode=="quick"`؛ `no_venv is True`؛ `stack` برابر base | شناسهٔ مود در ISA/target ثبت می‌شود بدون تغییر هویت stack |
| `test_quick_profile_compiles_like_standard` (خط 371-382) | کامپایلر quick را نمی‌بیند | کامپایل `reference_rom.blueprint()` دو بار: استاندارد و با `profile_name="flask_react_sqlite_quick"` | `len(instructions)` برابر؛ `target.profile=="flask_react_sqlite_quick"`؛ `target.no_venv is True`؛ `target.stack` برابر | قرارداد ISA برای پروفایل quick همان سطح استاندارد است؛ فقط رکورد target متمایز می‌شود |
| `test_quick_profile_with_quick_depth_compiles_backend_core` (خط 385-401) | پروفایل quick + عمق quick | کامپایل با `depth="quick"`؛ استخراج مجموعهٔ `writes` از هر دو برنامه | `quick_files <= standard_files` (زیرمجموعهٔ محض)؛ `len(quick.instructions) < len(standard.instructions)`؛ هیچ `package.json` در `quick_files` | عمق quick فقط سطح backend-core را تولید می‌کند — بدون فایل toolchain فرانت تا npm قابل‌پرش باشد؛ هیچ سطح تازه‌ای اضافه نمی‌شود |

## ۶) پوشش ترتیبی فایل

| خطوط | چه چیزی هست | چرا لازم است |
|---|---|---|
| 1-9 | docstring ماژول | اعلام قرارداد فایل: همه‌چیز آفلاین با stub؛ بودجه باید آفلاین قابل‌اثبات باشد |
| 10-13 | importهای stdlib/pytest | json/threading/pytest |
| 15-18 | importهای lazarus | سه ماژول موتور + دو نماد بودجه + دو پروفایل |
| 21-24 | جداکنندهٔ stubs + شروع کلاس | چیدمان بصری سه‌بخشی فایل (stubs / budget / proposal / intake / profile) |
| 24-36 | کلاس `ScriptedJSON` | stub واحد جایگزین `ask_json` با شمارش کال و صف پاسخ/استثنا |
| 39-73 | `one_call_reply` | پاسخ «مدل خوش‌رفتار» کامل با brief و answers |
| 76-79 | `LONG_DESCRIPTION` | ورودی مشترک استاندارد تست‌ها |
| 82-84 | جداکنندهٔ Budget caps | شروع بخش بودجه |
| 85-94 | تست سقف کال proposal | قفل رفتار charge/raise/degrade |
| 97-106 | تست جدول سقف‌ها | قفل اعداد spec §2 |
| 109-116 | تست standard بدون سقف | تضمین عدم تغییر مسیر فعلی |
| 119-132 | تست thread-safety | اتمی‌بودن شمارش زیر هم‌زمانی |
| 135-142 | تست سقف زمانی beat | گیت زمانی stage + degrade |
| 145-164 | تست watchdog | سقف کل run → degrade همهٔ مترها + callback |
| 167-176 | تست ذخیرهٔ telemetry | خروجی JSON قابل‌پارس |
| 179-181 | جداکنندهٔ one-call proposal | شروع بخش پراپوزال |
| 182-201 | تست happy path تک‌کاله | قفل کل جریان quick() |
| 204-218 | تست telemetry در workspace | جای فایل telemetry/proposal |
| 221-228 | تست retry اسکیما | دقیقاً یک retry، بدون degrade |
| 231-244 | تست پاسخ‌های مفقود | flag لوکال، نه fatal |
| 247-260 | تست degrade بی‌AI | skeleton قاعده‌محور فارسی/rtl |
| 263-270 | تست بودجهٔ خالی | رد شارژ قبل از کال |
| 273-282 | تست brief فارسی | عبور rtl از normalizer |
| 285-291 | تست standard untouched | اشتراک `_normalize_brief` |
| 294-296 | جداکنندهٔ quick intake | شروع بخش intake |
| 297-311 | تست admission صفر-کال | گیت ورود لوکال |
| 314-327 | تست خلاصه‌ساز یک‌کاله | مصرف دقیق یک کال intake |
| 330-339 | تست degrade خلاصه‌ساز | برگشت متن خام |
| 342-344 | جداکنندهٔ quick profile | شروع بخش پروفایل |
| 345-358 | تست قرارداد پروفایل | یکسانی سطح mapping با base |
| 361-368 | تست describe | ثبت mode/no_venv در رکورد |
| 371-382 | تست کامپایل quick | سطح ISA برابر، target متمایز |
| 385-401 | تست عمق quick | زیرمجموعه‌بودن فایل‌ها، بدون package.json |

## ۷) بازبینی سخت‌گیرانه

- **خط 155-156 (`import time as _t` داخل حلقه)** — import داخل بدنهٔ حلقهٔ poll؛ هر ۲۰۰ تکرار تکرار می‌شود. کارکردی نیست ولی سبک‌ناشایست و فریبنده است (باید بالای فایل می‌بود؛ `time` اصلاً در سطح ماژول import نشده).
- **خط 150 و 164 (`deadline = lib.QUICK_TOTAL_SECONDS` / `del deadline`)** — متغیر ساخته و بلافاصله حذف می‌شود؛ کد مردهٔ محض و نشانهٔ بازماندهٔ نسخهٔ قبلی تست.
- **خط 135-142 (`test_meter_time_cap_beat`)** — دو ریسک: (۱) poke مستقیم `meter.max_seconds = 0.0` قرارداد سفید-جعبه با `StageMeter` است؛ اگر نام صفت تغییر کند تست با AttributeError می‌میرد نه با پیام قراردادی. (۲) شرط داخلی lib.py:710 سخت‌گیرانه `elapsed > max_seconds` است؛ روی پلتفرمی با رزولوشن درشت `time.monotonic` ممکن است elapsed برابر دقیقاً 0.0 شود و `beat()` بدون raise سبز بماند → تست FAIL می‌شود با پیام Failed: DID NOT RAISE. ریسک flake ظریف ولی واقعی.
- **خط 173 و 212-217 (`open(...).read()` بدون close)** — فایل‌هندل بسته نمی‌شود (ResourceWarning در pytest با -W error ممکن است بشکند)؛ الگوی `with open` رعایت نشده.
- **خط 145-164 (watchdog)** — تست به زمان‌بندی واقعی timer (0.05s) تکیه دارد؛ زیر بار CI سنگین اگر حلقهٔ poll دیر برسد مشکلی نیست (تا ۲s فرصت هست)، ولی `watchdog_stop` فقط در پایان فراخوانی می‌شود؛ اگر بین snapshot و stop یک assert شکست بخورد timer daemon باقی می‌ماند (daemon است، بی‌خطر، اما degrade وضعیت را در Budget رها می‌کند — چون budget محلی تست است اثری ندارد).
- **خط 89-94** — تست فقط دلایل رشته‌ایِ «call cap 1 reached» را substring می‌سنجد؛ اگر پیام lib بازنویسی شود تست می‌شکند (اتصال به متن UI-محور telemetry، نه به شماره کد).
- **پوشش‌نیافتگی قراردادی** — سقف `edit == (2, 120)` و `intake == (1, 60)` در `test_quick_budget_stage_table_matches_spec` assert نشده‌اند (فقط proposal/blueprint/build/runtime_agent/compile/assemble)؛ تغییر بی‌صدا در سقف edit/intake از این گیت می‌گذرد. همچنین رفتار `count_retry` مستقیماً تست نشده (فقط به‌طور غیرمستقیم از مسیر retry اسکیما).
- **خط 371-382 و 385-401** — کامپایل واقعی blueprint مرجع را اجرا می‌کنند (سنگین‌ترین تست فایل)؛ خارج از قول «بدون کال API» است ولی وابسته به ثبات `reference_rom.blueprint()` — تغییر محتوای ROM می‌تواند این دو تست را بدون هیچ تغییر در مود quick بشکند (قفل ضمنی روی snapshot ROM).
- TODO/امنیت: مورد خاصی یافت نشد؛ فایل هیچ شبکه‌ای نمی‌زند و از tmp_path استفاده می‌کند (بدون نوشتن در ریپو).

## ۸) اتصال‌ها

با Grep در `src/` و `tests/`:

- **چه کسانی این فایل را مصرف می‌کنند:** هیچ ماژولی در src/ آن را import نمی‌کند (طبیعی برای تست). در tests/ هم importer مستقیم ندارد؛ فقط `pytest` جمعش می‌کند. در CI (`ci.yml`) به‌صورت الگوی عمومی `tests/` اجرا می‌شود.
- **این فایل چه چیزهایی را مصرف می‌کند (معکوس اتصال‌ها):**
  - `lazarus.engine.lib`: `Budget`، `BudgetExceeded`، `AIError`، `QUICK_STAGE_LIMITS`، `QUICK_TOTAL_SECONDS` (و از طریق متر: `charge/beat/start/degrade/snapshot/watchdog_start/watchdog_stop/total_over/seconds_left/save`).
  - `lazarus.engine.proposal_engine`: `quick`، `blank_proposal`، `iter_items`، `count_questions`، `_normalize_brief`، `ask_json` (monkeypatch)، `run_gates/cross_check` (غیرمستقیم).
  - `lazarus.engine.intake`: `quick_admission`، `quick_summary`، `ask_ai` (monkeypatch)، `detect_language` (غیرمستقیم).
  - `lazarus.engine.paths`: `_workspace` (monkeypatch در خط 206؛ مسیر ذخیرهٔ telemetry).
  - `lazarus.engine.profiles`: `available`، `DEFAULT`، `quick`، `flask_react_sqlite`.
  - `lazarus.engine.compiler_engine.compile_blueprint` و `lazarus.engine.reference_rom.blueprint` (دو تست آخر).
  - `lazarus.modules` هیچ ردی از این تست ندارد؛ هم‌نشینی مفهومی‌اش با `test_budget_gates.py` و `test_config.py` است که لایه‌های دیگر بودجه را می‌پوشانند.
