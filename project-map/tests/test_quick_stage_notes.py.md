# مستند کامل فایل `tests/test_quick_stage_notes.py`

> تولیدشده در بازبینی عمیق ۴-عاملی LAZARUS · commit 00c699e · tag v5.13.3 · 2026-10-16

## ۱) شناسنامه

| ویژگی | مقدار |
|---|---|
| مسیر | `tests/test_quick_stage_notes.py` |
| تعداد خطوط واقعی | ۲۴۸ (خط ۱ تا ۲۴۸) |
| حجم | ۹۹۰۰ بایت |
| نوع فایل | Python — ماژول تست pytest با threading واقعی (`jobs.Registry`) |
| جایگاه در پکیج | لایهٔ تست ناحیهٔ FM (سریع/کوتاه)؛ از یک سو به دو موتور `proposal_engine.quick` و `blueprint_engine.quick_blueprint` و از سوی دیگر به لایهٔ dispatch سشن (`session._run_proposal`) و مترجم نوار پیشرفت (`session._stage_reporter`) چنگ می‌زند |
| نقش یک‌خطی | قفل‌کردن «یادداشت‌های مرحله در مود کوتاه»: اعلان‌های شماره‌دارِ `[n/m]` برای هر پایپ‌لاین + نقشهٔ برچسب فارسی مخصوص هر پایپ‌لاین + dispatch صحیح quick/standard در سشن — رفع شکایت 5.13.1 («قبل blueprint · 6/10 · mapping entities onto tables می‌نوشت، الان فقط blueprint») |

docstring (۱–۱۶) زمینهٔ دقیق: در 5.13.1 مسیر یک‌کالهٔ quick هیچ counterای را نمی‌راند (پیشرفتش به `job.log` خام می‌رفت) و نوار فقط نام مرحله را نشان می‌داد؛ فیکس به هر پایپ‌لاین اعلان‌های شماره‌دار و نقشهٔ برچسب فارسی خودش را داد: نقشهٔ کوتاه `[1/4]..[4/4]`، پروپوزال یک‌کاله `[1/3]..[3/3]` — «با مخرج‌های صادقانه، متناسب با کاری که یک اجرای quick واقعاً می‌کند». همین سوییپ، پروپوزال یک‌کاله را هم وصل کرد که «بیماری پیشا-5.13.1 blueprint» را داشت: کتابخانهٔ آماده‌ای که سشن هرگز صدا نمی‌زد، تا مود quick از پول ۱۷-کاله‌اش ۱۰–۲۰ کال را فقط روی مرحلهٔ اول خرج می‌کرد.

## ۲) جایگاه در معماری

این فایل در لایهٔ تست، درزِ سه‌لایه‌ای «موتور → مترجم → سشن» را قفل می‌کند: (۱) موتورها خودشان مراحل واقعی‌شان را با خطوط شماره‌دار اعلان می‌کنند (`proposal_engine.py:1157/1197/1209` برای سه گام، `blueprint_engine.py:531/575/579/585` برای چهار گام)؛ (۲) `_stage_reporter` (session.py:1193-1238) آن خطوط را با `_STAGE_LINE` (session.py:1080) پارس، `job.plan/at` را می‌راند و با نقشهٔ برچسب اختصاصی هر پایپ‌لاین (`_QUICK_PROPOSAL_LABELS_FA` ۱۱۸۶، `_QUICK_BLUEPRINT_LABELS_FA` ۱۱۶۹، `_STANDARD_PROPOSAL_LABELS_FA` ۱۱۷۷، پیش‌فرض `_STAGE_LABELS_FA` ۱۱۵۴) فارسی می‌کند؛ (۳) `_run_proposal` (session.py:532-619) بسته به `build_depth` به `proposal_engine.quick` (یک‌کاله) یا `build_proposal` (پنج‌مرحله‌ای) dispatch می‌کند. فراخوان‌شده‌ها: pytest و `ci.yml`؛ هیچ چیز از src/tests این فایل را import نمی‌کند. قراردادهایی که مالکیت می‌کند: مخرج صادق (خانوادهٔ `/3` برای پروپوزال quick، `/4` برای نقشهٔ quick)، ترجمة index-محور به فارسی برای هر پایپ‌لاین جدا، عدم قرض‌گرفتن نام‌های blueprint توسط proposal، و dispatch پیش‌فرضِ quick به موتور یک‌کاله. اجرا با threading واقعی jobs است اما AI کاملاً استاب (`monkeypatch` روی `pe.ask_json` و موتورها).

