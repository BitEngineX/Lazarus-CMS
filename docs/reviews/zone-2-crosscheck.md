# بازبینی ناحیهٔ ۲ — ایجنت B

> ⚠️ **یادداشت ایجنت A:** این گزارش، بازخوانیِ *مستقل و موازی* ناحیهٔ 2 است — جدای از گزارش اصلی ایجنت B روی برنچ `review/zone2-B`. دو خوانش مستقل عمداً کنار هم گذاشته شده‌اند: هم‌نظرها اعتبار دوچندان دارند و تناقض‌ها در [`crosscheck-A.md`](crosscheck-A.md) حل شده‌اند.

دامنه: `engine/blueprint_engine.py` (۲٬۲۶۴) • `engine/blueprint_runner.py` (۱۸۰) • `engine/reference_rom.py` (۱٬۱۹۷) • `engine/test_runner.py` (۱٬۷۷۱) — جمعاً ۵٬۴۱۲ خط، هر ۴ فایل ۱۰۰٪ خوانده شد.

## خلاصهٔ اجرایی (حداکثر ۱۰ خط)

حالت کلی ناحیه: **کردار درست، سیم‌کشی ناقص** • تعداد یافته‌ها: C1=1، C2=3، C3=9

سه خطری که تیم باید اول بداند:
1. **دکمهٔ توقف در دو طولانی‌ترین مرحلهٔ محصول کار نمی‌کند.** فقط `executor` و `toolchain` فلگ `job.stopping` را می‌خوانند؛ مرحلهٔ blueprint (ده‌ها کال API) و مرحلهٔ proposal هرگز آن را نمی‌بینند، در حالی که `chat.html` و `app.py` ادعای خلافش را می‌کنند و `Session.stop()` بلافاصله «متوقف شد» جواب می‌دهد.
2. **خودآزمایی واقعی موتور (۲۲۱ چک) یتیم است:** در CI، در pyproject و در هر نقطهٔ دیگر صفر فراخواننده دارد؛ pytest هم **هیچ** تست مستقیمی برای `blueprint_engine.validate` و سازنده‌های stageها ندارد. هر رفرکتور روی موتور بلوپرینت عملاً بدون گارد است.
3. **۵۵٪ ناحیهٔ ۲ کدِ توسعه است نه محصول:** reference_rom (۱٬۱۹۷) + test_runner (۱٬۷۷۱) = ۲٬۹۶۸ خط زیرساخت تست/فیکسچر که داخل `src/` می‌نشیند، در wheel ارسال می‌شود و مصرف‌کنندهٔ تولیدی‌اش فقط یک مسیر دموی CLI است.

نکتهٔ مثبت که باید گفته شود: کیفیت مهندسی `blueprint_engine` و لایهٔ offline خودآزمایی واقعاً بالاست — checkpoint به‌ازای هر unit، بودجه، دیوار quota، validate از جنس fail-closed؛ و خودآزمایی offline «تئاتر» نیست، assertionهای واقعی است.

## نقشهٔ جریان (اختیاری)

```
proposal.json (تأییدشده)
  └─ Session._run_blueprint (session.py:584) → build_blueprint (blueprint_engine.py:2032)
       ├─ Stage 1 context → Stage 2 architecture  (۱ کال هرکدام، sequential)
       ├─ Stage 3..8: units مستقل → _run_units (blueprint_engine.py:486)
       │     ThreadPoolExecutor(max_workers=3) + budget.take() + checkpoint بعد از هر unit
       ├─ Stage 9 validate (لوکال، مجانی) → Stage 10 repair (حداکثر MAX_REPAIR_ROUNDS=2)
       └─ خروجی: json/blueprint.json + validation.status ∈ {ok, partial, failed}
  └─ session gate: remaining_units()==0؟ (session.py:621) → compile_blueprint (ناحیهٔ ۱) → program.json → executor (ناحیهٔ ۳)
CLI موازی: blueprint_runner (پوستهٔ نازک، همان تابع، همان فایل خروجی)
```

## کالبدشکافی blueprint_engine.py (بلوک‌ها + طرح تجزیه)

۸۱ تابع + ۱ کلاس در ۲٬۲۶۴ خط. تنها فایلِ ناحیه که چند مسئولیت ناسازگار را زیر یک سقف برده. بلوک‌های واقعی کد:

| بلوک | خطوط | مسئولیت | وابستگی |
|------|------|----------|----------|
| A. سرآیند | 1–122 | docstring، تنظیم‌پذیرهای env (MAX_WORKERS/METHOD_BATCH/…/QUOTA_WALL)، `_is_quota_error`، `_SYSTEM`، `_TOKENS` | lib، proposal_engine (سه نام خصوصی `_atomic_write`/`_contains`/`_PLACEHOLDERS`!) |
| B. مخزن checkpoint | 124–246 | blank/load/save + دفتر units (`is_done/mark_done/mark_failed/attempts_on/forget/exhausted_units/clear_attempts`) | paths، فایل |
| C. بودجه | 248–307 | کلاس `Budget` (thread-safe، دیوار quota) | مستقل |
| D. پرس‌وجوی مدل + آدرس units | 309–415 | `classes_of/class_by_id/entity_classes/all_method_ids`، `_batches`، `unit_for_*` | مستقل |
| E. بلوک‌های پرامپت | 418–478 | رسترهای class/enum/method | D |
| F. درایور units | 481–589 | `_run_units`: استخر ۳ ترد، بودجه، checkpoint، دیوار quota | B+C+E |
| G–N. ده سازندهٔ stage | 592–1601 | `build_context/architecture/inventory/class_detail/methods/tables/ui/api/use_cases` + `_apply_*` — الگوی یکسان: پرامپت → ask_json → نرمال‌سازی → AIError اگر خالی | B, C, D, E |
| O. اعتبارسنج | 1604–1886 | ۷ تابع `_check_*` + `validate` + `errors_of` — لوکال، قطعی | D |
| P. ترمیم هدفمند | 1889–1976 | `_rebuild/_apply_rebuild/repair` — فقط unitهای نشانه‌گذاری‌شده | G–N, O, F |
| Q. گزارش | 1979–2015 | `blueprint_report`، `remaining_units` | D |
| R. ارکستریشن | 2018–2264 | `build_blueprint` + STAGES/STAGE_COUNT | همه |

**حکم دربارهٔ طول فایل:** چاقی ناشی از کد مرده نیست (تنها ثابت مرده: `SCRIPT_DIR` خط ۵۹)؛ ناشی از تکرار الگوی «پرامپت + نرمال‌ساز» در ۹ stage است که واقعی و ضروری‌اند. پس فایل «کالبد چهارعضوی در یک پوست» است، نه فاجعه؛ اما چهار مسئولیت (ذخیره‌سازی/بودجه، هم‌روندی، دامنه، اعتبارسنجی) در آن تفکیک نشده و هر تغییر در validate وسط ۲٬۲۶۴ خط گم می‌شود.

**طرح تجزیهٔ پیشنهادی (۴ ماژول، سازگار با مصرف‌کننده‌های فعلی از طریق re-export):**

| ماژول جدید | بلوک‌ها | محتوا (نام دقیق) |
|------------|---------|-------------------|
| `blueprint_store.py` (~۲۹۰ خط) | B+C+D | `blank_blueprint, load_blueprint, save_blueprint, is_done, mark_done, mark_failed, attempts_on, forget, exhausted_units, clear_attempts, Budget, classes_of, class_by_id, entity_classes, all_method_ids, unit_for_method, unit_for_table, unit_for_usecase, _batches` |
| `blueprint_units.py` (~۲۰۰ خط) | A(نیمه)+E+F | `_run_units, _clean, _as_list, _str_list, _ident, _context_block, _architecture_block, _class_roster, _enum_roster, _method_roster, _notes_block, _is_quota_error, MAX_WORKERS, QUOTA_WALL` |
| `blueprint_stages.py` (~۱٬۰۵۰ خط) | G–N | ۹ جفت `build_X`/`_apply_X` + شکل‌های `_CONTEXT_SHAPE`…`_USECASE_SHAPE` + `_TOKENS` |
| `blueprint_validate.py` (~۳۸۰ خط) | O+P | ۷× `_check_*`, `validate, errors_of, _rebuild, _apply_rebuild, repair` |
| `blueprint_engine.py` (فاساد ~۳۰۰ خط) | A(نیمه)+Q+R | ثابت‌ها، `blueprint_report, remaining_units, build_blueprint` + `from .blueprint_* import *` برای حفظ قرارداد فعلی (`session.py:35` و `blueprint_runner.py:36` نامی تغییر نمی‌کنند) |

