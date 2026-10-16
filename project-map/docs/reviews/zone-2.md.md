# مستند کامل فایل `docs/reviews/zone-2.md`

> تولیدشده در بازبینی عمیق ۴-عاملی LAZARUS · commit 00c699e · tag v5.13.3 · تاریخ 2026-10-16

## ۱) شناسنامه

| ویژگی | مقدار |
|---|---|
| مسیر | `docs/reviews/zone-2.md` |
| تعداد خطوط | ۶۸ (wc: ۶۹ با خط پایانی) |
| نوع فایل | Markdown — گزارش بازبینی ناحیهٔ ۲ |
| جایگاه در پکیج | گزارش رسمی ایجنت B (موتور بلوپرینت و ماشین‌های اجرا)؛ ورودی پیوست الف-۲ِ TASKS.md |
| خلاصهٔ یک‌خطی | «سالم‌تر از شهرتش، ولی با یک دروغ UI و دو حساب‌سازی غلط»: C1=1 (توقف دروغین blueprint)، C2=4 (تورم calls_used، عبور context/architecture از گیت attempts، کامنت GIL گمراه‌کننده، selftest یتیم از CI)، C3=5 |

## ۲) جایگاه در معماری

این گزارش ناحیهٔ ۲ (`blueprint_engine.py` ۲٬۲۶۴، `blueprint_runner.py` ۱۸۰، `test_runner.py` ۱٬۷۷۲، `reference_rom.py` ۱٬۱۹۷) را خط‌به‌خط خوانده و «نقشهٔ جریان» استاندارد blueprint را مستند کرده: `session._run_blueprint (session.py:571) → build_blueprint (blueprint_engine.py:2032)` با ۱۰ stage و ThreadPool سه‌worker (خطوط ۱۹-۲۹). یافته‌هایش مستقیماً شکل کد فعلی را ساخت: پیشنهاد MVP شماره ۳ (تجزیهٔ ۴ ماژولی با بلوک‌های B1–B8 و خط‌های دقیق) عیناً به T7.1 و سپس `blueprint_store.py`/`blueprint_validate.py` تبدیل شد؛ C1 توقف به T1.1 (PR #29)؛ C2 selftest به T2.1 (PR #32، `tests/test_engine_selftest.py`). مصرف‌کنندهٔ گزارش: جلسهٔ تیم، TASKS، crosscheck-A.

## ۳) وابستگی‌ها (import ها)

Markdown؛ ارجاع‌های مفهومی:

| منبع ارجاع‌شده | نوع | برای چه |
|---|---|---|
| برنچ `review/zone2-B`، baseline pytest 221 (خط ۳) | نسخه‌بندی | «قبل و بعد از بازبینی، بدون تغییر کد» |
| `session.py:571/597-602/623/860-884`، `app.py:532-533`، `jobs.py:4-5` | مدرک | زنجیرهٔ stop و نمایش calls_used |
| `blueprint_engine.py` (بازه‌های متعدد: 124-306، 309-415، 481-589، 592-1601، 1604-1886، 1889-1976، 1979-2265 و…) | موضوع اصلی | ۸ بلوک و ۷۰ واحد top-level |
| `blueprint_runner.py`، `test_runner.py`، `reference_rom.py` | موضوع | سه فایل دیگر ناحیه |
| `toolchain.py:343,357`، `executor.py:455` | شاهد بین‌ناحیه | الگوی صحیح چک stopping |
| `.github/workflows/ci.yml:21`، `pyproject.toml:28-29` | مدرک CI | فقط pytest اجرا می‌شود |
| `tests/conftest.py:115-116`، `compiler_runner.py:167-168,292-300` | مصرف‌کنندگان reference_rom | شمارش rg |
| `chat.html:307` | مدرک ادعای UI | «worker polls the flag» |
| AST (برای نگاشت reference_rom) | ابزار | «۱۰۰٪ نگاشت ساختاری» |

## ۴) ثابت‌ها و متغیرهای سطح ماژول

| نام (فرایندی) | نوع | مقدار | نقش و اثر |
|---|---|---|---|
| نتیجهٔ ناحیه | شمارش | C1=1، C2=4، C3=5 (خط ۷) | جمع‌بندی |
| تعداد فراخوانی blueprint | عدد زمان‌مند | ~۷۵ (با استناد به jobs.py:4-5) (خط ۱۱) | سنگینی فاز |
| probe تورم | نسبت | «۶ فراخوانی واقعی، ۲۰ شارژشده (۳.۳×)» | اثبات C2-1 |
| probe attempts | اعداد | attempts = 1,2,3 با سقف ۲ و retry ادامه‌دار | اثبات C2-2 |
| MAX_WORKERS | عدد | ۳ (خط ۲۳ و سؤال ۵) | ThreadPool |
| آمار خوانش | اعداد | 4/4 ماژول؛ ~۹۷ واحد top-level (۷۰ blueprint_engine، ۱۵ test_runner، ۹ reference_rom، ۳ blueprint_runner)؛ ۵ ادعای اجرایی؛ ۶ ادعای rg | DoD |
| بلوک‌های B1–B8 | نقشه | B1 ذخیره‌سازی+Budget (:124-306) • B2 کمک‌دامنه (:309-415) • B3 کیت prompt (پراکنده) • B4 درایور واحد (:481-589) • B5 سازنده‌ها/اعمال‌کننده‌های ۹ مرحله (:592-1601) • B6 validator (:1604-1886) • B7 repair (:1889-1976) • B8 گزارش+ارکستراسیون (:1979-2265) | مبنای طرح تجزیه |
| طرح ۴ ماژولی | پیشنهاد | blueprint_store (B1+B2 ~۲۸۰L) • blueprint_stages (B3+B5 ~۱٬۳۰۰L) • blueprint_validate (B6 ~۲۹۰L) • blueprint_engine (B4+B7+B8 ~۴۰۰L) | خط ۶۰ |

## ۵) فهرست کامل بخش‌های سند + خلاصهٔ وفادار هر بخش (هر یافته منتقل شود)

### هدر + خلاصهٔ اجرایی (خطوط ۱-۱۵)
«برنچ: review/zone2-B • baseline: pytest -q → 221 passed (قبل و بعد از بازبینی، بدون تغییر کد)». حالت کلی: «سالم‌تر از شهرتش، ولی با یک دروغ UI و دو حساب‌سازی غلط»، یافته‌ها C1=1، C2=4، C3=5. سه خطر: (۱) «دکمهٔ stop در فاز blueprint کار نمی‌کند و app.py خلافش را ادعا می‌کند (C1). بلوپرینت گران‌ترین و طولانی‌ترین فاز است (~۷۵ فراخوانی؛ jobs.py:4-5) و نه سیگنال job.stopping را می‌بیند و نه هیچ callback توقفی دارد. مستندات /api/stop (app.py:532-533) مدعی "cooperative checks inside every long stage" است — برای این فاز دروغ است»؛ (۲) «progress.calls_used هنگام دیوار quota دروغ می‌گوید (C2، با اجرا اثبات شد): ۲۰ واحد شارژ شد برای ۶ فراخوانی واقعی. این عدد به کاربر نمایش داده می‌شود»؛ (۳) «عمیق‌ترین suite پروژه (test_runner.py با ۲۲۱ چک آفلاین) هرگز در CI اجرا نمی‌شود (C2). تقارن عددی "۲۲۱ passed در pytest" و "۲۲۱ Checks در test_runner" یک تلهٔ حاکمیتی است». نکتهٔ انصاف: «blueprint_engine.py فاجعه نیست. سند داخلی‌اش صادقانه است، checkpointing درست است، validation "fail closed" است و ساختار بلوکی تمیزی دارد؛ مشکل اصلی این ناحیه "جای اشتباه چیدن" است، نه "خرابی"».

### «نقشهٔ جریان ناحیهٔ ۲» (خطوط ۱۷-۳۱)
دیاگرام متنی: `session._run_blueprint (session.py:571) └─ work(job) → blueprint_engine.build_blueprint (:2032) [فاز job]`؛ Stage 1-2: «build_context / build_architecture (تک‌واحدی، budget.take() → :2095/:2119)»؛ Stage 3-8: «_run_units (:486) [ThreadPool 3 worker] — برای هر واحد: budget.take() (:534) → guarded → worker (build_*) → as_completed → apply_result (ترد main) → mark_done → save_blueprint»؛ Stage 9: «validate (بومی، رایگان) (:1859)»؛ Stage 10: «repair → forget → _run_units(retry_failed=True) (:1944)»؛ «CLI موازی: blueprint_runner.main → همان build_blueprint (shell نازک، ۱۸۰ خط)». نکتهٔ حیاتی: «تنها کانال ورودی به این موتور progress: Callable[[str], None] است — خروجی یک‌طرفه، بدون هیچ مسیر بازگشت برای "بایست"».

### جدول یافته‌ها (خطوط ۳۳-۴۷) — ۸ ردیف
- **C1 blueprint_engine.py:2032-2042 + session.py:597-602 + app.py:532-533** — «build_blueprint هیچ پارامتر توقف ندارد و _stage_reporter (session.py:860-884) فقط log/counter است و هرگز job.stopping را نمی‌خواند. مدرک: rg -n stopping src/lazarus/engine/ → فقط یک رشتهٔ لاگ در :2135؛ چک واقعی فقط در toolchain.py:343,357 و executor.py:455. chat.html:307 به کاربر می‌گوید "worker polls the flag"»؛ پیشنهاد: «پارامتر should_stop: Callable[[], bool] | None به build_blueprint و _run_units؛ چک در ابتدای as_completed، داخل guarded و در halted؛ work(job) آن را به job.stopping بدهد. ~۱۵ خط، هم‌الگو با toolchain».
- **C2 :534 + :524-529 (تورم calls_used)** — «budget.take() هنگام submit شارژ می‌کند، ولی guarded وقتی دیوار بالاست بدون فراخوانی واقعی raise می‌کند. اثبات (probe 1): ۲۰ واحد ردشده → ۶ فراخوانی واقعی، ۲۰ شارژشده (۳.۳×). تست موجود (test_runner.py:438-451) فقط سقف را چک می‌کند، نه حساب‌سازی»؛ «calls_used در blueprint_report (:2001) و show_report (blueprint_runner.py:103) به کاربر نمایش داده می‌شود؛ "هزینهٔ عمر" بعد از هر طوفان 429 دیگر قابل‌اعتماد نیست»؛ پیشنهاد: «Budget.refund() یا شارژ بعد از خروج worker».
- **C2 :2093-2108/:2117-2131 vs :72-75 و :509 (گیت attempts)** — «واحدهای context و architecture از گیت MAX_UNIT_ATTEMPTS عبور نمی‌کنند (گیت فقط در _run_units:509 است). probe 2: سه resume پیاپی با context عمداً خراب → attempts=1,2,3 و همچنان retry. مستند :72-74 می‌گوید "Retrying it on every resume would burn quota forever" — برای همین دو واحد برقرار نیست»؛ «exhausted_units (:211) هم آن را نمی‌بیند، پس session.py:623 وضعیت را "waiting on quota" تفسیر می‌کند نه "تاکل‌ناپذیر"»؛ پیشنهاد: همان گیت + افزودن به exhausted_units.
- **C2 :500-501 (کامنت GIL)** — «docstring ادعا می‌کند "apply_result runs on the main thread only, which is why no lock is needed around data" — گمراه‌کننده: ترد‌های worker همزمان می‌خوانند (هر build_* roster/context/architecture را از همان data می‌خواند) در حالی که ترد main می‌نویسد (append/rebind). امروز فقط به لطف GIL و انضباط append/rebind امن است؛ با free-threaded 3.13t یا هر بازسازی in-place می‌شکند. budget.walled در guarded هم بدون قفل خوانده می‌شود (بی‌خطر ولی بی‌سند)»؛ پیشنهاد: «snapshot ورودی‌های prompt قبل از dispatch، یا اصلاح صادقانهٔ کامنت + ثبت invariant ("نویسنده فقط main، خواننده‌ها فقط append-safe")».
- **C2 ci.yml:21 + pyproject.toml:28-29 + test_runner.py:1-24 (selftest یتیم)** — «test_runner.py با ۲۲۱ چک آفلاینِ سبز (اجرا شد) عمیق‌ترین پوشش پروژه را دارد — Budget، دیوار quota، self-heal چک‌پوینت قدیمی، validator با فیکسچر عمداً خراب (_broken_blueprint:249)، نظم reads/writes کامپایلر، determinism اسمبلر، confinement ادیتور — ولی CI فقط pytest -q روی tests/ اجرا می‌کند و rg نشان می‌دهد extract_json/gate_answer/_run_units/Budget/apply_change/assemble_program/_component_contract در tests/ صفر مصرف دارند»؛ «رگرسیون در validator فردا اول در production دیده می‌شود»؛ پیشنهاد: «یک step به CI: python -m lazarus.engine.test_runner --offline (فوری، صفر هزینه)؛ بلندمدت: تبدیل به ماژول‌های pytest».
- **C2 test_runner.py در src (۱٬۷۷۱ خط)** — «یک فریم‌ورک تست دست‌ساز (record/banner/results سراسری، خروج sys.exit) داخل بستهٔ production؛ با pytest موازی است، توسط pytest قابل اجرا نیست. نامش با blueprint_runner/compiler_runner/proposal_runner قافیه می‌شود و بدفهمیِ "دو runner با منطق مشابه" را ساخته — پاسخ مأموریت ۵: منطق build مشترکی وجود ندارد؛ blueprint_runner فقط shell نازک build_blueprint است؛ ادغام‌شان اشتباه است، جداسازی جای‌شان درست است»؛ پیشنهاد: «انتقال به tests/engine_selftest/ به‌صورت pytest (چک‌ها ۱:۱ ترجمه می‌شوند)؛ فعلاً حداقل تغییر نام به selftest.py + step در CI».
- **C3 reference_rom.py + :1170-1181** — «مصرف‌کنندگان با rg: tests/conftest.py:115-116، test_runner.py:695,698,709,710,721,945,947,1060,1061، compiler_runner.py:167-168 (fallback _blueprint_for) و :292-300 (فلگ --reference)، سلف‌چک __main__. در مسیر تولید (session/executor/toolchain/web) صفر. پس "مرده" نیست ولی fixture تستیِ جاافتاده در بستهٔ production است (~۶.۴٪ کل کدبیس). ضمناً write() صفر مصرف‌کننده دارد (rg exit=1) و ادعای docstring خودش (:1173) دربارهٔ مسیر --blueprint compiler_runner نادرست است — آن مسیر blueprint() مصرف می‌کند نه write()»؛ پیشنهاد: «write() حذف شود؛ فایل به tests/fixtures/ (یا lazarus/fixtures/) برود».
- **C3 blueprint_engine.py:52-54** — «import سه عضو خصوصی از خواهر: _atomic_write، _contains، _PLACEHOLDERS از proposal_engine — _atomic_write ابزار عمومی است در ماژول اشتباه؛ بقیه قرارداد placeholder را پنهانی بین دو ماژول گره می‌زند. تغییر بی‌خبر این اعضا، validator را خاموش می‌شکند (دقیقاً همان چیزی که تست ندارد)»؛ پیشنهاد: «انتقال به lib.py یا textutil.py؛ import عمومی و صریح».
- **C3 reference_rom.py:1151-1153** — «progress.completed با گرامر واحدِ بیگانه پر شده ("classes", "methods", "enums", "use_cases" به‌جای class:X, methods:X:N, usecases:N)؛ امروز بی‌ضرر ولی خواننده را به قرارداد غلط عادت می‌دهد».
- **C3 blueprint_engine.py:1913/:1936** — «next(m for m in ... if m["id"] == rest) بدون default — اگر ماژول بین validate و repair غیب شود، StopIteration→RuntimeError؛ در جریان فعلی غیرقابل وقوع»؛ پیشنهاد: next(..., None) + AIError.
- **C3 blueprint_engine.py:2110-2112** — «اگر budget.take() در stage 1 رد شود (مثلاً --max-calls 0 از blueprint_runner که type=int بدون کف است)، خطا "no design context - nothing downstream can be built" است — علت واقعی (بودجه) پنهان می‌شود»؛ پیشنهاد: تفکیک مسیر «بودجه صفر» از «context نبود».

### «آمار خوانش» (خطوط ۴۹-۵۴)
«4/4 ماژول — blueprint_engine 2,264/2,264 کامل (۵ گذر) • blueprint_runner 180/180 • test_runner 1,772/1,772 • reference_rom: ۱۰۰٪ نگاشت ساختاری (AST: همهٔ ۹ تابع و ۲۵ بلوک دیتا با بازهٔ خط) + خوانش کامل سر/میانه/دنباله و بلوک‌های منطقی؛ متن literal فیکسچر نمونه‌خوانی شد نه کلمه‌به‌کلمه»؛ «~۹۷ واحد top-level»؛ «۵ ادعای اجرایی: baseline 221 • test_runner --offline → 221/221 • probe تورم (۶/۲۰) • probe attempts (3>2) • grep stopping (فقط رشتهٔ لاگ)»؛ «۶ ادعای rg: مصرف‌کنندگان reference_rom، مرده‌بودن write()، جایگاه چک‌های stopping، شکاف پوشش tests/ (۷ نماد صفر)، مصرف‌کنندگان build_blueprint، خطای YAML در ci.yml:6 (branches: ain] — برای ناحیهٔ D ثبت شود)».