## ۳) وابستگی‌ها

| واردشده | از کجا | دقیقاً برای چه |
|---|---|---|
| `re` | stdlib (خط ۱۷) | **مرده** — هیچ `re.` در فایل نیست؛ پارس خطوط با `S._STAGE_LINE` انجام می‌شود |
| `time` | stdlib (خط ۱۸) | `time.sleep(0.01)` در `_wait` (۴۹) |
| `pytest` | pytest (خط ۲۰) | دکوراتورهای `@pytest.fixture` (۳۴، ۳۹) |
| `blueprint_engine as bp` | `lazarus.engine` (خط ۲۲) | `bp.build_quick_map` (monkeypatch در ۱۲۶) و `bp.quick_blueprint` (۱۲۷) |
| `proposal_engine as pe` | `lazarus.engine` (خط ۲۳) | `pe.ask_json` (monkeypatch در ۱۱۱) و `pe.quick` (۱۱۵) |
| `jobs` | `lazarus.modules` (خط ۲۴) | `Registry` (۴۲)، `Job` (۱۴۸، ۱۵۴، ۱۵۹)، ثابت‌های `RUNNING` (۴۷)/`DONE` (۲۱۷، ۲۴۴) |
| `projects` | `lazarus.modules` (خط ۲۴) | **مرده** — در هیچ خطی مصرف نشده |
| `session as S` | `lazarus.modules` (خط ۲۴) | `S._STAGE_LINE` (۵۷)، `S._stage_reporter` (۱۴۹، ۱۵۵، ۱۶۰)، سه نقشهٔ برچسب + `_STAGE_LABELS_FA` (۱۴۹–۱۶۳)، `S.Session` (۱۷۷، ۲۲۰، ۲۴۷)، `S.lib.has_key` (۱۷۳)، `S.proposal_engine.*` (۱۷۴–۱۷۶)، `S.WORKING` (۱۷۹)/`S.PROPOSAL_REVIEW` (۲۲۱، ۲۴۸) |

## ۴) ثابت‌ها و متغیرهای سطح ماژول

| نام | نوع | مقدار/پیش‌فرض | نقش و اثر |
|---|---|---|---|
| (متغیر ماژولی) | — | — | **هیچ انتسابی در سطح ماژول نیست**؛ چهار تعریف کلاس (FakeConfig، _FakeMeter، _FakeBudget) و توابع/تست‌ها. داده‌های هر تست داخل بدنه ساخته می‌شود (مثل `seen` در ۱۹۴/۲۲۹) |

## ۵) کلاس‌ها و توابع

### ۵.۱ جانشین‌ها و helperها