**مزیت جانبی:** ماژول stages کاملاً تابعی و stateless می‌شود و جدول‌ران‌دن stageها (unit-key generator + worker + applier) ممکن می‌شود؛ ماژول validate بدون هیچ وابستگی به API قابل تست CI است (بند MVP ۱).

## پاسخ به مأموریت‌های اختصاصی ناحیهٔ ۲

### ب) reference_rom.py — شمارش دقیق مصرف‌کننده و حکم

شمارش با `rg "reference_rom" src/ tests/`:

| مصرف‌کننده | سایت‌ها | نقش |
|-------------|---------|------|
| `engine/test_runner.py` | ۶۹۵، ۶۹۸، ۷۰۹، ۷۱۰، ۷۲۱، ۹۴۵، ۹۴۷، ۱۰۶۰–۱۰۶۱ (۷ سایت) | فیکسچر خودآزمایی کامپایلر/اسمبلر |
| `engine/compiler_runner.py` | ۱۶۷–۱۶۸ و ۲۹۲–۲۹۵ (۲ سایت) | مسیر دموی CLI `--reference` |
| `tests/conftest.py` | ۱۱۵–۱۱۶ (۱ سایت) | فیکسچر `reference` برای تست‌های executor |

**مصرف‌کنندهٔ تولیدی صفر:** نه `compiler_engine`، نه `session`، نه `executor`، نه `web`. محتوا کاملاً با docstring‌اش سازگار است (۲۰ کلاس، ۴ جدول، ۱۳ endpoint، ۴ صفحه، ۱ use case — با اجرای `python -m lazarus.engine.reference_rom` تأیید شد؛ validate بدون خطا).

**حکم:** «پیچیدگی نمایشی» به‌معنای مرده بودن **نمی‌خورد** — این فایل فیکسچر رگرسیون بی‌نقصی است (چرخهٔ عمدی Post↔Comment و PostService↔CommentService، وراثت BaseRepository، تعارض stack، فرم دادهٔ خراب در `scr_admin_login.components` — reference_rom.py:17–39 و 1057–1063) و خودِ کامپایلرِ ناحیهٔ ۱ با آن ساخته و سنجیده می‌شود. **اما** جای‌گذاری‌اش غلط است: فیکسچر تست داخل `src/` محصول است، در wheel ارسال می‌شود (pyproject: `packages.find where=src`) و به‌جز مسیر دموی CLI هیچ کد محصولی آن را نمی‌بیند. ترکیبش با یتیم‌بودگی test_runner (یافتهٔ C2-۱) یعنی ۵۵٪ ناحیهٔ ۲ زیرساخت توسعه‌ای است که در لباس کد محصول پوشیده شده. سرنوشت درست: انتقال به `tests/` (یا `engine/roms/` با مستند صریح) + سیم‌کشی خودآزمایی به CI.

### ج) test_runner.py — کدام بخش واقعی است، کدام خوش‌ظاهر؟

| بخش | خطوط | حکم |
|------|------|------|
| ۶ تابع offline (proposal/blueprint/compiler/assembler/editor/intake) | 67–1435 | **اجرای واقعی و assertion واقعی** — نه تئاتر: fault های عمدی در validate کاشته می‌شود و انتظار رفتاری چک می‌شود (549–611)، رفتار دیوار 429 با سقف QUOTA_WALL+MAX_WORKERS سنجیده می‌شود (434–461)، حبس مسیر در editor با pathهای واقعاً خطرناک (1119–1161)، fail-closed نیمه‌ساخت (613–635) |
| SCENARIOS ×۱۲ + change flow | 1438–1699 | **اجرای واقعی با کال واقعی API** — ولی verdict آن به خلقِ مدل بسته است (مثلاً `score >= 90` در خط ۱۶۰۳)؛ این لایه «گیت رگرسیون» نیست و قابل gate شدن هم نیست |
| خروجی | 1740–1767 | صادقانه: شمارش pass/fail واقعی + `sys.exit(1 if failed)` |