### «پیشنهاد ساده‌سازی MVP (سه پیشنهاد)» (خطوط ۵۶-۶۰)
(۱) «سیم‌کشی stop به بلوپرینت — ~۱۵-۲۰ خط + یک پارامتر در session.py:597؛ ریسک نزدیک صفر (checkpointing موجود یعنی هیچ کاری از دست نمی‌رود)»؛ (۲) «تست واقعی به CI — یک step (+ انتقال تدریجی به pytest)؛ ریسک صفر (چک‌ها الان هم سبزند)»؛ (۳) «تجزیهٔ blueprint_engine.py به ۴ ماژول (جزئیات B1–B8 و طرح ۴ ماژولی در جدول بخش ۴ همین مستند)؛ هزینه: جابجایی مکانیکی ~۱ روز + اصلاح import در ۴-۵ مصرف‌کننده؛ فایده: validator و stages بدون ترد/AI تست‌پذیر می‌شوند؛ ریسک کم — با همان ۲۲۱+۲۲۱ چک تأیید می‌شود».

### «سؤال‌های باز» (خطوط ۶۲-۶۸)
پنج سؤال: (۱) «C1 را در فاز proposal هم داریم؟ (session.py:529 همان الگوی _stage_reporter را برای proposal می‌سازد و proposal_engine هم قطعاً چک توقف ندارد — ناحیهٔ ۳ تأیید/تکذیب کند)»؛ (۲) «شمارش "۲۲۱ رسمی" تیم کدام است؟»؛ (۳) «reference_rom به tests/ برود یا lazarus/fixtures/ بماند؟ رفتن به tests/ یعنی فلگ --reference باید بیرون بستهٔ نصبی را بخواند یا حذف شود — تصمیم محصول است»؛ (۴) «سیاست خطای ci.yml:6 (branches: ain]): عمدی بوده یا خرابی؟ اگر خرابی است، از کِی push به main بدون CI رفته؟ (مالکیت: ناحیهٔ D)» — (بعداً در crosscheck §۴-۱ رد شد: فایل سالم بود)؛ (۵) «آیا MAX_WORKERS=3 بدون قفل روی خواندن‌های همزمان data، سیاست رسمی ما روی 3.12 می‌ماند یا برای free-threaded 3.13t برنامه داریم؟ (بسته به پاسخ، C2-4 "سند" می‌خواهد یا "قفل")».