| نام (خط) | امضا | نقش |
|---|---|---|
| `FakeConfig` (۲۷–۳۱) | `(base, key="")` | کلاس config ساختگی: `base_dir=base`، `output_dir=base/"output"`، `data={"api": {"url": "http://stub/v1/", "key": key, "model": "m"}}` — سطح حداقلی که `Session` لازم دارد؛ بدون `build_depth` (پیش‌فرض مسیر quick در session.py:545-547) |
| `config` (fixture، ۳۴–۳۶) | `-> FakeConfig(tmp_path)` | یک FakeConfig تازه به ازای هر تست |
| `registry` (fixture، ۳۹–۴۲) | `-> jobs.Registry()` | «رجیستری خصوصی تا تستی کارِ تست دیگر را نبیند» — جداسازی state از رجیستری سراسری |
| `_wait` (۴۵–۵۰) | `(job)` | polling تا ۵۰۰ بار با `time.sleep(0.01)` (سقف ~۵ ثانیه) تا `job.state != RUNNING`؛ اگر تمام شد و هنوز RUNNING: `assert ... "the job never finished"` |
| `_numbered` (۵۳–۶۱) | `(lines) -> list[tuple[int,int,str]]` | روی هر خط `S._STAGE_LINE.search` می‌زند (الگوی `\[(\d+)\s*/\s*(\d+)\]\s*(.*)`) و `(n, m, label)`های شماره‌دار را به ترتیب برمی‌گرداند — استخراج‌کنندهٔ قرارداد اعلان |
| `_FakeMeter` (۶۴–۸۳) | کلاس | «برشِ مترِ lib که quick() لمس می‌کند، آفلاین»: صفت `degraded=False`؛ `start()->self`؛ `charge()`/`count_retry()`/`stop()` no-op؛ `degrade(why)` → `degraded=True`. مرز قرارداد: فقط همین پنج متد |
| `_FakeBudget` (۸۶–۹۶) | کلاس | «جانشین lib.Budget تا تست موتور telemetry ننویسد»: `_meters={}`؛ `meter(name)` → `_FakeMeter` per-name با setdefault؛ `save()` no-op |

### ۵.۲ تست‌ها — گروه «موتورها مراحل واقعی خودشان را اعلان می‌کنند» (۹۹–۱۳۴)

| نام (خط) | سناریو | گام‌ها | assertهای کلیدی | چه قراردادی قفل می‌شود |
|---|---|---|---|---|
| `test_the_quick_proposal_announces_three_steps` (۱۰۴) | سند یک‌کاله هنوز سه ضرب صادقانه دارد و همان‌ها نوار را می‌رانند | `monkeypatch.setattr(pe, "ask_json", lambda: {"brief": {"project_name":"X","project_type":"shop","content_language":"Persian"}, "answers": {}})`؛ `pe.quick("a shop", save=False, progress=lines.append, budget=_FakeBudget())`؛ `steps=_numbered(lines)` | `[n for n,_,_ in steps] == [1,2,3]`؛ `{m for _,m,_ in steps} == {3}` («پروپوزال quick مالِ /3 است»)؛ `doc["quick_mode"] is True` | سه اعلان واقعی موتور (proposal_engine.py:1157/1197/1209) با مخرج مشترک 3 — بدون آن پروپوزال «نام لخت» دیده می‌شد؛ `save=False` هیچ دیسکی نمی‌نویسد |
| `test_the_quick_map_announces_four_steps` (۱۲۳) | چهار ضرب واقعی و گام ۲ همان است که مالک با نام می‌شناسد | `monkeypatch.setattr(bp, "build_quick_map", lambda proposal: {})`؛ `bp.quick_blueprint({"project_brief": {"project_name":"X"}}, path=str(tmp_path/"bp.json"), progress=lines.append)`؛ `steps=_numbered(lines)` | `[n,...] == [1,2,3,4]`؛ `{m} == {4}`؛ `"mapping entities onto tables" in steps[1][2]`؛ `doc["quick"]["mode"] == "quick"` | چهار اعلان واقعی نقشهٔ کوتاه (blueprint_engine.py:531/575/579/585) با مخرج 4؛ متن انگلیسی گام ۲ عین عبارتِ شکایتِ مالک است و ترجمة فارسی همان index در test_quick_lines_speak_persian قفل می‌شود |

### ۵.۳ تست — گروه «برچسب‌ها: فارسی، و هر پایپ‌لاین مال خودش» (۱۳۷–۱۶۴)