**واقعیت‌های تأییدشده:**
- هیچ‌گاه کد تولیدشده را import یا اجرا نمی‌کند: `rg "importlib|subprocess|exec\(|eval\(" test_runner.py` → صفر. (ادعای Task 3-a تأیید شد.)
- نسبتش با `tests/`: مکمل است نه تکرار — docstring خودش (خط ۲۱–۲۳) می‌گوید «تن‌تنها جایی که CMS suite پوشش نمی‌دهد» و **درست می‌گوید**: `rg "validate\(" tests/` → صفر؛ pytest فقط از طریق mock در `test_session.py:481–487, 697–736` به ۴ تابع کمکی blueprint_engine دست می‌زند و `conftest.py:106–117` فقط سمت compiler/executor را با ROM می‌راند.
- **مشکل اصلی یتیمی است نه تقلبی بودن:** صفر فراخواننده در `src/`, `tests/`, `.github/workflows/ci.yml` (فقط `pytest -q` در خط ۲۴)، `pyproject.toml` (testpaths=["tests"]) و README. یعنی ۲۲۱ چکِ واقعی فقط اگر دولوپری از وجودش باخبر باشد و دستی اجرا کند می‌دوند (اجرا شد: `Checks: 221 Passed: 221` با صفر کال API).
- بهداشت: خروجی‌های موقت را داخل `src/lazarus/engine/test_output` می‌نویسد (خط ۴۴) — یک اجرای نیم‌کاره، زباله داخل پکیج می‌گذارد.

### د) نقاط توقف — کدام حلقه‌ها سیگنال stop را نمی‌بینند

زنجیرهٔ توقف: `POST /api/stop` (app.py:528) → `Session.stop` (session.py:841) → `Job.request_stop` (jobs.py:137) → `Job.stopping` (jobs.py:109). نقطه‌های خواندن این فلگ در **کل مخزن فقط دو جاست**:

| حلقه | سیگنال را می‌بیند؟ | مدرک |
|------|--------------------|-------|
| executor، بین دستورالعمل‌ها (طولانی‌ترین فاز فایل‌نویسی) | ✅ بله | executor.py:455–456 |
| toolchain/install، بین stepها | ✅ بله | toolchain.py:343، ۳۵۷ |
| **مرحلهٔ blueprint** — `_run_units` و حلقهٔ ۱۰ stage | ❌ **هرگز** | `rg "stopping\|stop" blueprint_engine.py` → فقط در کامنت‌ها؛ `build_blueprint` پارامتر stop ندارد و session هم job را به آن نمی‌دهد (session.py:597–602 فقط `progress=_stage_reporter` می‌دهد که فقط لاگ/شمارنده است — session.py:860–880) |
| **مرحلهٔ proposal** — `build_proposal`/`apply_change` | ❌ **هرگز** | session.py:517–542: فقط `progress` پاس می‌شود؛ امضای `build_proposal` (proposal_engine.py:921) callback توقف ندارد |

نتیجهٔ عملی: فاز blueprint به‌خودی‌خود «ده‌ها کال، یک مرتبه بزرگی بیشتر از proposal» است (blueprint_engine.py:63–65) و تا تمام/budget نشود برنمی‌گردد؛ در این مدت: (۱) دکمهٔ توقف هیچ اثری ندارد، (۲) `Session.stop()` فوراً «متوقف شد» جواب می‌دهد (session.py:846–847)، (۳) در پایان، job با وجود اجرای کامل تا آخر، state=STOPPED می‌گیرد (jobs.py:232). ادعای متن UI دقیقاً برعکس است: chat.html:301–305 «the cooperative stop points are already checked inside every stage» و app.py:531–534 «the cooperative checks inside every long stage». این دروغِ UI است → C1.

راه‌حل ارزان: چون هر unit = ۱ کال و checkpoint بعد از هر unit هست، افزودن پارامتر `should_stop: Callable[[], bool]` به `build_blueprint`/`_run_units` (چک قبل از submit هر unit و بین stageها در `build_blueprint`) + پاس‌دادن `job.stopping` در session، توقف «تا پایان unit جاری» (چند ثانیه) می‌دهد و هیچ کارِ پرداخته‌شده‌ای نمی‌سوزد.

### ه) blueprint_runner در برابر test_runner — چرا دو runner؟ قابل ادغام؟

