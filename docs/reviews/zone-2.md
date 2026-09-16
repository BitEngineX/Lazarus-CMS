# بازبینی ناحیهٔ ۲ — ایجنت B (موتور بلوپرینت و ماشین‌های اجرا)

برنچ: `review/zone2-B` • baseline: `pytest -q` → **221 passed** (قبل و بعد از بازبینی، بدون تغییر کد)

## خلاصهٔ اجرایی

حالت کلی ناحیه: **سالم‌تر از شهرتش، ولی با یک دروغ UI و دو حساب‌سازی غلط** • یافته‌ها: **C1=1، C2=4، C3=5**

سه خطری که تیم باید اول بداند:

1. **دکمهٔ stop در فاز blueprint کار نمی‌کند و `app.py` خلافش را ادعا می‌کند (C1).** بلوپرینت گران‌ترین و طولانی‌ترین فاز است (~۷۵ فراخوانی؛ `jobs.py:4-5`) و نه سیگنال `job.stopping` را می‌بیند و نه هیچ callback توقفی دارد. مستندات `/api/stop` (`app.py:532-533`) مدعی «cooperative checks inside every long stage» است — برای این فاز دروغ است.
2. **`progress.calls_used` هنگام دیوار quota دروغ می‌گوید (C2، با اجرا اثبات شد):** ۲۰ واحد شارژ شد برای ۶ فراخوانی واقعی. این عدد به کاربر نمایش داده می‌شود.
3. **عمیق‌ترین suite پروژه (`test_runner.py` با ۲۲۱ چک آفلاین) هرگز در CI اجرا نمی‌شود (C2).** تقارن عددی «۲۲۱ passed در pytest» و «۲۲۱ Checks در test_runner» یک تلهٔ حاکمیتی است: دو عدد برابر، دو پوشش کاملاً متفاوت.

نکتهٔ انصاف: `blueprint_engine.py` فاجعه نیست. سند داخلی‌اش صادقانه است، checkpointing درست است، validation «fail closed» است و ساختار بلوکی تمیزی دارد؛ مشکل اصلی این ناحیه «جای اشتباه چیدن» است، نه «خرابی».

## نقشهٔ جریان ناحیهٔ ۲

```
session._run_blueprint (session.py:571)
  └─ work(job) → blueprint_engine.build_blueprint (blueprint_engine.py:2032)   [فاز job]
       ├─ Stage 1-2:  build_context / build_architecture        (تک‌واحدی، budget.take() → :2095/:2119)
       ├─ Stage 3-8:  _run_units (blueprint_engine.py:486)      [ThreadPool 3 worker]
       │      برای هر واحد: budget.take() (:534) → guarded → worker (build_*) →
       │      as_completed → apply_result (ترد main) → mark_done → save_blueprint
       ├─ Stage 9:    validate (بومی، رایگان)                    (:1859)
       └─ Stage 10:   repair → forget → _run_units(retry_failed=True)  (:1944)
CLI موازی:  blueprint_runner.main → همان build_blueprint  (shell نازک، ۱۸۰ خط)
```

**نکتهٔ حیاتی نقشه:** تنها کانال ورودی به این موتور `progress: Callable[[str], None]` است — خروجی یک‌طرفه، بدون هیچ مسیر بازگشت برای «بایست». با `toolchain.py:343,357` و `executor.py:455` که `job.stopping` را چک می‌کنند مقایسه کنید.

## یافته‌ها