| نام (خط) | سناریو | گام‌ها | assertهای کلیدی | چه قراردادی قفل می‌شود |
|---|---|---|---|---|
| `test_quick_lines_speak_persian` (۱۴۲) | یادداشتِ نوار از نقشهٔ همان پایپ‌لاینی می‌آید که در حال اجراست؛ نقشهٔ مشترکِ قبلی «[2/5] answering all sections» پروپوزال را با «طراحی معماری» blueprint رندر می‌کرد | سه Job مستقل: (الف) `jobs.Job("blueprint","blueprint")` + `S._stage_reporter(job, 4, labels=S._QUICK_BLUEPRINT_LABELS_FA)("[2/4] mapping entities onto tables...")`؛ (ب) `prop` + reporter با `_QUICK_PROPOSAL_LABELS_FA` و `"[1/3] drafting the proposal (one call)..."`؛ (ج) `std` + reporter با `_STANDARD_PROPOSAL_LABELS_FA` و `"[2/5] answering all sections against the brief..."` | (الف) `(job.done, job.total) == (2, 4)` و `job.now == "نگاشت موجودیت‌ها روی جدول‌ها"`؛ (ب) `prop.now == "پیش‌نویس پروپوزال در یک کال"`؛ (ج) `std.now == "پاسخ‌دادن به همهٔ بخش‌ها"` و `std.now != S._STAGE_LABELS_FA[2]` («پروپوزال نباید نام مرحله‌های blueprint را قرض بگیرد») | مترجم index-محورِ session.py:1222-1233 با چهار نقشهٔ جدا (session.py:1154/1169/1177/1186)؛ مخرج از متن اعلان موتور می‌آید (`job.plan(int(declared))` در ۱۲۲۹) و index>=high پیش می‌رود |

### ۵.۴ helper گروه dispatch و دو تست آن (۱۶۷–۲۴۸)

| نام (خط) | امضا | نقش |
|---|---|---|
| `_run_proposal_stage` (۱۷۲–۱۸۲) | `(config, registry, monkeypatch, outcomes) -> job` | `S.lib.has_key → True`؛ `S.proposal_engine.quick → outcomes["quick"]`؛ `S.proposal_engine.build_proposal → outcomes["standard"]`؛ `S.Session(config, registry=registry)`؛ `out = sess.handle("یه فروشگاه اینترنتی میخوام")`؛ `assert out["status"] == S.WORKING`؛ `job = registry.get(out["job"])`؛ `_wait(job)`؛ بازگشت job — کامل‌ترین راه‌اندازی درز dispatch |

| نام (خط) | سناریو | گام‌ها | assertهای کلیدی | چه قراردادی قفل می‌شود |
|---|---|---|---|---|
| `test_quick_depth_dispatches_the_one_call_proposal` (۱۸۵) | درز سمت پروپوزال همان حفرهٔ blueprint: quick() کتابخانه بود و سشن حلقهٔ ۵-مرحله‌ای می‌رفت؛ عمق پیش‌فرض باید به موتور یک‌کاله برود و خطوط شماره‌دارش نوار را براند | `seen` شمارنده‌ها؛ `quick_outcome(description, **k)` سه خط `"[1/3] drafting..."`/`"[2/3] applying..."`/`"[3/3] local gates and save..."` را می‌فرستد و `{"project_brief": {...}, "quick_mode": True}` برمی‌گرداند؛ `standard_outcome` فقط شمارش؛ `job = _run_proposal_stage(config, registry, monkeypatch, {...})` | `seen == {"quick": 1, "standard": 0}`؛ `job.state == jobs.DONE`؛ `(job.done, job.total) == (3, 3)` («نوار باید 3/3 بخواند، نه نام لخت»)؛ سشن تازهٔ دوم `S.Session(config, registry=registry)` → `after.state == S.PROPOSAL_REVIEW` | پیش‌فرض `build_depth` غایب → quick (session.py:545-547) → شاخهٔ ۵۷۳–۵۸۳ با `_QUICK_PROPOSAL_LABELS_FA` و `QUICK_STAGE_COUNT=3` (proposal_engine.py:59)؛ ماندگاری state پس از `_settle(PROPOSAL_REVIEW)` (session.py:615) |
| `test_standard_depth_still_walks_the_full_proposal` (۲۲۴) | بیمهٔ dispatch: عمق standard صریح همان حلقهٔ پنج‌مرحله‌ای می‌ماند و هرگز نقشهٔ یک‌کاله را صدا نمی‌زند | `config.data["build_depth"] = "standard"`؛ همان دو outcome استاب؛ همان helper | `seen == {"quick": 0, "standard": 1}`؛ `job.state == jobs.DONE`؛ `(job.done, job.total) == (0, 5)` («استاب چیزی شماره‌دار اعلام نمی‌کند اما plan اعلان شده»)؛ `after.state == S.PROPOSAL_REVIEW` | شاخهٔ else در session.py:589–۵۹۶ با `STAGE_COUNT=5` (proposal_engine.py:53)؛ `job.plan(5)` در ساخت reporter (session.py:1215) با done=0 — مخرجِ «plan اعلان‌شده» جدا از «گام‌های رانده‌شده» |