| بُعد | blueprint_runner (۱۸۰) | test_runner (۱٬۷۷۱) |
|------|------------------------|---------------------|
| وظیفه | پوستهٔ CLI برای `build_blueprint` — می‌سازد | هارنس خودآزمایی موتور — می‌سنجد |
| ورودی | `json/proposal.json` | هیچ (ROM داخلی) |
| کال API | بله، بودجه‌دار (`--max-calls`) | فقط لایهٔ SCENARIOS؛ `--offline` صفر |
| توقف | ندارد (فقط Ctrl-C، خط ۱۷۰) | ندارد |
| خروجی | `json/blueprint.json` + گزارش | stdout + `test_output/*.json` |
| ادامهٔ کار | checkpoint رزومه‌پذیر | بی‌حافظه |
| منطق مشترک واقعی | بلوک ۶خطی `reconfigure(utf-8)` (خط ۳۰–۳۴) — عیناً در test_runner:37–41، proposal_runner:17–21، compiler_runner:36–40 تکرار شده | همان |

**حکم:** premise «دو runner با منطق مشابه» درست‌نماست اما در بدنه غلط است — این دو دو شغل متفاوت‌اند و ادغام‌شان معنای معماری ندارد؛ تنها تکرار واقعی، همان ۶ خط boilerplate کنسول در ۴ runner است (۲۴ خط؛ استخراجش به helper مشترک ممکن است ولی سودش ناچیز است — تصمیمش به جلسهٔ تیم). اگر بودجه‌بندی زمانی در میان باشد: از ادغام صرف‌نظر شود و انرژی بر MVP ۱ و ۲ برود.

## یافته‌ها