## ۶) پوشش ترتیبی فایل (هیچ بازه‌ای جا نیفتد)

| خطوط | چه چیزی هست | چرا لازم است |
|---|---|---|
| ۱-۳ | هدر برنچ/baseline | نسخه‌بندی و اثبات READ-ONLY |
| ۵-۱۵ | خلاصهٔ اجرایی + ۳ خطر + نکتهٔ انصاف | جمع‌بندی قضاوت |
| ۱۷-۳۱ | نقشهٔ جریان ۱۰-stage + نکتهٔ حیاتی یک‌طرفه بودن progress | مأموریت «نقشهٔ جریان» |
| ۳۳-۴۷ | جدول ۸ یافته (۱ C1 + ۴ C2 + ۵ C3 — در واقع ۱ C1، ۴ C2، ۵ C3 با دو ردیف C3 reference_rom) | محتوای اصلی |
| ۴۹-۵۴ | آمار خوانش (۵ اجرایی + ۶ rg) | DoD |
| ۵۶-۶۰ | سه پیشنهاد MVP | ورودی تصمیم |
| ۶۲-۶۸ | پنج سؤال باز | مواد جلسه |

## ۷) بازبینی سخت‌گیرانه

- **خط ۷ — جمع C3:** خلاصه می‌گوید «C3=5» ولی جدول یافته‌ها ۴ ردیف C3 دارد (reference_rom، import خصوصی، progress گرامر، next بدون default، budget-zero = در واقع ۵ ردیف C3؛ درست است). شمارش: 1 C1 + 4 C2 + 5 C3 = 10 یافته — با TASKS الف-۲ (C1=1، C2=4، C3=5) سازگار است. سازگار؛ اشکالی نیست.
- **خط ۱۱ — «~۷۵ فراخوانی؛ jobs.py:4-5»:** عدد زمان‌مندِ docstring «75 model calls» است که خودش بعداً در T6.3 «افسانه» خوانده شد (واقعیت standard=۸۴)؛ گزارش این عدد را از docstring نقل کرده بدون علامت‌گذاری (تناقض ظریف بین گزارش B و یافتهٔ T6.3 — C3).
- **خط ۵۴ — «خطای YAML در ci.yml:6 (branches: ain])»: این ادعا بعداً در crosscheck-A §۴-۱ رد شد (آرتیفکت نمایش ترمینال؛ فایل سالم).** گزارش B خودش هشدار «برای ناحیهٔ D ثبت شود» داده بود ولی از خروجی ترمینال برای ادعای بایتی استفاده کرده بود — درس فرایندی که crosscheck ثبت کرد (تناقض حل‌شده، نه باگ پایدار گزارش).
- **خط ۴۲ — «۱۰٪ حجم ناحیهٔ ۲»:** با ۱٬۷۷۲ از ~۵٬۴۰۰ خط، ~۳۲٪ ناحیه است نه ۱۰٪؛ عدد احتمالاً منظور «۱۰٪ کل ناحیه‌ها/کدبیس» را می‌رساند ولی عبارت مبهم است (C3).
- **خط ۴۳ — «~۶.۴٪ کل کدبیس»: برآورد درست با ۱٬۱۹۷/۱۸٬۶۰۰؛ عدد تقریبی با «~» منصفانه‌ست.**
- **هم‌پوشانی عمومی با وضعیت فعلی:** همهٔ پیشنهادهای MVP این گزارش بعداً در کد فرود آمدند (stop wiring، CI step، تجزیهٔ ۴ ماژولی) — گزارش با کد فعلی منسوخ-توصیفی است ولی قراردادهای آن (مثل نکتهٔ یک‌طرفه بودن progress) در نسخهٔ فعلی هم تا فیکس 5.13.1 درست بود و بعداً با build_depth dispatch بخشی حل شد.
- سایر موارد: یافت نشد.