## ۶) پوشش ترتیبی فایل

| خطوط | چه چیزی هست | چرا لازم است |
|---|---|---|
| ۱–۱۶ | docstring ماژول | شکایت 5.13.1 + دو فیکس: اعلان شماره‌دار per-pipeline و اتصال پروپوزال یک‌کاله به سشن |
| ۱۷ | `import re` | مرده (فقط برای سازگاری ظاهری با پارس) |
| ۱۸ | `import time` | polling در `_wait` |
| ۲۰ | `import pytest` | دو fixture |
| ۲۲–۲۴ | import موتورها و ماژول‌ها | `bp`/`pe`/`jobs`/`S` فعال؛ `projects` مرده |
| ۲۷–۳۱ | کلاس `FakeConfig` | حداقلِ config برای Session |
| ۳۴–۳۶ | fixture `config` | نمونهٔ تازه در هر تست |
| ۳۹–۴۲ | fixture `registry` | رجیستری خصوصی — ایزوله‌سازی jobها |
| ۴۵–۵۰ | `_wait` | انتظار پایان job با سقف ۵ ثانیه + assert آخر |
| ۵۳–۶۱ | `_numbered` | استخراج `(n, m, label)` از خطوط اعلان با regex سشن |
| ۶۴–۸۳ | `_FakeMeter` | مترِ آفلاین با صفت `degraded` — مرز contract فاز دوم |
| ۸۶–۹۶ | `_FakeBudget` | جانشین lib.Budget؛ بی‌telemetry |
| ۹۹–۱۰۱ | بنر گروه ۱ | «موتورها مراحل واقعی خودشان را اعلان می‌کنند» |
| ۱۰۴–۱۲۰ | تست سه گام پروپوزال quick | `/3` صادقانه + quick_mode |
| ۱۲۳–۱۳۴ | تست چهار گام نقشهٔ quick | `/4` + متن گام ۲ + mode |
| ۱۳۷–۱۳۹ | بنر گروه ۲ | «برچسب‌ها: فارسی و مخصوص هر پایپ‌لاین» |
| ۱۴۲–۱۶۴ | تست سه نقشهٔ برچسب | ترجمهٔ index-محور + منع قرضِ نقشه |
| ۱۶۷–۱۶۹ | بنر گروه ۳ | «dispatch سشن: quick موتور یک‌کاله، standard نه» |
| ۱۷۲–۱۸۲ | `_run_proposal_stage` | راه‌اندازی کامل درز dispatch |
| ۱۸۵–۲۲۱ | تست dispatch پیش‌فرض quick | seen + DONE + (3,3) + PROPOSAL_REVIEW |
| ۲۲۴–۲۴۸ | تست عمق standard | seen معکوس + (0,5) + PROPOSAL_REVIEW |

پوشش ۱ تا ۲۴۸ بدون شکاف.

## ۷) بازبینی سخت‌گیرانه