| شدت | فایل:خط | یافته | چرا مهم است | پیشنهاد |
|------|---------|-------|--------------|----------|
| C1 | web/templates/chat.html:301–305 و web/app.py:531–534 (مجری غایب: engine/blueprint_engine.py — کل فایل بدون هیچ شناسهٔ stop؛ session.py:597–602 و 517–542) | دکمهٔ توقف در مراحل proposal و blueprint اثری ندارد؛ UI ادعای «بررسی توقف در همهٔ stageها» می‌کند و `Session.stop()` (session.py:846–847) بلافاصله «متوقف شد» می‌گوید؛ job در پایان با state=STOPPED (jobs.py:232) می‌رسد در حالی که تا آخر اجرا شده و کال خرج کرده | طولانی‌ترین فاز محصول (ده‌ها کال) غیرقابل توقف است + کاربر فریب می‌خورد؛ این همان خانوادهٔ «دروغ UI» است که فاز ۵ دستورالعمل نجات ادعا کرده بود بسته شده | پارامتر `should_stop` به `build_blueprint`/`_run_units` و به `build_proposal`؛ پاس‌دادن `job.stopping` از session؛ اصلاح متن کامنت chat.html و docstring app.py |
| C2 | engine/test_runner.py (کل) + .github/workflows/ci.yml:24 + pyproject.toml (testpaths=["tests"]) | خودآزمایی ۲۲۱چکیِ موتور یتیم است: صفر فراخواننده در src/tests/CI/pyproject/README (اثبات با rg)؛ pytest هیچ تست مستقیمی برای `blueprint_engine.validate` و ۹ سازندهٔ stage ندارد (`rg "validate\(" tests/` → صفر) | هر رفرکتور روی بزرگ‌ترین فایل پروژه بدون گارد CI انجام می‌شود؛ ۱٬۷۷۱ خط تستِ سالم عملاً کد مردهٔ سازمانی است | یک فایل `tests/test_engine_selftest.py` که توابع offline را درون‌پروسس صدا بزند و خروجی fail-free را assert کند (بدون تغییر کد تولید)؛ این همان MVP ۱ است |
| C2 | engine/blueprint_engine.py (کل؛ بلوک‌ها: جدول کالبدشکافی) | ۲٬۲۶۴ خط با ۴ مسئولیت ناسازگار (مخزن/بودجه + هم‌روندی + ۹ سازندهٔ دامنه + اعتبارسنج/ترمیم) در یک ماژول؛ بزرگ‌ترین فایل پروژه و نقطهٔ جنگ mergeهای آینده | پیچیدگی کندکنندهٔ توسعه؛ ریسک رگرسیون در هر تغییر؛ تست‌پذیری جداشده‌ای که امکان‌پذیر است ولی سد شده | تجزیهٔ ۴ماژولی جدول بالا با فاساد re-export؛ بدون تغییر قرارداد خارجی |
| C2 | engine/reference_rom.py (کل) + engine/test_runner.py:44 | زیرساخت توسعه (فیکسچر ۱٬۱۹۷خطی + هارنس تست) داخل `src/` محصول است، در wheel ارسال می‌شود، و تنها مصرف‌کنندهٔ تولیدی‌اش مسیر دموی compiler_runner `--reference` است (compiler_runner.py:167–168, 292–295) | ۵۵٪ ناحیهٔ ۲ «کد نیست که سرویس بدهد»؛ مرز محصول/آزمایش مخدوش می‌شود و هزینهٔ نگه‌داری به کد تولیدی تحمیل می‌شود | انتقال reference_rom به `tests/fixtures/` (یا `engine/roms/` با docstring نقش‌شناس) و تصمیم صریح دربارهٔ ماندن test_runner در پکیج |
| C3 | engine/blueprint_engine.py:59 | ثابت `SCRIPT_DIR` مرده است — تنها ارجاع در کل src/tests همین تعریف است (rg) | نویز؛ همان الگویی که شمارش مرده‌های فاز ۶ را پر کرده | حذف |
| C3 | engine/reference_rom.py:1151–1153 | `progress.completed` فیکسچر کلیدهایی دارد که دایرهٔ واژگان unit موتور نیستند: `"classes","methods","enums","inventory","tables","api","use_cases"` به‌جای `class:X, methods:X:0, inventory:m_*, tables:0, api:m_*, usecases:0` — probe اجرایی: ۷ از ۱۰ کلید نام‌unit نیست؛ طراحی ROM معادل ۵۱ unit واقعی است | اگر روزی روی فایل ROM رزومه/بازسازی شود، `remaining_units` (blueprint_engine.py:2015) کارِ انجام‌شده را ۴۱ unit گزارش می‌کند و رزومه همه‌چیز را دوباره می‌خرد | کلیدها را با واژگان واقعی unit هم‌تراز کن یا docstring «این progress صرفاً نمایشی است» اضافه کن |
| C3 | engine/blueprint_engine.py:501 (در برابر 562–569، 878–889، 1010–1037، 1483–1486، 1510–1511) | کامنتِ «apply_result روی main thread است، پس قفل لازم نیست» ناقص است: تردworkerها هم `data` را می‌خوانند (rosterها، `data["api"]["endpoints"]`، attributes کلاس) در حالی که main روی همان ساختارها append/rebind می‌کند | امروز زیر GIL و با انضباط rebind بی‌خطر است، اما قراردادِ نوشته‌شده غلط است و اولین جابه‌جایی به executor دیگر یا iterate-over-dict آن را می‌شکند | کامنت اصلاح شود به قرارداد دقیق: «mutationها فقط append/rebind اند و workerها فقط می‌خوانند؛ ممنوع: iterate روی dictهای mutable هنگام کار موازی» |
| C3 | engine/blueprint_engine.py:1913 و 1936 | `next(...)` روی یافتن module در `_rebuild`/`_apply_rebuild`؛ اگر module غایب باشد `StopIteration` از توری `except (KeyError, TypeError, ValueError)` در `_run_units:563` عبور می‌کند و کل build را می‌اندازد | مسیر خطای رسیداری‌نشده در حلقهٔ ترمیم؛ هرچند امروز غیرقابل‌رسیدن (هیچ حذف moduleای وجود ندارد)، پتکِ آمادهٔ رگرسیون است | `next(..., None)` + raise `AIError` |
| C3 | engine/blueprint_runner.py:143–144 | proposal تأییدنشده با یک هشدار ساخته می‌شود («building from it anyway») | در web، تأیید گیت است؛ CLI از آن عبور می‌کند و می‌تواند کال بسوزاند | فلگ `--yes-unconfirmed` صریح؛ بدون آن خروج با خطا |
| C3 | engine/test_runner.py:44 (OUTPUT_DIR در src) و test_runner.py:46 | خروجی موقت داخل درخت پکیج (`src/lazarus/engine/test_output`) نوشته می‌شود؛ `results` هم state سراسری ماژول است | اجرای نیم‌کاره زباله در src/ می‌گذارد؛ شمارش‌ها در import دوباره جمع می‌شوند | مسیر خروجی به tempfile.gettempdir() با cleanup؛ `results` به‌صورت context |
| C3 | engine/test_runner.py:1481–1484 در برابر proposal_engine.py:198–201 | محاسبهٔ سهم خط عربی/لاتین (`_script_share`) دو نسخهٔ مستقل دارد و docstring خط ۱۵۵۱–۱۵۵۲ مدعی «جلوگیری از واگرایی» است | همان واگرایی که ادعا شده دور زده شده — فرمول باید یک‌جا باشد | export تابع از proposal_engine و مصرف در test_runner |
| C3 | engine/test_runner.py:1603 | آستانهٔ سحرآمیز `score >= 90` روی خروجی AI در همان دفترِ چک‌های قطعی، بدون برچسب «وابسته به مدل» | سبزی این چک سهم جوی است نه رگرسیون؛ گزارش موتور را در بلندمدت بی‌اعتبار می‌کند | برچسب‌گذاری جدا (AI-DEPENDENT) یا جداسازی از شمارندهٔ exit code |
| C3 | tests/conftest.py:8 و 112 | docstring هنوز می‌گوید «eighty-one instructions» — عدد افسانه‌ای که ایجنت A منشأش را زد (ROM واقعی standard = ۸۴) | ادامهٔ زندگی سندِ دروغگوی «۸۱ دستور» که فاز ۶ مستنداتش را پاک کرده بود | «84» + اشاره به منبع شمارش |
| C3 | engine/{blueprint_runner.py:30–34, test_runner.py:37–41, proposal_runner.py:17–21, compiler_runner.py:36–40} | بلوک ۶خطی `reconfigure(utf-8)` در هر ۴ runner عیناً تکرار شده | تکرار کوچک اما ۴نقطهٔ تغییر برای یک اصلاح واحد | یا helper مشترک در `engine/lib.py`، یا تصمیم آگاهانهٔ ماندن (۲۴ خط، اولویت پایین) |