| شدت | فایل:خط | یافته | چرا مهم است | پیشنهاد |
|------|---------|-------|--------------|----------|
| **C1** | `blueprint_engine.py:2032-2042`، `session.py:597-602`، `app.py:532-533` | فاز blueprint سیگنال توقف را نمی‌بیند؛ `build_blueprint` هیچ پارامتر توقف ندارد و `_stage_reporter` (session.py:860-884) فقط log/counter است و هرگز `job.stopping` را نمی‌خواند. مدرک: `rg -n stopping src/lazarus/engine/` → فقط یک رشتهٔ لاگ در `:2135`؛ چک واقعی فقط در `toolchain.py:343,357` و `executor.py:455`. `chat.html:307` به کاربر می‌گوید «worker polls the flag» | دروغ UI + سوختن سهمیهٔ API پس از فشردن stop در طولانی‌ترین فاز؛ دقیقاً همان ضعف شناسنامه‌شدهٔ README. اعتماد کاربر به دکمهٔ توقف = اعتماد به محصول | پارامتر `should_stop: Callable[[], bool] \| None` به `build_blueprint` و `_run_units` اضافه شود؛ چک در ابتدای `as_completed`، داخل `guarded` و در `halted`؛ `work(job)` در session آن را به `job.stopping` بدهد. ~۱۵ خط، هم‌الگو با toolchain |
| **C2** | `blueprint_engine.py:534` + `:524-529` | `budget.take()` هنگام submit شارژ می‌کند، ولی `guarded` وقتی دیوار بالاست بدون فراخوانی واقعی raise می‌کند → `calls_used` متورم می‌شود. اثبات اجرایی (probe 1): ۲۰ واحد ردشده → **۶ فراخوانی واقعی، ۲۰ شارژشده (۳.۳×)**. تست موجود (`test_runner.py:438-451`) فقط سقف فراخوانی را چک می‌کند، نه حساب‌سازی را | `calls_used` در `blueprint_report` (:2001) و `show_report` (blueprint_runner.py:103) به کاربر نمایش داده می‌شود؛ «هزینهٔ عمر» بلوپرینت بعد از هر طوفان 429 دیگر قابل‌اعتماد نیست | متد `Budget.refund()` یا شارژ بعد از خروج worker، نه قبل از آن |
| **C2** | `blueprint_engine.py:2093-2108`، `:2117-2131` در برابر `:72-75` و `:509` | واحدهای `context` و `architecture` از گیت `MAX_UNIT_ATTEMPTS` عبور نمی‌کنند (گیت فقط در `_run_units:509` است). اثبات اجرایی (probe 2): سه resume پیاپی با context عمداً خراب → attempts = 1،2،3 و همچنان retry. مستند `:72-74` می‌گوید «Retrying it on every resume would burn quota forever» — برای همین دو واحد برقرار نیست | پراپوزالی که model نمی‌تواند به آن context بدهد، در هر «بلهٔ» کاربر یک فراخوانی تلف می‌کند؛ `exhausted_units` (:211) هم آن را نمی‌بیند، پس `session.py:623` وضعیت را «waiting on quota» تفسیر می‌کند نه «تاکل‌ناپذیر» | همان گیت attempts + افزودن این دو واحد به `exhausted_units` |
| **C2** | `blueprint_engine.py:500-501` | docstring ادعا می‌کند «apply_result runs on the main thread only, **which is why no lock is needed around `data`**» — گمراه‌کننده: ترد های worker همزمان **می‌خوانند** (هر `build_*` roster/context/architecture را از همان `data` می‌خواند) در حالی که ترد main می‌نویسد (append/rebind). امروز فقط به لطف GIL و انضباط append/rebind امن است؛ با free-threaded 3.13t یا هر بازسازی in-place می‌شکند. `budget.walled` در `guarded` هم بدون قفل خوانده می‌شود (بی‌خطر ولی بی‌سند) | ریسک رگرسیون خاموش در قلب همروندی ناحیه؛ کامنت فعلی به بازبینی بعدی ضمانت نادرست می‌فروشد | یا snapshot ورودی‌های prompt قبل از dispatch، یا اصلاح صادقانهٔ کامنت + ثبت invariant («نویسنده فقط main، خواننده‌ها فقط append-safe») |
| **C2** | `.github/workflows/ci.yml:21`، `pyproject.toml:28-29`، `test_runner.py:1-24` | `test_runner.py` با **۲۲۱ چک آفلاینِ سبز** (اجرا شد و تأیید شد) عمیق‌ترین پوشش پروژه را دارد — Budget، دیوار quota، self-heal چک‌پوینت قدیمی، validator با فیکسچر عمداً خراب (`_broken_blueprint:249`)، نظم reads/writes کامپایلر، determinism اسمبلر، confinement ادیتور — ولی CI فقط `pytest -q` روی `tests/` اجرا می‌کند و rg نشان می‌دهد `extract_json`/`gate_answer`/`_run_units`/`Budget`/`apply_change`/`assemble_program`/`_component_contract` در `tests/` **صفر** مصرف دارند. تقارن ۲۲۱==۲۲۱ خطرناک است | تیم روی «221 passed» سوگند می‌خورد در حالی که نصف زبان و کل مکانیک بلوپرینت فقط با یک اسکریپت دستی پوشش دارد که کسی اجرایش نمی‌کند. رگرسیون در validator فردا اول در production دیده می‌شود | یک step به CI: `python -m lazarus.engine.test_runner --offline` (فوری، صفر هزینه)؛ بلندمدت: تبدیل به ماژول‌های pytest |
| **C2** | `test_runner.py` (۱٬۷۷۱ خط) در `src/lazarus/engine/` | یک فریم‌ورک تست دست‌ساز (`record`/`banner`/`results` سراسری، خروج `sys.exit`) داخل بستهٔ production سوار می‌شود؛ با pytest موازی است، توسط pytest قابل اجرا نیست و در CI نیست (یافتهٔ بالا). نامش هم با `blueprint_runner`/`compiler_runner`/`proposal_runner` (که build-CLI اند) قافیه می‌شود و همین بدفهمیِ «دو runner با منطق مشابه» را ساخته — پاسخ مأموریت ۵: **منطق build مشترکی وجود ندارد**؛ `blueprint_runner` فقط shell نازک `build_blueprint` است و `test_runner` فریم‌ورک تست؛ ادغام‌شان اشتباه است، جداسازی جای‌شان درست است | ۱۰٪ حجم ناحیهٔ ۲ ابزار تستی است که عملاً بی‌سرپرست است؛ ساختار بسته را گمراه می‌کند | انتقال به `tests/engine_selftest/` به‌صورت pytest (چک‌ها ۱:۱ ترجمه می‌شوند)؛ فعلاً حداقل تغییر نام به `selftest.py` + step در CI |
| **C3** | `reference_rom.py` (کل فایل ۱٬۱۹۷ خط) + `:1170-1181` | پاسخ مأموریت ۲ — مصرف‌کنندگان با rg: `tests/conftest.py:115-116`، `test_runner.py:695,698,709,710,721,945,947,1060,1061`، `compiler_runner.py:167-168` (fallback `_blueprint_for`) و `:292-300` (فلگ `--reference`)، سلف‌چک `__main__`. در مسیر تولید (session/executor/toolchain/web) **صفر**. پس «مرده» نیست ولی fixture تستیِ جاافتاده در بستهٔ production است (~۶.۴٪ کل کدبیس). ضمناً `write()` **صفر مصرف‌کننده** دارد (rg exit=1) و ادعای docstring خودش (:1173) دربارهٔ مسیر `--blueprint` compiler_runner نادرست است — آن مسیر `blueprint()` مصرف می‌کند نه `write()` | «پیچیدگی نمایشی» به معنای دقیق کلمه نیست (سندش صادق است و نقش real در تست دارد) ولی ۱٬۲۰۰ خط دیتای literal حس حجم تیم را خراب می‌کند و کد مرده‌اش سند را هم بی‌اعتبار می‌کند | `write()` حذف شود؛ فایل به `tests/fixtures/` (یا `lazarus/fixtures/`) برود و `compiler_runner --reference` از همان بخواند |
| **C3** | `blueprint_engine.py:52-54` | import سه عضو خصوصی از خواهر: `_atomic_write`، `_contains`، `_PLACEHOLDERS` از `proposal_engine` — `_atomic_write` ابزار عمومی است در ماژول اشتباه؛ بقیه قرارداد placeholder را پنهانی بین دو ماژول گره می‌زند | تغییر بی‌خبر این اعضا در proposal_engine، validator را خاموش می‌شکند (دقیقاً همان چیزی که تست ندارد) | انتقال به `lib.py` یا یک `textutil.py` کوچک؛ import عمومی و صریح |
| **C3** | `reference_rom.py:1151-1153` | `progress.completed` با گرامر واحدِ بیگانه پر شده (`"classes"`, `"methods"`, `"enums"`, `"use_cases"` به‌جای `class:X`, `methods:X:N`, `usecases:N`) | امروز بی‌ضرر (compile از progress نمی‌خواند) ولی خواننده را به قرارداد غلط عادت می‌دهد | اصلاح به گرامر واقعی یا حذف کلید |
| **C3** | `blueprint_engine.py:1913`، `:1936` | `next(m for m in ... if m["id"] == rest)` بدون default — اگر ماژول بین validate و repair غیب شود (مسیر آیندهٔ repair-of-repair)، StopIteration→RuntimeError | مقاومت؛ در جریان فعلی غیرقابل وقوع | `next(..., None)` + AIError معنادار |
| **C3** | `blueprint_engine.py:2110-2112` | اگر `budget.take()` در stage 1 رد شود (مثلاً `--max-calls 0` از blueprint_runner که `type=int` بدون کف است)، خطا «no design context - nothing downstream can be built» است — علت واقعی (بودجه) پنهان می‌شود | دیباگ سخت؛ پیام برای حالت اشتباه | تفکیک مسیر «بودجه صفر» از «context نبود» |