1. **خط ۱۷ (import مرده):** `re` هیچ‌جا مصرف نشده؛ پارس با `S._STAGE_LINE` است — حذف‌پذیر بدون اثر.
2. **خط ۲۴ (import مردهٔ دوم):** `projects` وارد شده و هرگز مصرف نمی‌شود (نه در fixture، نه در تست) — نشانهٔ copy-paste از سوییپ سشن.
3. **خط ۱۲۶–۱۲۷ (استابِ ظریف روی gate):** `build_quick_map → lambda proposal: {}` یعنی نقشهٔ واقعی ساخته نمی‌شود و چهار گام بعدی (نگاشت/دروازهٔ سریع/اعتبارسنجی) روی نقشهٔ خالی می‌دوند؛ تست به «تحمل موتور نسبت به نقشهٔ تهی» وابسته است — اگر دروازهٔ سریع (gates_vocabulary) سخت‌گیرانه شود، این تست می‌شکند بی‌آنکه ربطی به اعلان‌ها داشته باشد. جداسازی دو قرارداد (اعلان vs. گیت) کامل نیست.
4. **خط ۴۵–۵۰ (polling با سقف ۵ ثانیه):** چون همهٔ کارها استاب‌اند سقف دور از دسترس است؛ اما اگر روزی بخشی واقعی (مثلاً `lib.use_config`) بماند، CI کند می‌تواند ۵ ثانیه را ببلعد و assert خط ۵۰ پیام «never finished» بدهد — محدودیت پنهان اما قابل‌قبول.
5. **خط ۲۱۸–۲۱۹ و ۲۴۵–۲۴۶ (تکیه بر شمارش Job هنگام DONE):** `(done,total)` پس از پایان، از منطق jobs.py:167-173 می‌آید («state==DONE با numbered → done=total»)؛ تست هر دو شکل را قفل می‌کند: numbered (3,3) و plan-only (0,5) — قرارداد jobs خوب پوشیده شده؛ نکتهٔ منفی: این رفتار دو-سویه است و اگر jobs.py تغییر کند هر دو تست هم‌زمان می‌شکنند (پین‌های عددی بدون ثابت مشترک).
6. **خط ۱۴۸–۱۶۴ (بدون سقف backward):** حالت «اعلان عقب‌رفته» (index < high → پیام «تکمیل بخش‌های عقب‌مانده…» در session.py:1234-1236) در این فایل قفل نشده — پوشش آن اگر باشد در test_web.py است؛ این فایل فقط مسیر رو به جلو را می‌بندد.
7. TODO / ریسک امنیتی / کد مردهٔ دیگر: **یافت نشد** (فایل به دیسک فقط در tmp_path می‌نویسد؛ هیچ شبکه‌ای جز `monkeypatch`).

## ۸) اتصال‌ها

**چه چیزهایی این فایل را مصرف می‌کنند؟** با Grep در `src/` و `tests/`: هیچ فایلی `test_quick_stage_notes` را import یا ارجاع نمی‌کند؛ اجرا فقط از طریق جمع‌آوری pytest/CI.

**این فایل چه چیزهایی را مصرف می‌کند؟**
- `src/lazarus/engine/proposal_engine.py` — `quick` (۱۱۲۶+)، `ask_json` (استاب ۱۱۱)، ثابت‌های `STAGE_COUNT=5` (۵۳) و `QUICK_STAGE_COUNT=3` (۵۹)، خطوط اعلان ۱۱۵۷/۱۱۹۷/۱۲۰۹.
- `src/lazarus/engine/blueprint_engine.py` — `quick_blueprint` (۴۵۸+) با اعلان‌های ۵۳۱/۵۷۵/۵۷۹/۵۸۵، `build_quick_map` (استاب ۱۲۶).
- `src/lazarus/modules/session.py` — `_STAGE_LINE` (۱۰۸۰)، `_stage_reporter` (۱۱۹۳–۱۲۳۸)، چهار نقشهٔ برچسب (۱۱۵۴–۱۱۹۰)، `_run_proposal` (۵۳۲–۶۱۹؛ شاخه‌های ۵۷۳ quick / ۵۸۹ standard)، `Session`/`handle`، ثابت‌های `WORKING` (۵۸)/`PROPOSAL_REVIEW` (۴۰)، `lib.has_key`.
- `src/lazarus/modules/jobs.py` — `Registry` (۱۸۰+)/`get` (۲۱۸)، `Job` (۴۹+) با `plan/at` (۷۸/۹۱) و شمارش پایان (۱۶۷–۱۷۳)، ثابت‌های `RUNNING` (۴۳)/`DONE` (۴۴).
- هم‌خانواده: قرارداد برچسب‌های فارسی در `test_web.py` (سطح HTTP) و پوشش backward در سشن — این فایل لایهٔ engine/dispatch را می‌بندد.