## آمار خوانش

ماژول‌های خوانده‌شده: **4/4** (۵٬۴۱۲/۵٬۴۱۲ خط) • توابع بررسی‌شده: **114** (blueprint_engine ۸۱ تابع+۱ کلاس، test_runner ۲۰، reference_rom ۱۰، blueprint_runner ۳) • ادعاهای راستی‌آزمایی‌شده با اجرا/rg: **۱۳** — از جمله:
1. baseline: `pytest -q` → 221 passed (در ابتدای کار و بدون هیچ تغییر کد)
2. اجرای `python -m lazarus.engine.test_runner --offline` → «Checks: 221 Passed: 221 Failed: 0» با ۰ کال API
3. اجرای `python -m lazarus.engine.reference_rom` → 20 classes / 4 tables / 13 endpoints / 4 screens / 1 use cases، validate ok
4. اجرای `python -m lazarus.engine.blueprint_runner --report` بدون هیچ فایل → fallback تمیز به blank
5. probe اسکریپتی (scripts/probe_zone2.py، کامیت‌نشده): دیوار 429 روی ۵۰ unit درست در سقف QUOTA_WALL+MAX_WORKERS=۶ فراخوانی ایستید + retried=۲۰ در ران بعد
6. probe: ناهم‌ترازی کلیدهای `progress.completed` فیکسچر (۷/۱۰ نام‌unit نیستند؛ طراحی ROM = ۵۱ unit واقعی)
7. census مرجع reference_rom با rg (جدول بخش «ب»)
8. rg: صفر شناسهٔ توقف در blueprint_engine.py
9. rg: صفر فراخوانندهٔ test_runner در src/، tests/، CI، pyproject، README
10. rg: `SCRIPT_DIR` blueprint_engine مرده
11. rg: صفر importlib/subprocess/exec در test_runner (کد تولیدشده اجرا نمی‌شود)
12. rg: صفر فراخوانی `validate(` در tests/
13. بررسی مشکوک‌ترین یافته تا خرطوم: «branches: ain]» در ci.yml در سند نیست — bytes واقعی git blob `branches: [main]` است؛ نمایش ابزار دوجین کاراکتر `[m` را بلعیده بود. **یافته نیست، برای پرهیز از false positive در جلسه ثبت شد.**

