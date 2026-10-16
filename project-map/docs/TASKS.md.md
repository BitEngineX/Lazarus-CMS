# مستند کامل فایل `docs/TASKS.md`

> تولیدشده در بازبینی عمیق ۴-عاملی LAZARUS · commit 00c699e · tag v5.13.3 · تاریخ 2026-10-16

## ۱) شناسنامه

| ویژگی | مقدار |
|---|---|
| مسیر | `docs/TASKS.md` |
| تعداد خطوط | ۴۵۷ (wc: ۴۵۸ با خط پایانی) |
| نوع فایل | Markdown — فهرست وظایف رسمی پروژه (backlog) |
| جایگاه در پکیج | منبع حقیقت تسک‌های پس از بازبینی عمیق؛ جفتِ عملیاتی `AGENT_WORKFLOW.md` (چرخهٔ Issue→PR) و منبع معیار `T8.2_LIVE_BUILD_PLAYBOOK.md` |
| خلاصهٔ یک‌خطی | «فهرست وظایف لازاروس — نسخهٔ ۱»: ۵۴ تسک در ۹ فاز (فاز ۰ تا ۸) + پیوست الف (نگاشت ~۱۱۵ یافتهٔ ۷ گزارش به تسک) + پیوست ب (یافته‌های ردشده) + پیوست ج (۲۶ سؤال باز) — با وضعیت `[x]` هر تسک و پیوند PR/Issue |

## ۲) جایگاه در معماری

این سند کد نیست؛ «مخطط اجرا»ی همان یافته‌هایی است که چهار گزارش ناحیه‌ای و سه بازخوانی متقاطع تولید کردند: خط ۶ ادعا می‌کند «۵۴ تسک در ۹ فاز • پوشش‌دهندهٔ ~۱۱۵ یافتهٔ خام هر ۷ گزارش (نگاشت یک‌به‌یک در پیوست الف) • ۶ کارت C1 در GitHub Issues». هر تسک سه مؤلفه دارد: مدرک (`فایل:خط` + گزارش مرجع)، شرح فیکس، و وضعیت تیک + پیوند PR. این ساختار، TASKS.md را به نقشهٔ راهِ تغییرات معماری تبدیل می‌کند که آثارش در کد فعلی کاملاً قابل ردگیری است — مثلاً T7.1 «تجزیهٔ blueprint_engine به ۴ ماژول» توضیح می‌دهد چرا امروز `blueprint_store.py` و `blueprint_validate.py` وجود دارند، و T2.1 توضیح می‌دهد چرا `tests/test_engine_selftest.py` وجود دارد. مصرف‌کنندگانش ایجنت‌های A-D و مالک پروژه‌اند (به‌علاوهٔ `AGENT_WORKFLOW.md` که تیک‌زدن این فایل را بخشی از چرخهٔ PR کرده). مالکیت محتوا: «ساخته‌شده توسط ایجنت A» (خط ۴۵۷).

## ۳) وابستگی‌ها (import ها)

Markdown است؛ وابستگی‌های مفهومی/ارجاعی:

| فایل/منبع ارجاع‌شده | نوع ارجاع | برای چه |
|---|---|---|
| ۷ گزارش بازبینی: `zone-1..4.md` (PRهای #1–#3، #5) + سه بازخوانی روی PR #4 + `crosscheck-A.md` | منبع (خط ۳) | کل محتوای مدرک تسک‌ها |
| `CONTRIBUTING.md` | ارجاع (خطوط ۳، ۳۶) | قواعد برنچ/کامیت؛ branch protection |
| `AGENT_BRIEFING.md` §9 و `crosscheck-A.md` §7 | ارجاع (خط ۳۲) | مدرک T0.2 (جلسهٔ جمع‌بندی) |
| `AGENT_WORKFLOW.md` | ارجاع (خط ۱۰) | پروتکل برداشتن کار |
| `docs/REVIEW_PLAN.md` | ارجاع (خط ۴۳) | مدرک T0.5 (جدول نام خالی) |
| GitHub Issues #6، #13، #7–#12، #14–#20 | کارت‌ها (خط ۸) | ردگیری هر تسک روی Issue — URLهای ریپوی قدیمی MohannaFateh (منقضی) |
| PRهای #1–#5، #21–#32، #33، #35، #36–#39، #41–#43، #45، #46، #55 | پیوند وضعیت (درون تسک‌ها) | مدرک تیک `[x]` |
| `prompts/agent-A.md` تا `agent-D.md` | ارجاع (خط ۲۱) | پرامپت شروع هر ایجنت |
| pytest (۲۲۱) + خودآزمایی موتور | دروازهٔ تیک (خط ۴) | «هر تسک با [x] تیک می‌خورد فقط وقتی معیارش در کد main است و pytest -q (۲۲۱) + خودآزمایی موتور سبزند» |
| فایل‌های کد ارجاع‌شده در مدرک‌ها ( десят‌ها `فایل:خط` از blueprint_engine/session/executor/app.py/…) | مدرک | جزئیات کامل در پیوست الف |

## ۴) ثابت‌ها و متغیرهای سطح ماژول

ثابت‌های فرایندی سند:

| نام (فرایندی) | نوع | مقدار/پیش‌فرض | نقش و اثر |
|---|---|---|---|
| شمار کل تسک‌ها | عدد | ۵۴ در ۹ فاز (خط ۶) | مقیاس backlog |
| پوشش یافته‌ها | عدد | ~۱۱۵ یافتهٔ خام از ۷ گزارش | اثبات کامل‌بودن نگاشت (پیوست الف) |
| قاعدهٔ تیک `[x]` | قرارداد | فقط وقتی معیار در main است و pytest(۲۲۱)+خودآزمایی سبز | خط ۴ |
| قالب ارجاع مدرک | قرارداد | `فایل:خط (گزارش)` | خط ۴ |
| تخصیص A | قرارداد | ۱۴ تسک: T0.5، T1.5، T2.2، T3.6، T4.4، T4.5، T5.7، T6.2، T7.3–T7.8 | خط ۱۴ |
| تخصیص B | قرارداد | ۱۱ تسک: T1.1، T2.1، T3.1، T3.2، T5.8، T6.1، T6.3، T6.4، T7.1، T7.9، T7.12 | خط ۱۵ |
| تخصیص C | قرارداد | ۱۳ تسک: T1.3، T2.3، T2.4، T3.3–T3.5، T4.1–T4.3، T7.2، T7.10، T7.11، T8.1 | خط ۱۶ |
| تخصیص D | قرارداد | ۱۰ تسک: T1.2، T1.4، T1.6، T2.5، T5.1–T5.6 | خط ۱۷ |
| مالک پروژه / تیم کامل | قرارداد | مالک: T0.1/T0.3/T0.4؛ تیم: T0.2 و T8.2 (راهبر A)، T8.3 (هر ایجنت C1های خودش) | خطوط ۱۸-۱۹ |
| معیار T8.2 | ثابت | «پرامپت → سایت زنده < ۱۰ دقیقه، تکرارپذیر، بدون استثنای خام» (خط ۲۶۶) | مرجع پلی‌بوک |
| آمار گزارش‌ها | اعداد ثابت | zone-1: C1=0/C2=5/C3=11؛ zone-2: C1=1/C2=4/C3=5؛ zone-3: C1=1/C2=9/C3=8؛ zone-4: C1=2/C2=8/C3=12؛ zone-2-crosscheck: 1/3/9؛ zone-3-crosscheck: 2/7/6؛ zone-4-crosscheck: 3/6/11 | سرفصل پیوست الف |
| شمار سؤال‌های باز | عدد | ۲۶ (پیوست ج) | مصرف‌شونده: جلسهٔ T0.2 |

## ۵) فهرست کامل بخش‌های سند + خلاصهٔ وفادار هر بخش

### هدر (خطوط ۱-۲۱)
عنوان «فهرست وظایف لازاروس — نسخهٔ ۱ (پس از بازبینی عمیق چهارنفره)»؛ منابع (۷ گزارش + crosscheck + فازهای باقی‌ماندهٔ دستورالعمل نجات؛ قواعد CONTRIBUTING)؛ قانون به‌روزرسانی (خط ۴)؛ آمار (خط ۶)؛ جدول کامل کارت‌های GitHub Issues با پیوند (خط ۸)؛ جدول تخصیص ایجنت‌ها + «مالکیت فقط در GitHub اعمال می‌شود (برچسب‌های agent:*، کامنت تخصیص روی هر Issue، Milestone فازها)» (خط ۲۱).

### فاز ۰ — «هم‌آوری تیم و تصمیم‌ها» (خطوط ۲۵-۴۴)
- **T0.1 ✅ — مرور و ادغام پنج PR بازبینی:** «PRهای #1 (zone2-B)، #2 (zone3-C)، #3 (zone4-D)، #4 (crosscheck-A)، #5 (zone1-A). هر PR فقط گزارش md دارد».
- **T0.2 ⬜ — جلسهٔ جمع‌بندی روز ۸:** مدرک BRIEFING §9 و crosscheck §7؛ «هر ناحیه ۳۰–۴۵ دقیقه ارائه؛ تصمیم نهایی فهرست C1 و شکل MVP؛ پاسخ به سؤال‌های باز (فهرست کامل ۲۶بندی در پیوست ج)».
- **T0.3 ⬜ — branch protection روی main:** «حداقل: الزام PR + سبزی CI برای merge؛ پیش از اولین PR کد».
- **T0.4 ⬜ — rotate توکن GitHub:** «توکن فعلی هم push و هم REST کار می‌کند — اگر جایی لو رفته باشد دسترسی کامل repo دارد».
- **T0.5 ⬜ — پر کردن نام واقعی بازبینی‌کنندگان در REVIEW_PLAN.md.**

### فاز ۱ — «فوریت‌های C1 (۶ کارت Issue)» (خطوط ۴۷-۷۱)
- **T1.1 ✅ (Issue #7, PR #29) — توقف واقعی در proposal/blueprint:** مدرک چندگانه (`blueprint_engine.py:2032-2042` + `session.py:597-602`؛ probe «فلگ ست شد، ۳۰/۳۰ واحد اجرا شد»)؛ شرح: «پارامتر should_stop به build_proposal و build_blueprint/_run_units؛ چک پیش از submit هر unit؛ پاس‌دادن job.stopping از _stage_reporter؛ اصلاح ادعاهای متنی UI/docstring؛ تست توقف وسط stage + resume بدون سوخت کال (checkpoint-per-unit موجود یعنی هیچ کاری نمی‌سوزد)».
- **T1.2 ✅ (Issue #8, PR #25) — مرز اعتماد محتوای تولیدی↔ادمین + بستن مسیر خروج کلید:** مدرک زنجیرهٔ سرقت کلید (`app.py:620-649` «ارسال کلید فعال به هر URL — اثبات اجرایی به attacker.example»)؛ شرح: «سروِ خروجی از origin/port جدا (الگوی runtime.py برای 5100+) یا حداقل کوک Path=/admin + CSP سخت‌تر؛ در /api/test-model و /api/fetch-models الزام scheme=https + هشدار UI "کلید به این URL می‌رود" (+ allowlist اختیاری دامنه)»؛ «memo ج۱۶ داخل PR».
- **T1.3 ⬜ (Issue #—) — حفظ progress در recompile:** «"نه" در گیت program → "بله" در گیت blueprint → compile نو روی همان program.json → پاک‌شدن status/attempts/todoی ~۶۰ کال پولی. فیکس: merge وضعیت‌ها با کلید addr در save_program/_compile، یا قفل recompile وقتی برنامهٔ ناتمام روی دیسک است (تصمیم شکل فیکس: پیوست ج سؤال ۱۱). در همین تسک تکلیف executor.reset (فقط-تست) روشن شود».
- **T1.4 ✅ (Issue #10, PR #22) — ایمن‌سازی runtime.stop در برابر PID recycling:** «توکن تصادفی در pidfile + صحه‌گذاری /proc/<pid>/cmdline پیش از killpg؛ زنجیرهٔ SIGTERM→wait→SIGKILL؛ تست PID بازیافت‌شده».
- **T1.5 ✅ (Issue #11, PR #21) — قفل رگرسیون CSRF و امنیت وب:** «mutation-proven: حذف کامل csrf_protect → هر ۴۵ تست وب سبز»؛ شرح: «۴ تست منفی — POST احرازشده بدون توکن→400، فلگ‌های کوکی، 429 یازدهمین پیام چت، "کلید فعال به URL بیرونی نمی‌رود"؛ + پوشش ۵ روت بی‌هیچ تست: /api/save-depth /api/stats /api/fetch-models /api/remove-model /api/save-username»؛ «۲۳۶ سبز؛ قفل exfil = xfail پیونده‌خورده با #8 تا merge T1.2».
- **T1.6 ✅ (Issue #12, PR #28) — صداقت UI باقی‌مانده:** «کارت همیشه models[0] را نشان می‌دهد نه config.api»؛ «"Zero-retention by design" خلاف memory.py:44-55، "Real-time billing" بدون هیچ billing در کد»؛ شرح: «کارت Active Model از config.api سمت سرور رندر شود؛ اسلایدها حذف یا به ادعاهای قابل‌اثبات تبدیل شوند (memo ج۲۱، منتظر تصمیم)».

### فاز ۲ — «گاردهای رگرسیون و CI» (خطوط ۷۵-۹۵)
- **T2.1 ✅ (Issue #14, PR #32) — سیم‌کشی خودآزمایی موتور به CI:** مدرک: «test_runner.py (۲۲۱ چک آفلاین) صفر فراخواننده در src/tests/CI/pyproject/README؛ .github/workflows/ci.yml:24 فقط pytest -q»؛ شرح: «یک step در CI (python -m lazarus.engine.test_runner --offline) + فایل tests/test_engine_selftest.py برای ۶ تابع offline؛ خنثی‌کردن تقارن فریبندهٔ "۲۲۱==۲۲۱". تصمیم SCENARIOS شبانه (ج۶)».
- **T2.2 ✅ (Issue #14, PR #26) — بازنویسی تنها تسولوژی suite:** «test_brief_guarantees.py:28-43 — هیچ کد محصولی صدا نمی‌زند، به انتساب‌های خودش assert می‌زند»؛ «تست باید build_brief/_bind_stack_to_profile واقعی را با reply جعلی صدا بزند».
- **T2.3 ✅ (#23) — پوشش رفتاری editor و گیت‌های proposal:** «editor rollback/undo/revert_to/mark/delete صفر فراخوانندهٔ محصولی»؛ شرح: «test_editor.py (confined/atomic/room/journal) و test_proposal_gates.py (gate_answer/run_gates/audit/apply_change/render_markdown) با سبک fixture-driven».
- **T2.4 ✅ (#24) — تست جدولی واژگان گیت:** «"نعم" عربی → درخواستِ تغییر پولی apply_change (probe)»؛ شرح: «تستی که هر cannedِ هر زبان که می‌گوید "اكتب X" را با مجموعه‌های _YES/_NO/_BACK cross-check کند».
- **T2.5 ⬜ — تصمیم و تست یکپارچهٔ import_check روی خروجی کامل:** «StubModel فایل‌ها را از خود assertionها می‌سازد (conftest.py:42-74)؛ پوشش import_check فقط روی درخت دستی ۴فایلی»؛ «یک تست با StubModel که درخت کامل بسازد و runtime.import_check را اجرا کند — ارزش/سنگینی‌اش در جلسه تصمیمگیری شود».

### فاز ۳ — «اقتصاد بودجه» (خطوط ۹۹-۱۲۲)
- **T3.1 ✅ (Issue #15, PR #38) — refund/share `calls_used` هنگام دیوار quota:** «شارژ هنگام submit، raise بدون کال واقعی؛ probe: ۶ فراخوانی واقعی / ۲۰ شارژشده (۳.۳×)»؛ «متد Budget.refund() یا شارژ پس از خروج worker؛ calls_used امروز به کاربر نمایش داده می‌شود».
- **T3.2 ✅ (Issue #15, PR #38) — گیت MAX_UNIT_ATTEMPTS برای context و architecture:** «probe: سه resume پیاپی با context خراب → attempts=3 > سقف ۲ و هنوز retry»؛ «همان گیت _run_units برای دو stage تک‌واحدی + ثبت در exhausted_units تا session.py:623 "تاکل‌ناپذیر" را با quota اشتباه نگیرد».
- **T3.3 ✅ (#27) — attempts += 1 برای دستورهای VERIFY خراب:** «reply غیر JSON فقط FLAWED، attempts هرگز بالا نمی‌رود؛ هر resume یک call می‌سوزاند».
- **T3.4 ⬜ — سیاست retirement در repair:** «attempts دائمی و persist، هیچ resetی در کد نیست؛ docstring "دو شکست پیاپی" خلاف کد؛ اقتصاد کل: ۱۵ کال/install، pip/npm هرکدام تا ۶»؛ «تصمیم محصول (ج۱۳): TTL یا reset با build موفق/تغییر فایل یا دستور documented؛ docstring هم‌تراز شود؛ راه نجات repair_state.json مستند شود».
- **T3.5 ✅ (#42) — بستهٔ اقتصاد toolchain/repair:** «عدم تقارن حلقهٔ repair برای tests — سقف واقعی ۳ فایل در برابر ~۱۵ import؛ برش ۱۲k فایل بزرگ در repair؛ اجرای دوبارهٔ check بعد از repair موفق؛ repair_state.json با write_text غیراتمیک»؛ شرح: «helper مشترک حلقهٔ progress-driven؛ رزرو بودجهٔ import در برابر pip/npm؛ فایل >۱۲k یا ردّ با پیام یا بازهٔ حول traceback؛ نوشتن اتمیک state».
- **T3.6 ⬜ — صداقت quick در برابر standard:** «quick فقط در compile+install واقعی است؛ proposal/blueprint در هر دو عمق یکسان؛ جدول تفاوت + label "~5 min" در settings.html:119»؛ «تصمیم (پیوست ج): blueprint کوتاه برای quick (واحدهای backend-core) یا اصلاح صادقانهٔ انتظار UI». — (یادداشت: بعداً Fast Mode 5.13.x این را با مسیرهای تک‌کالی/۴-بیتی و بودجه‌های quick پیاده کرد؛ وضعیت تیک سند: بدون تیک.)

### فاز ۴ — «گیت‌های صحت و زخم NameError» (خطوط ۱۲۶-۱۴۶)
- **T4.1 ✅ (#31) — بستهٔ چهار پچ گیت import/decorator:** «plain import x.y هیچ‌جا چک نمی‌شود + فایل ریشه‌ای کل گیت مطلق را skip می‌کند؛ false positive برای from package import submodule؛ نام bind‌شده در بدنهٔ تابع به‌عنوان دکوراتور پذیرفته می‌شود»؛ شرح پچ‌ها با «هر پچ <۱۰ خط».
- **T4.2 ✅ (#34) — گریت سطح-ماژول (کلاس B):** «bp = admin_blueprint در سطح ماژول از هر سه گیت رد می‌شود — فقط بعد از پایان build با import_check دیده می‌شود»؛ «نام‌های ast.Name(Store) سطح ماژول با boundها مقایسه شوند».
- **T4.3 ⬜ — تصمیم کلاس A/F:** «کلاس A تا اولین request کاربر و کلاس B تا پایان build نامرئی‌اند؛ star-import و import در JSX گیت ندارند»؛ «تصمیم جلسه: ارتقای run_tests تولیدشده به لایهٔ اصلی (تست‌های سمی smoke برای هر endpoint) یا پذیرش ریسک با مستند».
- **T4.4 ⬜ — تکلیف گیت usecase_executable:** «rom:usecase.* ساخته می‌شود، ۰ خواننده در هر ۳ عمق؛ گیت می‌پرسد بدون دیدن داده؛ renderer ندارد»؛ «یا reads گیت release به rom:usecase.* وصل + renderer اضافه شود، یا گیت از CHECKS حذف — "تئاتر تأیید" اعتبار ۸ گیت دیگر را هم زیر سؤال می‌برد».
- **T4.5 ✅ (Issue #16, PR #35) — شفافیت حذف‌ها و هیوریستیک‌های نام‌محور:** «endpointهای نامتطبیق screen بی‌صدا حذف → مدل حدس می‌زند → 404»؛ «مچ‌نخورده‌ها به notes.gap + متن خام call در پرامپت صفحه؛ نتیجهٔ تصمیم هیوریستیک‌ها در operands ثبت شود».

### فاز ۵ — «وب، امنیت و صداقت باقی‌مانده» (خطوط ۱۵۰-۱۸۲)
- **T5.1 ⬜ — کوکی و استقرار:** «SESSION_COOKIE_SECURE ست نمی‌شود + اجرای فقط-HTTP با dev server؛ trust_proxy=True + XFF جعلی = باکت تازه»؛ «فلگ شرطی + سند reverse proxy/TLS در README + سند سیاست trust_proxy (ج۲۰)».
- **T5.2 ✅ (PR #36) — هاردنینگ auth و صفحات ادمین:** «GET /logout بدون CSRF؛ LoginGuard بدون قفل روی threaded=True؛ تایمینگ username؛ بدون X-Frame-Options»؛ «logout با POST+توکن؛ قفل TokenBucket برای LoginGuard؛ PBKDF2 روی هش الکی؛ یک هدر در after_request».
- **T5.3 ⬜ — هویت پایدار برای مدل‌های ذخیره‌شده:** «stale index مدل اشتباه را فعال/حذف می‌کند؛ remove_model بی‌حذف هم {"ok": true}؛ probe 2: {"model_index": true} مدل ۱ را فعال کرد؛ "0"/1.0 سقوط بی‌صدا؛ or کلید خالی را می‌پوشاند»؛ «id پایدار (uuid یا hash name+url)؛ isinstance(idx,int) and not bool؛ ok شرطی؛ if "key" in saved به‌جای or».
- **T5.4 ✅ (PR #33) — کاتالوگ خطای کاربر:** «چهار مسیر استثنای خام (❌ خطا: {e} بدون errorhandler؛ ❌ {job.error}؛ str(e) شبکه)»؛ «errorhandler(500) + ترجمهٔ bounded کلاس‌های شناخته‌شده (AIError/ExecutionError/CompileError)؛ traceback فقط در job log؛ ج۱۵ در PR».
- **T5.5 ✅ (PR #30) — بهداشت state و حافظه:** «TokenBucket._buckets هرگز پاک نمی‌شود (اثبات ۳۰۰۰ IP→۳۰۰۰ ورودی)؛ jobs._prune فقط در start()؛ _collect_finished ثبت با رشتهٔ خالی → خط مکالمه گم؛ memory.py JSON خراب → 500 ابدی»؛ «الگوی RECORDED_MAX/OrderedDict؛ prune در finished()؛ ثبت id فقط بعد از متن؛ قرارداد read_json/backup مثل config».
- **T5.6 ⬜ — lifecycle سایت زندهٔ تولیدشده:** «runtime.stop صفر فراخوانندهٔ بیرونی؛ سرور با start_new_session=True outlives می‌کند»؛ «route ادمین POST /api/stop-site → runtime.stop + نمایش وضعیت؛ تصمیم reuse/kill بین buildها (ج۲۲)».
- **T5.7 ⬜ — پیش‌فرض endpoint fail-closed:** «lib.py:30-31 — DEFAULT_URL ثالث (opencode.ai) + مدل پیش‌فرض هاردکد؛ پرامپت‌های حاوی طراحی محصول بدون انتخاب کاربر به آن می‌روند»؛ «پیش‌فرض خالی + AIError راهنما؛ URL فقط از env/تنظیمات ادمین (ج۵)».
- **T5.8 ✅ (Issue #17, PR #39) — فونت self-host:** «base.html:8، login.html:7، setup.html:7 — بارگیری از fonts.googleapis.com؛ تناقض با ادعای Privacy»؛ «فونت‌ها داخل بسته؛ حذف وابستگی CDN».

### فاز ۶ — «مرده‌زدایی، اعداد و اسناد» (خطوط ۱۸۶-۲۰۲)
- **T6.1 ✅ (Issue #18, PR #43) — حذف مرده‌های تأییدشده:** فهرست کامل: «executor.reset (فقط test_executor.py:143)، USEFUL_KINDS (intake.py:50)، ToolchainError (toolchain.py:57)، projects.listing (projects.py:190)، چهار متد Memory (memory.py:63-86)، Job.tail (jobs.py:131)، SCRIPT_DIR (blueprint_engine.py:59)، شاخهٔ fs: اسمبلر (assembler.py:1012-1016)، write() در reference_rom (:1170-1181)»؛ «تصمیم سرنوشت proposal_runner.py (۵۱۵ خط + حافظهٔ سوم + واژگان واگرا — product یا حذف/انتقال به examples؛ ج۱۲)».
- **T6.2 ⬜ — تکلیف depth="demo":** «از هیچ ورودی قابل دسترس نیست؛ session/app فقط standard/quick»؛ «حذف (~۴۰ خط + rule) یا اتصال به /api/save-depth (ج۱۸)».
- **T6.3 ✅ (Issue #18, PR #43) — پاک‌سازی اعداد افسانه‌ای:** «"۸۱ دستور" در assembler.py:4,91، conftest.py:8,112، executor.py:6,25؛ "75 model calls" در jobs.py:4 و toolchain.py:4 — واقعیت: standard=۸۴/۲۷ opcode، quick=۴۷/۱۸ (سرشماری zone-1)».
- **T6.4 ✅ (Issue #18, PR #43) — اسناد نادرست و بهداشت‌های وب کوچک:** «کامنت نویسندهٔ دومِ غلط (paths.py:60-61)؛ help گمراه‌کنندهٔ --lenient؛ docstring ناقص قفل/هم‌روندی؛ route / همیشه sites=[]؛ _prune_empty دایرکتوری‌های کاربر؛ skills.md بی‌خواننده»؛ «اصلاح/حذف تک‌تک؛ prune فقط داخل مسیرهای manifest».

### فاز ۷ — «معماری، قراردادها و ساده‌سازی» (خطوط ۲۰۶-۲۵۴)
- **T7.1 ✅ (Issue #19, PR #55) — تجزیهٔ blueprint_engine.py به ۴ ماژول + فاساد re-export:** طرح: «blueprint_store (~۲۹۰L: مخزن checkpoint + Budget + پرس‌وجو) • blueprint_units (~۲۰۰L: _run_units + رسترها + دیوار quota) • blueprint_stages (~۱٬۰۵۰L: ۹ جفت build_X/_apply_X stateless) • blueprint_validate (~۳۸۰L: ۷ _check_* + validate + repair) • فاساد ~۳۰۰L با re-export تا session.py:35 و blueprint_runner.py:36 نشکنند»؛ «پیش‌نیاز: T2.1؛ هم‌زمان SCRIPT_DIR حذف و کامنت :501 اصلاح».
- **T7.2 ✅ (#44) — واژگان مشترک گیت‌ها (ریشه‌کن‌کردن واگرایی «نعم»):** «session._YES (۷۷ واژه) vs proposal_runner._YES (۳۹) با ۹+۱۳ واژهٔ یک‌طرفه؛ _LADDER کپی حرف‌به‌حرف»؛ «ماژول کوچک gates_vocabulary با _YES/_NO/_BACK/_FILLER/canned؛ import در session/intake/proposal_runner (یا حذف runner طبق T6.1)؛ T2.4 آن را قفل می‌کند».
- **T7.3 ✅ (Issue #19, PR #46) — ابزارهای مشترک و پایان importهای خصوصی:** «_atomic_write/_contains/_PLACEHOLDERS خصوصی از proposal_engine در blueprint_engine و editor (وارونه)؛ literalهای PROTECTED در سه ماژول؛ بلوک reconfigure(utf-8) ×۴ runner؛ SECTIONS هاردکد»؛ «_atomic_write به core/lib؛ PROTECTED_FILES واحد؛ helper مشترک کنسول؛ isa.SECTIONS import شود».
- **T7.4 ⬜ — پروفایل‌محوری (بستن راه «پروفایل دوم دروغ محبت‌آمیز»):** «_ROLES هاردکد Flask/React؛ _REACT کپی دستی BOOTSTRAP؛ ~۱۵ attribute duck-typing + متن "Flask + React + SQLite" در _bind_stack_to_profile + serve/publish هاردکد»؛ «ROLE به پروفایل (مثل RULES)؛ _REACT از profile.BOOTSTRAP؛ تصمیم ج۱: Protocol/dataclass رسمی یا تک‌پروفایل و حذف ادعا».
- **T7.5 ✅ (Issue #19, PR #37) — determinism واقعی program.json:** «compiled_at/checked_at با زمان محلی ادعای byte-identical را نقض می‌کند؛ تست ماسک: بدون این دو، خروجی بایت‌یکسان»؛ «timestampها به سایدکار یا حذف».
- **T7.6 ✅ (Issue #19, PR #41) — قرارداد ISA کامل:** «est_tokens emit می‌شود ولی در REQUIRED_FIELDS نیست؛ سقف issues[:200] بدون truncated؛ EMIT_UTIL/SEED/ROUTER/TEST/INIT_* فقط describe یک‌خطی می‌بینند»؛ «فیلد به قرارداد بیاید یا حذف؛ شمار کل + truncated:true؛ رندر امضای متدها مثل EMIT_SERVICE».
- **T7.7 ⬜ — مستندسازی/env-کردن ثابت‌های جادویی:** «SPLIT_THRESHOLD=2000 (بی‌منبع)، کف estimate=200، _ITEM_COST ۱۱جفت (فقط ADMIN_PAGE توجیه دارد)، backoff 20s/60s»؛ «هر عدد یک خط "چرا" یا کالیبراسیون؛ SPLIT_THRESHOLD و سقف‌ها env-پذیر (ج۴)».
- **T7.8 ⬜ — کاهش opcode MVP: ادغام admin در EMIT_PAGE:** «operand kind:"admin"؛ دو opcode کم، دو split-plan یکی، check_protection ساده‌تر؛ خروجی unchanged»؛ «تصمیم جلسه + اجرا در compiler_engine + tests».
- **T7.9 ⬜ — مالکیت فیکسچرها و هارنس:** «reference_rom ۱٬۱۹۷L + test_runner ۱٬۷۷۱L = ۵۵٪ ناحیهٔ ۲ داخل src و wheel؛ مصرف‌کنندهٔ تولیدی فقط --reference دموی CLI؛ progress.completed فیکسچر با واژگان غلط — ۷/۱۰ کلید نام‌unit نیستند؛ ROM=۵۱ unit واقعی»؛ «تصمیم (ج۷/۸): tests/ یا engine/roms/ یا ماندن؛ سرنوشت فلگ --reference و حمل هارنس در wheel».
- **T7.10 ⬜ — editor: تصمیم undo و بهداشت:** «لایهٔ reversibility صفر فراخوانندهٔ محصولی در حالی که journal+backup روی هر write پرداخت می‌شود؛ _check_room O(N²) تا MAX_FILES=2000»؛ «یا مصرف واقعی (rollback تا mark() هنگام halted در Executor.run) یا حذف undo/rollback/mark/revert_to/delete و ماندن journal به‌عنوان ledger (ج۲۶)؛ شمارندهٔ فایل کش شود».
- **T7.11 ✅ (#47) — session و حلقهٔ محصول:** شش مدرک (کلید مرده core_goal در _describe_proposal؛ شکست proposal بدون گره/resume-hint؛ «نه» گیت install → LIVE دوگانه؛ notes بی‌سقف؛ load_proposal blank بی‌صدا؛ double-fetch و _CORRECTION دوتر)؛ شرح: «خلاصهٔ پروپوزال = one_liner + ۴ feature + "X/58 پاس ناموفق گیت"؛ catch الگوی blueprint؛ state سوم (ARCHIVED)؛ سقف notes؛ backup .broken مثل config؛ پاک‌سازی fetch».
- **T7.12 ✅ (Issue #19, PR #45) — بهداشت سازنده‌های blueprint و runnerها:** «next(...) بدون default → StopIteration از توری except؛ خطای budget-zero پنهان؛ proposal تأییدنشده با هشدار ساخته می‌شود؛ test_runner خروجی در src و results سراسری؛ _script_share دو نسخه؛ score>=90 AI-DEPENDENT بدون برچسب»؛ شرح: «next(..., None) + AIError؛ فلگ --yes-unconfirmed؛ OUTPUT_DIR به tempdir؛ یک نسخهٔ فرمول سهم خط؛ برچسب جدای چک‌های مدل‌وابسته».

### فاز ۸ — «سرعت و اولین build زنده» (خطوط ۲۵۸-۲۷۰)
- **T8.1 ⬜ — موازی‌سازی و کش:** «executor کاملاً ترتیبی روی DAG مستقل؛ poll هر ۲ ثانیه یک Session(cfg()) کامل می‌سازد (~۴۵۰ خواندن دیسک در build ۱۵دقیقه‌ای)»؛ «فقط پس از گاردهای فاز ۲: اجرای موازی دستورهای مستقل، کش پاسخ‌های یکسان، حافظهٔ session در poll».
- **T8.2 ⬜ — اولین build زندهٔ کامل:** «نیازمند کلید API واقعی؛ TODO.md اذعان می‌کرد هیچ build زندهٔ کاملی انجام نشده»؛ «با کلید واقعی کاربر، quick پیش‌فرض؛ معیار موفقیت: پرامپت → سایت زنده < ۱۰ دقیقه، تکرارپذیر، بدون استثنای خام؛ گزارش اعداد واقعی» — (معیار همان پلی‌بوک T8.2 است).
- **T8.3 ⬜ — ممیزی نهایی C1ها:** «بعد از build زنده، هر ۶ C1 روی سناریوی واقعی آزموده و تیک نهایی؛ به‌روزرسانی README/TODO با اعداد واقعی».

### پیوست الف — «نگاشت یافته→تسک» (خطوط ۲۷۴-۴۳۸)
هشت جدول کامل با شناسه/شدت/فایل:خط/یافته/تسک:
- **الف-۱ zone-1 (خطوط ۲۷۶-۲۹۶):** ۱۶ یافتهٔ Z1-1..Z1-15 + ردیف MVP (حذف timestamp، ROLE به پروفایل، تکلیف گیت usecase، ادغام admin در EMIT_PAGE)؛ مثال‌ها: Z1-1 rom:usecase تئاتر→T4.4؛ Z1-2 byte-identical نقض→T7.5؛ Z1-3 _ROLES هاردکد→T7.4؛ Z1-4 DEFAULT_URL→T5.7؛ Z1-6 «۸۱ دستور»→T6.3؛ Z1-13 شاخهٔ fs: مرده→T6.1؛ Z1-14 est_tokens خارج از قرارداد→T7.6.
- **الف-۲ zone-2 (خطوط ۲۹۸-۳۱۳):** ZB-1..ZB-11 + MVP؛ شامل C1 توقف (ZB-1)، تورم calls_used (ZB-2)، عبور context/architecture از گیت attempts (ZB-3)، selftest یتیم (ZB-5)، مرده‌ها و next() بدون default و budget-zero (ZB-8..ZB-11).
- **الف-۳ zone-3 (خطوط ۳۱۵-۳۳۷):** ZC-1..ZC-19؛ شامل C1 recompile (ZC-1)، VERIFY بدون attempts (ZC-2)، retirement ابدی (ZC-3)، سه کلاس گیت import/decorator (ZC-4..ZC-6)، _describe_proposal کلید مرده (ZC-7)، model_index شل (ZC-8)، چهار مسیر استثنای خام (ZC-9)، quick فقط compile (ZC-10)، پوشش صفر editor/gates/IntakeSession/proposal_runner (ZC-11)، واگرایی _YES/LADDER (ZC-13).
- **الف-۴ zone-4 (خطوط ۳۳۹-۳۶۵):** ZD-1..ZD-22 + ردیف افقی؛ شامل دو C1 (origin ادمین/سرقت کلید ZD-1؛ PID recycling ZD-2)، TokenBucket بدون پاک‌سازی (ZD-5)، LoginGuard بدون قفل (ZD-6)، Active Model غلط (ZD-7)، memory JSON خراب (ZD-9)، تسولوژی (ZD-10)، free_port TOCTOU (ZD-18)، فونت گوگل (ZD-20).
- **الف-۵ zone-2-crosscheck (خطوط ۳۶۷-۳۸۵):** XB-1..XB-14 + ردّ false positive («ain]» در ci.yml آرتیفکت نمایش بود — «پیوست ب»).
- **الف-۶ zone-3-crosscheck (خطوط ۳۸۷-۴۰۵):** XC-1..XC-15؛ «نعم» عربی→job پولی (XC-2)، ۵ کلاس NameError از گیت‌ها رد (XC-3)، undo مرده (XC-4)، proposal_runner CLI دوم/حافظهٔ سوم (XC-9).
- **الف-۷ zone-4-crosscheck (خطوط ۴۰۷-۴۳۰):** XD-1..XD-20؛ اجماع توقف (XD-1)، دروغ‌های login (XD-2)، کلید فعال به URL دلخواه + SSRF probe (XD-5)، اقتصاد ۱۵/۶+۶+۶ (XD-6)، سایت زنده بدون مسیر توقف (XD-7)، CSRF بدون تست رد (XD-8 mutation)، پروفایل دوم نیمه‌کاره ~۱۵ attribute (XD-9)، «تست skip = سبز» (XD-14).
- **الف-۸ crosscheck-A (خطوط ۴۳۲-۴۳۸):** جدول ۳ ردیفی: ۶ C1→T1.1–T1.6؛ «MVP مشترک ۶گانه» (should_stop • origin جدا • CI step • سیاست attempts • مرده‌زدایی • تست‌های منفی)؛ «تناقض‌حل‌شده» (ci.yml سالم؛ SSRF ادغام در C1-2).

### پیوست ب — «یافته‌های ردشده (false positive)» (خطوط ۴۴۲-۴۴۵)
دو رد: (۱) «"ci.yml:6 خراب است": رد شد. بازرسی بایت‌به‌بایت git blob + yaml.safe_load: فایل سالم است؛ رشتهٔ "ain]" آرتیفکت نمایش ترمینال بود (بلعیده‌شدن [m). درس: برای ادعای بایتی، خروجی ترمینال مبنای گزارش نیست»؛ (۲) «"دکمهٔ توقف کلاً سیم‌کشی شده" (ادعای فاز ۵ rescue): ناقص — فقط build/install؛ proposal/blueprint باقی بودند (سه گزارش مستقل) → T1.1».

### پیوست ج — «سؤال‌های باز تجمیعی (مصرف T0.2)» (خطوط ۴۴۷-۴۵۳)
۲۶ سؤال شماره‌دار با نگاشت به تسک: از zone-1: (۱) پروفایل دوم→T7.4، (۲) گیت usecase→T4.4، (۳) عدد ۸۱→T6.3، (۴) SPLIT_THRESHOLD→T7.7، (۵) DEFAULT_URL→T5.7؛ از zone-2: (۶) SCENARIOS شبانه→T2.1، (۷) reference_rom→T7.9، (۸) wheel هارنس→T7.9، (۹) رفتار توقف→T1.1، (۱۰) شمارش رسمی ۲۲۱→T2.1؛ از zone-3: (۱۱) recompile مسیر صریح→T1.3، (۱۲) سرنوشت proposal_runner→T6.1، (۱۳) سیاست reset attempts→T3.4، (۱۴) model_index→T5.3، (۱۵) کاتالوگ خطا→T5.4، (۲۵) زبان عربی→T7.2؛ از zone-4: (۱۶) مرز RCE→T1.2، (۱۷) quick semi-persist→T3.6، (۱۸) demo→T6.2، (۱۹) offline-first→T5.8، (۲۰) reverse proxy→T5.1، (۲۱) اسلایدهای login→T1.6، (۲۲) lifecycle سایت→T5.6، (۲۴) import_check StubModel→T2.5؛ از zone-3-crosscheck: (۲۳) کلاس A/F تست‌های سمی→T4.3، (۲۶) undo editor→T7.10.

### پانوشت (خط ۴۵۷)
«ساخته‌شده توسط ایجنت A از دل ۷ گزارش بازبینی + crosscheck + playbook — همهٔ ~۱۱۵ یافتهٔ خام نگاشت شده‌اند (پیوست الف)؛ هیچ یافته‌ای بدون تسک یا تصمیم مستند نمانده است. پس از هر merge، همین فایل با [x] و پیوند PR به‌روز شود.»

## ۶) پوشش ترتیبی فایل (هیچ بازه‌ای جا نیفتد)

| خطوط | چه چیزی هست | چرا لازم است |
|---|---|---|
| ۱-۸ | عنوان، منابع، قانون تیک، آمار، جدول کارت‌های Issue | شناسنامهٔ فهرست و ردگیری GitHub |
| ۱۰-۲۱ | جدول تخصیص ۴ ایجنت + مالک + تیم کامل + پرامپت‌های شروع | مالکیت اجرایی |
| ۲۵-۴۴ | فاز ۰ (T0.1–T0.5) | هم‌آوری تیم پیش از PR کد |
| ۴۷-۷۱ | فاز ۱ (T1.1–T1.6، شش C1) | فوریت‌های کشنده |
| ۷۵-۹۵ | فاز ۲ (T2.1–T2.5) | گاردهای رگرسیون و CI |
| ۹۹-۱۲۲ | فاز ۳ (T3.1–T3.6) | اقتصاد بودجه/کال |
| ۱۲۶-۱۴۶ | فاز ۴ (T4.1–T4.5) | گیت‌های صحت و NameError |
| ۱۵۰-۱۸۲ | فاز ۵ (T5.1–T5.8) | وب/امنیت/صداقت |
| ۱۸۶-۲۰۲ | فاز ۶ (T6.1–T6.4) | مرده‌زدایی و اعداد |
| ۲۰۶-۲۵۴ | فاز ۷ (T7.1–T7.12) | معماری و قراردادها |
| ۲۵۸-۲۷۰ | فاز ۸ (T8.1–T8.3) | سرعت و build زنده |
| ۲۷۴-۳۳۷ | پیوست الف-۱..الف-۳ (zone-1/2/3) | اثبات نگاشت یافته‌ها |
| ۳۳۹-۴۳۸ | پیوست الف-۴..الف-۸ (zone-4، سه crosscheck، crosscheck-A) | ادامهٔ نگاشت + MVP مشترک |
| ۴۴۲-۴۴۵ | پیوست ب (false positive) | صداقت فرایند — ردّ ادعاها با مدرک |
| ۴۴۷-۴۵۳ | پیوست ج (۲۶ سؤال باز) | مواد تصمیم جلسهٔ T0.2 |
| ۴۵۵-۴۵۸ | پانوشت سازنده | امضای فرایند و قاعدهٔ به‌روزرسانی |

## ۷) بازبینی سخت‌گیرانه

- **ناسازگاری وضعیت با واقعیت مخزن — مهم‌ترین نکته:** سند «نسخهٔ ۱ پس از بازبینی» است و تسک‌های `[ ]` باقی‌مانده‌اش (T1.3، T2.5، T3.4، T3.6، T4.3، T4.4، T5.1، T5.3، T5.6، T5.7، T6.2، T7.4، T7.7، T7.8، T7.9، T7.10، T8.1–T8.3 و T0.2–T0.5) به‌روزرسانی نشده‌اند تا وضعیت commit فعلی: چند موردش بعداً در Fast Mode عمداً پیاده شد — **T3.6** (صداقت quick) با proposal تک‌کالی/quick_blueprint/بودجه‌های quick در 5.13.x عملیاتی شد ولی سند هنوز بدون تیک است؛ **T5.7** (DEFAULT_URL fail-closed) با مقدار فعلی `lib.py` باید بازبینی شود (وضعیت فعلی از خود lib.py تأیید می‌شود که ثابت DEFAULT_URL هنوز در خطوط اولیه است — یعنی تسک هنوز واقعاً باز است). تیک‌نخوردن‌ها نه لزوماً دروغ‌اند نه حقیقت؛ سند وضعیتِ لحظهٔ 5.12/پیش-Fast-Mode را نگه داشته (C3 — «سند همیشه سبز» نیست).
- **خط ۴ و ۷۹ — عدد «۲۲۱» دوگانه:** قانون تیک «pytest -q (۲۲۱) + خودآزمایی موتور» و T2.1 «تقارن فریبندهٔ ۲۲۱==۲۲۱» — در commit فعلی pytest=۵۳۵+ و selftest=۲۲۱ (دیگر برابر نیستند). قاعدهٔ تیک با عدد ثابت نوشته شده و منسوخ است (C3).
- **خط ۵۷ — T1.3 بدون Issue:** «Issue #—» نشان می‌دهد کارت GitHub هرگز برای این C1-پیوست ساخته/پیوند نشد؛ به‌علاوه طبق worklog (Task 27، فیکس 5.13.1) dispatch بر اساس build_depth اضافه شد که بخشی از سطح ریسک recompile را تغییر داده؛ اما پیوند این تسک به آن فیکس هرگز در سند ثبت نشد (C3 — شکاف ردگیری).
- **خط ۱۰۱ — غلط تایپی:** «refund/sharچ» (share). (C3)
- **خط ۴۴ — توکن و T0.4:** سند می‌گوید توکن «اگر جایی لو رفته باشد دسترسی کامل repo دارد» — خودِ توکن در تاریخچهٔ PR/worklogها مذکور است؛ وضعیت rotate فعلی: نامشخص از داخل ریپو.
- **URLهای Issue (خط ۸) به ریپوی منقضی MohannaFateh** اشاره دارند؛ بعد از مهاجرت BitEngineX همهٔ پیوندهای مستقیم شکسته‌اند (C3).
- **ساختار دادهٔ یافته‌ها** (پیوست الف) خوب است اما به‌صورت جدول ثابت است، نه ماشین‌قابل‌خواندن (JSON/YAML)؛ نگاشت «۱۱۵ یافته» فقط انسانی قابل audit است (C3، ذائقه‌ای).
- به‌عنوان سند، دروغ ساختاری یا مدرک بی‌پشتوانه در آن دیده نشد؛ استنادهای `فایل:خط` فراوان و قابل ردگیری‌اند.

## ۸) اتصال‌ها

- **چه چیزهایی به آن ارجاع می‌دهند:** `AGENT_WORKFLOW.md` (خطوط ۱۵، ۴۸، ۶۸، ۷۷: TASKS.md «منبع کامل شرح/مدرک هر تسک»)؛ `T8.2_LIVE_BUILD_PLAYBOOK.md` (خط ۵: «معیار این پلی‌بوک همان معیار T8.2 در docs/TASKS.md»)؛ Issue #6 TRACKER. در `src/` و `tests/` ارجاعی نیست.
- **چه چیزهایی را ارجاع می‌دهد:** ۷ گزارش `docs/reviews/`؛ `AGENT_BRIEFING.md`؛ `AGENT_WORKFLOW.md`؛ `REVIEW_PLAN.md`؛ `CONTRIBUTING.md`؛ `prompts/agent-*.md`؛ ده‌ها `فایل:خط` از src (مهم‌ترین‌ها: blueprint_engine/session/executor/compiler_engine/app.py/repair/toolchain/runtime/editor/intake/proposal_engine/test_runner/reference_rom/lib/paths/isa/assembler/compiler_runner/profile flask_react_sqlite/memory/jobs/projects/config/templates)؛ پیوندهای PR #21–#55 و Issue #6–#20.
- **اثر ملموس در کد فعلی:** وجود `blueprint_store.py`، `blueprint_validate.py` (T7.1)، `tests/test_engine_selftest.py` (T2.1)، `tests/test_editor.py`/`test_proposal_gates.py` (T2.3)، کاتالوگ خطا در web/app.py (T5.4)، فونت self-host (T5.8) و جدول QUICK_STAGE_LIMITS (بعداً T3.6) — همه ردپای مستقیم همین فهرست‌اند.