## آمار خوانش

- ماژول‌های خوانده‌شده: **4/4** — `blueprint_engine.py` 2,264/2,264 خط کامل (۵ گذر) • `blueprint_runner.py` 180/180 کامل • `test_runner.py` 1,772/1,772 کامل • `reference_rom.py`: ۱۰۰٪ نگاشت ساختاری (AST: همهٔ ۹ تابع و ۲۵ بلوک دیتا با بازهٔ خط) + خوانش کامل سر/میانه/دنباله و بلوک‌های منطقی؛ متن literal فیکسچر نمونه‌خوانی شد نه کلمه‌به‌کلمه
- توابع/کلاس‌های بررسی‌شده: **~۹۷** واحد top-level (۷۰ در blueprint_engine، ۱۵ در test_runner، ۹ در reference_rom، ۳ در blueprint_runner)
- ادعاهای راستی‌آزمایی‌شده با اجرا: **۵** — baseline pytest 221 passed • `test_runner --offline` → 221/221 سبز • probe تورم calls_used (۶ واقعی/۲۰ شارژ) • probe عبور context از MAX_UNIT_ATTEMPTS (attempts=3 > سقف 2، هنوز retry) • grep `stopping` در engine/ (فقط رشتهٔ لاگ)
- ادعاهای راستی‌آزمایی‌شده با rg: **۶** — مصرف‌کنندگان reference_rom، مرده‌بودن `write()`، جایگاه چک‌های stopping، شکاف پوشش tests/ (۷ نماد با صفر نتیجه)، مصرف‌کنندگان build_blueprint، خطای YAML در `ci.yml:6` (`branches: ain]` — برای ناحیهٔ D ثبت شود)