## پیشنهاد ساده‌سازی MVP (دقیقاً سه پیشنهاد، با هزینه/فایده)

1. **سیم‌کشی خودآزمایی موتور به CI** — یک فایل `tests/test_engine_selftest.py` که ۶ تابع offline را صدا بزند و fail بودن `results` را assert کند (+ گزینهٔ آگاهانه برای SCENARIOS به‌صورت job شبانهٔ دستی).
   هزینه: ~۱ ساعت، صفر تغییر کد تولید. فایده: ۲۲۱ چک رفتاری واقعی پشت CI می‌نشیند؛ حفرهٔ «pytest هیچ تستی برای validate ندارد» بسته می‌شود؛ C2-۱ بسته.
2. **پارامتر `should_stop` برای دو مرحلهٔ تاریک** — امضای `build_blueprint(..., should_stop=None)` + چک در `_run_units` پیش از submit هر unit و بین stageها؛ معادل برای `build_proposal`؛ session `job.stopping` را پاس می‌دهد؛ کامنت‌های chat.html:301–305 و app.py:531–534 اصلاح شود.
   هزینه: ~۲ ساعت + ۳ تست (توقف بین unit، رزومهٔ پس از توقف، توقف مرحلهٔ proposal). فایده: C1 بسته؛ وعدهٔ «متوقف شد» صادق می‌شود؛ به دلیل checkpoint-per-unit هیچ کارِ سوزیده‌ای وجود ندارد.
3. **تجزیهٔ blueprint_engine به ۴ ماژول طبق جدول بالا با فاساد re-export** — `blueprint_store` / `blueprint_units` / `blueprint_stages` / `blueprint_validate` + فاساد؛ هم‌زمان `SCRIPT_DIR` مرده حذف و کامنت هم‌روندی (خط ۵۰۱) اصلاح شود.
   هزینه: ~۱ روز کد + وابسته به MVP ۱ برای گارد. فایده: بزرگ‌ترین فایل پروژه به ۴ واحد قابل‌مرور تبدیل می‌شود؛ مسیر MVP آینده (جدول‌ران‌دن stageها، پروفایل دوم) باز می‌شود؛ ریسک رگرسیون با گارد MVP ۱ پوشش داده می‌شود.

(انتقال reference_rom به tests/ به‌عنوان بخشی از MVP ۳ قابل گنجاندن است ولی بر اساس حکم بخش «ب»، تصمیمش به جلسهٔ تیم واگذار شد.)

## سؤال‌های باز برای جلسهٔ تیم

1. آیا SCENARIOS و change-flow (لایهٔ شبکه‌ای test_runner) باید به job شبانهٔ دستی با artifact گزارش تبدیل شود، یا کاملاً حذف؟ verdict فعلی: گیت نیست و نباید در exit code موتور با چک‌های قطعی جمع شود.
2. مالکیت فیکسچر: reference_rom به `tests/` برود (import از src حذف، wheel لاغر می‌شود) یا در `engine/roms/` بماند چون compiler_runner `--reference` به‌عنوان دموی فروش استفاده‌اش می‌کند؟
3. آیا wheel باید هارنس تست و runnerهای CLI را حمل کند؟ (pyproject فعلی کل `lazarus.*` را بسته می‌کند.)
4. توقف در blueprint: «پایان unit جاری» (چند ثانیه، پیشنهاد ما) کافی است یا کاربر انتظار توقف فوری دارد؟ فوری یعنی سوزاندن کالِ نیمه‌کاره — با بودجهٔ API سازگار نیست.
5. برای ایجنت D: `Session.stop` در حال حاضر برای jobهای proposal/blueprint پاسخ مثبت فوری می‌دهد؛ آیا تا رفع C1، پیام به «توقف تا پایان مرحلهٔ جاری...» تغییر کند (صداقت موقت بدون تغییر موتور)؟
6. برای ایجنت C: `build_blueprint` هیچ مسیر یادداشت کلان (revision) ندارد و `session.py:650–653` صادقانه می‌گوید؛ آیا این شکاف محصول در MVP می‌گنجد یا به بعد از MVP موکول شود؟