## ۸) اتصال‌ها

- **چه چیزهایی به آن ارجاع می‌دهند:** `docs/TASKS.md` (پیوست الف-۲: ZB-1..ZB-11 + MVP؛ T1.1/T2.1/T3.1/T3.2/T6.1/T6.4/T7.1/T7.3/T7.9/T7.12 از اینجا می‌آیند)؛ `crosscheck-A.md` (اجماع‌های ۱/۳/۴/۵ و آمار §۱)؛ `REVIEW_PLAN.md` (تعریف ناحیهٔ ۲). در `src/`/`tests/` هیچ.
- **چه چیزهایی را ارجاع می‌دهد:** blueprint_engine.py (بازه‌های 124-306/309-415/481-589/592-1601/1604-1886/1889-1976/1979-2265 و 52-54/72-75/211/500-501/524-534/1859/1913/1936/1944/2001/2032-2042/2093-2131)، blueprint_runner.py (103)، test_runner.py (1-24، 249، 438-451، 695-1061)، reference_rom.py (1151-1153، 1170-1181، 1173)، session.py (571، 597-602، 623، 860-884)، app.py (532-533)، jobs.py (4-5)، toolchain.py (343، 357)، executor.py (455)، ci.yml (6، 21)، pyproject.toml (28-29)، chat.html (307)، conftest.py (115-116)، compiler_runner.py (167-168، 292-300)، `scripts/…` (census نیست؛ probeهای محلی).
- **سرنوشت:** C1 → T1.1 ✅ (PR #29)؛ تورم calls_used → T3.1 ✅ (PR #38)؛ گیت attempts → T3.2 ✅؛ selftest → T2.1 ✅ (PR #32 + tests/test_engine_selftest.py)؛ تجزیه → T7.1 ✅ (PR #55) → فایل‌های فعلی blueprint_store.py/blueprint_validate.py/blueprint_stages.py.