## پیشنهاد ساده‌سازی MVP (سه پیشنهاد)

1. **سیم‌کشی stop به بلوپرینت (رفع C1)** — هزینه: ~۱۵-۲۰ خط در `blueprint_engine.py` + یک پارامتر در `session.py:597`. فایده: خاتمهٔ درست گران‌ترین فاز، حذف دروغ UI، هم‌سویی با الگوی موجود toolchain/executor، اعتماد کاربر. ریسک: نزدیک صفر (چک خروج سریع در ابتدای حلقه، checkpointing موجود یعنی هیچ کاری از دست نمی‌رود).
2. **تست واقعی به CI (رفع C2-5 و C2-6)** — هزینه: یک step در `ci.yml` (+ در یک روز کاری، انتقال تدریجی `test_runner` به pytest). فایده: ۲۲۱ چک عمیق از «اسکریپت دستی فراموش‌شده» به «خط دفاعی CI»؛ تقارن فریبندهٔ ۲۲۱==۲۲۱ به دو پوشش متمایز و قابل‌حرف تبدیل می‌شود. ریسک: صفر (چک‌ها الان هم سبزند).
3. **تجزیهٔ `blueprint_engine.py` به ۴ ماژول (mission 1)** — بلوک‌های فعلی: B1 ذخیره‌سازی+Budget (:124-306) • B2 کمک‌دامنه+آدرس‌دهی واحد (:309-415) • B3 کیت prompt+shapeها (پراکنده) • B4 درایور واحد (:481-589) • B5 سازنده‌ها/اعمال‌کننده‌های ۹ مرحله (:592-1601، حجیم‌ترین) • B6 validator (:1604-1886) • B7 repair (:1889-1976) • B8 گزارش+ارکستراسیون (:1979-2265). پیشنهاد: `blueprint_store.py` (B1+B2، ~۲۸۰ خط، بدون وابستگی AI) • `blueprint_stages.py` (B3+B5، ~۱٬۳۰۰ خط، خالص بدون ترد) • `blueprint_validate.py` (B6، ~۲۹۰ خط، خالص — الان هم compiler_runner و reference_rom از آن استفاده می‌کنند) • `blueprint_engine.py` (نام حفظ شود: B4+B7+B8، ~۴۰۰ خط). هزینه: جابجایی مکانیکی ~۱ روز + اصلاح import در ۴-۵ مصرف‌کننده. فایده: validator و stages بدون ترد/AI تست‌پذیر می‌شوند، فایل ۲٬۲۶۴ خطی به چهار واحدهای هم‌مسئله تبدیل می‌شود، زمیهٔ حذف import خصوصی (C3-8). ریسک: کم — بدون تغییر منطق، با همان ۲۲۱+۲۲۱ چک تأیید می‌شود.

## سؤال‌های باز برای جلسهٔ تیم

1. C1 را در فاز proposal هم داریم؟ (`session.py:529` همان الگوی `_stage_reporter` را برای proposal می‌سازد و `proposal_engine` هم قطعاً چک توقف ندارد — ناحیهٔ ۳ تأیید/تکذیب کند؛ اگر بله، فیکس باید در هر دو فاز یک‌جا بیاید.)
2. شمارش «۲۲۱ رسمی» تیم کدام است؟ تا جلسه تکلیف `test_runner` (CI شدن یا مهاجرت به pytest) روشن شود، هر گزارش پیشرفتی دو معنا دارد.
3. `reference_rom` به `tests/` برود یا `lazarus/fixtures/` بماند؟ رفتن به tests/ یعنی فلگ `--reference` در compiler_runner باید بیرون بستهٔ نصبی را بخواند یا حذف شود — تصمیم محصول است، نه صرفاً فنی.
4. سیاست خطای `ci.yml:6` (`branches: ain]`): عمدی بوده (فقط PR-trigger) یا خرابی؟ اگر خرابی است، از کِی push به main بدون CI رفته؟ (مالکیت: ناحیهٔ D.)
5. آیا `MAX_WORKERS=3` بدون قفل روی خواندن‌های همزمان `data`، سیاست رسمی ما روی 3.12 می‌ماند یا برای free-threaded 3.13t برنامه داریم؟ (بسته به پاسخ، C2-4 «سند» می‌خواهد یا «قفل».)
