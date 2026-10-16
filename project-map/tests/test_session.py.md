# مستند کامل فایل `tests/test_session.py`

> تولیدشده در بازبینی عمیق ۴-عاملی LAZARUS · commit 00c699e · tag v5.13.3 · 2026-10-16

## ۱) شناسنامه

| ویژگی | مقدار |
|---|---|
| مسیر | `tests/test_session.py` |
| تعداد خطوط واقعی | ۹۶۴ خط (`wc -l`) |
| حجم | ۴۲٬۴۰۷ بایت (`stat -c %s`) |
| نوع فایل | Python — ماژول تست واحد/یکپارچه pytest |
| جایگاه در پکیج | زیردرخت `tests/`، جفت‌سند اجرایی ماژول `src/lazarus/modules/session.py` |
| نقش یک‌خطی | اثبات این‌که گفتگو یک «ماشین حالت» است: حالت تعیین می‌کند یک پیام چه معنایی دارد، هر مرحله‌ای که وسط کار بمیرد گفتگو را روی گوّاره‌ای قابل‌ادامه رها می‌کند، و هیچ تستی حتی یک کال API واقعی نمی‌زند. |

آمار تست‌ها (شمارش دقیق از کد):
- **۵۴ تابع تست** (۱۲ + ۹ + ۳ + ۵ + ۴ + ۹ + ۴ + ۴ + ۴ در ۹ گروه).
- **۷ تابع پارامتریزه** (خطوط ۶۵، ۷۵، ۹۱، ۱۱۲، ۲۲۵، ۲۳۳، ۲۳۸) با ۳۴ کیس → **۸۱ کیس اجرایی** (۴۷ تست ساده + ۳۴ کیس پارامتریزه).
- ۳ fixture سراسری فایل (`config`، `registry`، `chat`)، ۱ کلاس کمکی (`FakeConfig`)، ۵ تابع کمکی سطح ماژول (`_blueprint_ready`، `_units`، `_crash`، `_boom`، `_failed_twice`)، ۴ ثابت سطح ماژول (`NO_KEY`، `NO_KEY_EN`، `REFUSED`، `REPORTED`) و ۱ متغیر محاسبه‌شده در زمان import (`_WHOLE`).

## ۲) جایگاه در معماری

این فایل مستقیم‌ترین مشتری رفتاریِ `src/lazarus/modules/session.py` است — همان لایه‌ای که روت `/api/chat` در `src/lazarus/web/app.py` پشت آن می‌نشیند و کل پایپ‌لاین chat → Proposal → Blueprint → ISA/compile → executor → install را از پشت یک ماشین حالت هدایت می‌کند. تست‌ها `Session` را با `config` جعلی و `registry` خصوصی می‌سازند (`Session.__init__` در session.py:299 همین دو درز تزریق را عمداً فراهم کرده)، موتورهای سنگین (proposal/blueprint/executor/toolchain) را روی همان درزی که session صدا می‌زند monkeypatch می‌کنند، و اجازه می‌دهند **حلقهٔ واقعی job/thread در `jobs.Registry`** اجرا شود تا قراردادهای چندنخی (قفل busy، `_settle` از نخ کارگر، مهاجرت state روی دیسک) همان‌طور که در تولید رخ می‌دهد آزموده شود. سرشترِ فایل (خطوط ۱–۱۷) صریح است: این فایل جای `test_classify.py` قدیمی را گرفته؛ دیگر طبقه‌بند پیام نیست که آزموده می‌شود بلکه این است که «حالت» ابهام را حل می‌کند — فقط `idle` طبقه‌بندی می‌کند و همان کلمه در `idle` و پشت گوّاره دو معنا دارد. دو درس بازمانده از دمو مستقیماً قفل شده‌اند: «تو کی هستی» هرگز وب‌سایت نمی‌سازد و یک درخواست واقعی هرگز با چت اشتباه نمی‌شود. بلوگ گزارش‌شدهٔ v5.13.0/v5.13.1 (blueprint تمام‌شده اما گوّارهٔ بسته، quick map وصل‌نشده، شمارندهٔ عقب‌رفته، واحد گیرکردهٔ بی‌خروج) هرکدام بلوک تست اختصاصی خودشان را در همین فایل دارند.

## ۳) وابستگی‌ها

| واردشده | از کجا | دقیقاً برای چه |
|---|---|---|
| `threading` | stdlib | `threading.Event` برای نگه‌داشتن نخ کارگر در تست‌های قفل busy/stop (خطوط ۳۳۶، ۳۴۸). |
| `time` | stdlib | `time.sleep(0.01)` در حلقه‌های است polling وضعیت job تا ۵۰۰ تکرار ≈ ۵ ثانیه (خطوط ۴۶۶، ۶۳۹، ۶۶۹، ۸۶۹). |
| `pytest` | pytest | `@pytest.fixture` (۳۵، ۴۱، ۴۷)، `@pytest.mark.parametrize` (۶۵، ۷۵، ۹۱، ۱۱۲، ۲۲۵، ۲۳۳، ۲۳۸)، `pytest.MonkeyPatch()` دستی در `_crash` (خط ۷۳۲). |
| `intake` | `lazarus.engine` (src/lazarus/engine/intake.py) | `screen_message` (۸۴، ۱۰۶، ۱۴۶، ۱۶۴، ۲۸۱)، `canned` (۱۷۰، ۱۸۳ — re-export از gates_vocabulary.py:298 در intake.py:53-56)، `local_readiness` (۱۹۸)، `READY_SCORE` (۱۹۸). |
| `jobs` | `lazarus.modules` (src/lazarus/modules/jobs.py) | `jobs.Registry()` (۴۳)، `registry.start/get` (۳۳۷، ۳۴۹، ۴۶۲، ۸۶۵)، `jobs.Job` (۵۵۳، ۵۶۸، ۵۸۱، ۵۹۶، ۶۸۶، ۷۰۰)، `jobs.RUNNING/DONE/FAILED` (۴۶۴، ۵۰۴، ۵۲۰، ۵۳۶، ۶۳۷، ۶۶۸، ۶۸۸–۷۰۲، ۷۴۳–۷۴۶، ۸۶۷). |
| `projects` | `lazarus.modules` (src/lazarus/modules/projects.py) | `projects.get` (۴۰۴، ۴۱۹، ۴۴۸، ۶۲۳، ۶۵۶، ۷۳۰، ۸۵۸)، `set_current` (۴۰۴، ۴۲۰، ۴۴۹، ۶۲۴، ۶۵۷، ۷۳۱، ۸۵۹)، `read_json` (۴۲۳). |
| `session as S` | `lazarus.modules` (src/lazarus/modules/session.py) | تقریباً همه‌چیز: `S.Session` (۴۹، ۱۰۷، ۱۸۱، ۳۷۴، ۳۸۳، ۳۹۶، ۴۰۶، ۴۲۱، …)، ثابت‌های وضعیت `S.IDLE/PROPOSAL_REVIEW/BLUEPRINT_REVIEW/PROGRAM_REVIEW/BUILT/LIVE/ARCHIVED`، ثابت‌های وضعیت پاسخ `S.CHAT/WORKING/ERROR`، خصوصی‌های `S._matches/_YES/_NO/_MESSAGES/_stage_reporter/_MAX_NOTES/_MAX_DESCRIPTION_CHARS/_describe_proposal`، و زیرماژول‌های درزِ patch: `S.lib`، `S.proposal_engine`، `S.blueprint_engine`، `S.executor`، `S.toolchain`. |

نکته: فایل هیچ import مربوط به pytest-plugin یا conftest ندارد و برخلاف `test_executor.py` از `conftest.py` چیزی نمی‌گیرد — دنیایش کاملاً مستقل است.

## ۴) ثابت‌ها و متغیرهای سطح ماژول

| نام | نوع | مقدار/پیش‌فرض | نقش و اثر |
|---|---|---|---|
| `FakeConfig` | کلاس (خط ۲۷–۳۱) | — | بدلِ `core.config.Config`؛ فقط `base_dir`، `output_dir = base/"output"` و `data = {"api": {"url": "http://stub/v1/", "key": "", "model": "m"}}` را دارد. کلید خالی یعنی هر مرحله‌ای که می‌خواست پول کال بدهد `_ready()` را بلاک می‌کند. در خط ۹۲۲ یک نسخه با `key="k"` ساخته می‌شود (تنها تستی که کلید دارد). |
| `NO_KEY` | `str` (خط ۵۶) | `S._MESSAGES["Persian"]["no_key"]` = «❌ اول API را در تنظیمات وارد کنید.» (session.py:127) | متن امتناع فارسی؛ سنجش هویتِ پاسخ به‌جای شمارش توکن‌ها. |
| `NO_KEY_EN` | `str` (خط ۵۷) | `S._MESSAGES["English"]["no_key"]` = «❌ Set the API endpoint in settings first.» (session.py:201) | متن امتناع انگلیسی برای تست زبان (خط ۳۷۹). |
| `REFUSED` | `tuple[str, str]` (خط ۵۸) | `(NO_KEY, NO_KEY_EN)` | «همان امتناع، به هر زبانی که کاربر حرف زد»؛ قلب همهٔ assertهای `out["response"] in REFUSED`. |
| `REPORTED` | `str` (خط ۱۲۹–۱۳۰) | بریف بلند وبلاگ («یه وب لاگ شخصی میخوام که با فرمت md …») | پیامِ واقعیِ تراکنشِ گزارش‌شده که سه بار سلام گرفت؛ فیکسچرِ باگ «وب لاگ» با فاصله. |
| `_WHOLE` | `int` (خط ۴۸۹) | `S.blueprint_engine.remaining_units(_units(0))` — **در زمان import با موتور واقعی محاسبه می‌شود** | اندازهٔ کل برنامهٔ blueprint برای طرحی بدون هیچ ماژول/کلاس/جدول/UseCase (context+architecture+ui pass). «یک‌بار گفته‌شده، از خود موتور» تا تغییر برنامهٔ موتور = تغییر تست، نه عبور بی‌صدا. |

## ۵) کلاس‌ها و توابع

### ۵.۰) کلاس و fixtureها و helperها (پیش‌نیاز همهٔ تست‌ها)

**کلاس `FakeConfig` — خط ۲۷–۳۱**
- امضا: `FakeConfig(base, key="")`. ورودی: `base` = `pathlib.Path` (در عمل `tmp_path`)؛ خروجی: نمونه با `base_dir`، `output_dir`، `data`. هیچ raise یا IO.
- گام‌ها: (۱) `base_dir = base`؛ (۲) `output_dir = base/"output"` (فقط path، ساخته نمی‌شود)؛ (۳) `data["api"]` با url استاب `http://stub/v1/`، `key` پیش‌فرض `""` و `model="m"`.
- عوارض: هیچ — هیچ فایلی نمی‌نویسد؛ `key=""` یعنی `lib.has_key()` در session.py:372 خطای «no_key» می‌دهد.

**fixture `config(tmp_path)` — خط ۳۴–۳۷**
- `return FakeConfig(tmp_path)` — بدون کلید؛ docstring: «هر مرحله‌ای که می‌خواست یک کال خرج کند، به‌جایش امتناع می‌کند.»

**fixture `registry()` — خط ۴۰–۴۳**
- `return jobs.Registry()` — رجیستری **خصوصیِ هر تست** تا job تستی هرگز job تست دیگر را نبیند و `handle()` بر اساس `registry.active()` (session.py:387) درست تصمیم بگیرد.

**fixture `chat(config, registry)` — خط ۴۶–۵۳**
- امضای تابع داخلی: `send(message, state=None) -> tuple[Session, dict]`.
- گام‌ها: (۱) `sess = S.Session(config, registry=registry)` — هر فراخوانی یک Session نو؛ (۲) اگر `state` داده شده باشد `sess.data["state"] = state` (**بدون save** — برای تست‌های بدون پروژه ذخیره no-op است، برای تست‌های با پروژه `handle` در انتها ذخیره می‌کند)؛ (۳) `return sess, sess.handle(message)`.

**`_blueprint_ready(config, registry, monkeypatch, outcome, depth="quick") -> tuple[jobs.Job, Session]` — خط ۴۴۱–۴۶۸**
- ورودی: `outcome` تابعی که به‌جای موتور blueprint صدا زده می‌شود (نتیجه یا exception)؛ `depth` تعیین می‌کند کدام درز پچ شود (`quick_blueprint` یا `build_blueprint`).
- گام‌ها: (۱) پروژهٔ «a shop» ساخته و current می‌شود (۴۴۸–۴۴۹)؛ (۲) `config.data["build_depth"] = depth` (۴۵۰)؛ (۳) patch `S.lib.has_key → lambda: True` و `S.proposal_engine.load_proposal → lambda path: {}` (۴۵۱–۴۵۲)؛ (۴) patch موتور متناسب با depth (۴۵۳–۴۵۵)؛ (۵) Session با `state=PROPOSAL_REVIEW` و `save()` (۴۵۷–۴۵۹)؛ (۶) `sess.handle("بله")` — assert `status == WORKING` (۴۶۰–۴۶۱)؛ (۷) `job = registry.get(out["job"])` و حلقهٔ polling ۵۰۰×۱۰ms تا `job.state != RUNNING`، سپس assert «job blueprint تمام نشد» (۴۶۲–۴۶۷)؛ (۸) `return job, S.Session(...)` — **Session تازه که state را از دیسک می‌خواند** (۴۶۸).
- عوارض: نخ واقعی؛ خروجی state بعدی صرفاً از `session.json` روی دیسک خوانده می‌شود — قلب تست‌های `_settle`.

**`_units(count) -> dict` — خط ۴۷۱–۴۸۳**
- `{"progress": {"completed": [f"u{i}" for i in range(count)]}}` — blueprint با `count` واحد «تمام‌شده» و **بدون هیچ ساختار** (ماژول/کلاس/جدول/UseCase). docstring (۴۷۲–۴۸۲): کامل بودن با `remaining_units` است که طرح را از شکل خود طراحی بازمی‌سازد و به ادعای بلوک progress اعتنایی ندارد؛ پس فیکسچری که total خودش را اعلام کند با خودش هم‌نظر می‌شد — «کوچک‌ترین برنامهٔ صادقانه‌ای که موتور می‌فهمد» همین ساختار-خالی است.

**`_WHOLE = S.blueprint_engine.remaining_units(_units(0))` — خط ۴۸۶–۴۸۹**
- با کامنت (۴۸۶–۴۸۸): «زمینه، معماری و ui pass: چیزی که موتور برای طرحی بدون ماژول/کلاس برنامه می‌کند. یک‌بار، از خود موتور، اعلام شد تا تغییر برنامه = تغییر تست، نه عبور بی‌صدا.»

**`_crash(config, registry, state, message, arrange) -> str` — خط ۷۲۸–۷۴۹**
- «از `state` مرحله را تأیید کن، نخش را بکش، بگو کجا فرود آمدیم.»
- گام‌ها: (۱) پروژهٔ «a shop» + current (۷۳۰–۷۳۱)؛ (۲) `pytest.MonkeyPatch()` دستی با `try/finally: patch.undo()` (۷۳۲، ۷۴۸–۷۴۹)؛ (۳) patch `S.lib.has_key → True` و سپس `arrange(patch)` برای پچ موتور همان مرحله (۷۳۴–۷۳۵)؛ (۴) Session، `state`، `save`، `handle(message)` با assert `status == WORKING` (۷۳۶–۷۴۰)؛ (۵) polling تا پایان نخ و assert `job.state == FAILED` «مرحله همان‌طور که چیده بودی مرد» (۷۴۱–۷۴۶)؛ (۶) بازگشت `S.Session(...).state` — state بعدی از دیسک.
- raises: AssertionError در هر گام اگر قرارداد شکسته شود؛ `patch.undo()` در finally تضمین پاکیزگی.

**`_boom(*a, **k) -> NoReturn` — خط ۷۵۲–۷۵۳**
- `raise RuntimeError("quota exhausted")` — مرگ استاندارد هر مرحله در گروه «every stage».

**`_failed_twice(unit="methods:Post", reason="not a JSON object") -> dict` — خط ۸۱۲–۸۱۶**
- `design = {"progress": {"completed": [], "failed": {}, "calls_used": 0}}` سپس **دو بار** `S.blueprint_engine.mark_failed(design, unit, reason)` (blueprint_store.py:128). به سقف واقعی `MAX_UNIT_ATTEMPTS = 2` (blueprint_store.py:37، قابل‌تغییر با `LAZARUS_BP_UNIT_ATTEMPTS`) تکیه دارد.

---

### ۵.۱) گروه ۱ — «idle: تنها حالتی که طبقه‌بند دارد» (خطوط ۶۱–۲۱۸)

| نام (خط) | سناریو | گام‌ها | assertهای کلیدی | چه قراردادی قفل می‌شود |
|---|---|---|---|---|
| `test_a_greeting_is_answered_and_builds_nothing` (۶۵–۷۲، پارامتریزه ×۵: «سلام»، «سلام خوبی»، «hi»، «hello»، «صبح بخیر») | سلام در idle پاسخ چت می‌گیرد و هیچ کاری شروع نمی‌شود | `chat(message)` | `out["status"] == S.CHAT`؛ `out["job"] == ""`؛ `registry.active() is None` | idle فقط گفتگو؛ سلام کار نمی‌سازد و job ثبت نمی‌شود. |
| `test_asking_what_lazarus_is_never_builds_a_website` (۷۵–۸۸، ×۴: «تو کی هستی»، «تو چی هستی»، «who are you»، «what are you») | باگ تیتری دمو: سؤال دربارهٔ لازاروس به build سرریز می‌شد | assert مستقیم `intake.screen_message(message) == "about"`، سپس `chat(message)` | status == CHAT؛ `out["state"] == S.IDLE`؛ `registry.active() is None` | دستهٔ `about` در intake وجود دارد و web مسیر آن را دارد؛ «تو کی هستی» هرگز وب‌سایت نمی‌سازد. |
| `test_filler_is_nudged_not_built` (۹۱–۹۵، ×۳: «ممنون»، «مرسی»، «thanks») | پرکننده نورت می‌شود، نه ساخته | `chat(message)` | status == CHAT؛ `registry.active() is None` | filler در idle فقط nudge. |
| `test_the_nudge_escalates_instead_of_repeating_itself` (۹۸–۱۰۹) | چهار نوبت مبهم باید چهار پاسخ متفاوت بگیرد (نردبان `_LADDER`) | assert `screen_message("یه چیزی") == "unclear"`؛ Session دستی؛ ۴ بار `handle("یه چیزی")` و جمع `response`ها | `len(set(replies)) == 4` | docstring (۱۰۳–۱۰۴) توضیح می‌دهد probe باید `unclear` باشد نه `nonsense`؛ نردبان تشدید session.py:۴۳۸–۴۴۴ باید ≥۴ پلهٔ متمایز داشته باشد (تکرارِ یک خط = «هیچ‌کس گوش نمی‌دهد»). |
| `test_a_real_request_reaches_the_proposal_stage` (۱۱۲–۱۲۶، ×۴ شامل کوتاهِ «سایت میخوام») | درخواست واقعی بدون کلید، در *پروپوزال* امتناع می‌شود — یعنی درخواست خوانده شده | `chat(message)` | `status == S.ERROR`؛ `out["response"] in REFUSED` | درخواست واقعی هرگز چت تلقی نمی‌شود؛ امتناعِ no_key تنها از `_begin` (session.py:۵۱۱) بیرون می‌آید. «سایت میخوام» عمداً هست: دمو آن را قورت می‌داد. |
| `test_the_reported_message_reaches_the_proposal_stage` (۱۲۹–۱۴۹) | پیام گزارش‌شده (سه سلام پشت‌سرهم) | assert `screen_message(REPORTED) == "signal"`؛ `chat(REPORTED)` | status == ERROR (با پیام «بریف چت گرفته شد» اگر نه)؛ `response in REFUSED` | واژگان signal حالا «وب لاگ» با فاصله را هم می‌شناسد (نیمهٔ اول)؛ نیمهٔ دوم در تست بعد. |
| `test_a_brief_the_vocabulary_misses_is_still_read_as_a_project` (۱۵۲–۱۷۰) | بریفی که هیچ کلمهٔ signal ندارد | assert `screen_message(message) == "unclear"` (۱۶۲–۱۶۴)؛ `chat(message)` | status == CHAT؛ `response == intake.canned("Persian", "partial")` | مسیر `unclear`-اما-جدی: `unclear` در `USELESS_KINDS` نیست (intake.py:50) و web با `local_readiness < READY_SCORE` همان سؤالِ intake («partial») را می‌پرسد — session.py:۴۳۵–۴۳۶ و ۴۶۸. |
| `test_asking_twice_is_the_limit_before_building_anyway` (۱۷۳–۱۸۷) | سقف پرسش = دو دور، بعد ساختن روی فرض‌ها | Session دستی؛ ۲ بار `handle(message)` (همه `partial`)؛ بار سوم | هر دو پاسخ == `canned("Persian","partial")`؛ سوم: `status == ERROR` + `response in REFUSED` («بار سوم دوباره پرسید به‌جای ساختن») | آینهٔ `MAX_CLARIFY_ROUNDS` اینتِیک: `unclear >= 2` → `_begin` (session.py:۴۷۱–۴۷۴)؛ بریفِ ناشناخته حلقهٔ بی‌نهایت نمی‌شود. |
| `test_a_short_unclear_message_is_still_nudged` (۱۹۰–۲۰۱) | گارد فیکس: تکه‌کلام نباید وب‌سایت بسازد | برای «یه چیزی» و «رنگ اصلی رو آبی کن»: assert `intake.local_readiness(message) < intake.READY_SCORE`؛ `chat(message)` | status == CHAT؛ `registry.active() is None` | خطِ `READY_SCORE` (intake.py:44) مرزِ «سؤال/شروع» است؛ زیر خط فقط nudge. |
| `test_a_wordy_dead_end_does_not_build_anything` (۲۰۴–۲۰۷) | جملهٔ پرگفت‌ووی بی‌محتوا | `chat("خب باشه مرسی هرچی")` | status == CHAT؛ `registry.active() is None` | طولِ بی‌بارِ محتوایی = nudge، نه build. |
| `test_a_question_mark_does_not_cancel_a_real_request` (۲۱۰–۲۱۲) | درخواست مؤدبانه با علامت سؤال | `chat("میشه یه سایت فروشگاهی برام بسازی؟")` | `status == S.ERROR` («درخواست مؤدبانه چت خوانده شد») | علامت سؤال درخواست را خراب نمی‌کند. |
| `test_nothing_is_spent_before_a_key_exists` (۲۱۵–۲۱۸) | قبل از وجود کلید هیچ‌چیز خرج نمی‌شود | `chat("یه فروشگاه اینترنتی میخوام")` | `registry.active() is None` («با بی‌کلیدی job شروع شد»)؛ `not (tmp_path/"projects").exists()` («با این حال پروژه ساخته شد») | `_begin` قبل از هر اثر جانبی روی `_ready()` بلاک می‌شود؛ نه job، نه پوشهٔ پروژه. |

### ۵.۲) گروه ۲ — «گوّاره‌ها: همان کلمه، معنای دیگر» (خطوط ۲۲۱–۳۲۳)

| نام (خط) | سناریو | گام‌ها | assertهای کلیدی | چه قراردادی قفل می‌شود |
|---|---|---|---|---|
| `test_yes_at_a_gate_is_approval` (۲۲۵–۲۲۹، ×۱۰: «بله»، «آره»، «باشه»، «تایید»، «بریم»، «yes»، «ok»، «go ahead»، «yes please»، «بله لطفا») | بله‌های تک‌کلمه‌ای و دوبخشیِ بی‌محتوا تأییدند | `S._matches(message, S._YES)` | True برای هر ۱۰ | واژگان مشترک YES (gates_vocabulary.py:65–79) در `_matches` کل-پیام (session.py:75–91). |
| `test_no_at_a_gate_is_refusal` (۲۳۳–۲۳۵، ×۵: «نه»، «خیر»، «no»، «cancel»، «لغو») | نه‌ها امتناع‌اند | `S._matches(message, S._NO)` | True برای هر ۵ | واژگان NO (gates_vocabulary.py:81–87). |
| `test_a_verdict_with_an_instruction_after_it_is_not_a_verdict` (۲۳۸–۲۵۰، ×۳) | «نه، رنگش رو عوض کن» و «بله ولی منوی بالا رو حذف کن» احکام نیستند | دو assert برای هر پیام | `not _matches(message, S._YES)` **و** `not _matches(message, S._NO)` | علت تطبیقِ کل-پیام در `_matches` (docstring session.py:79–82): substring «نه، رنگش رو عوض کن» را نهِ ساده می‌خواند و دستورِ بعدش را دور می‌ریزد — همان ردهٔ باگ دمو. |
| `test_the_same_word_means_different_things_in_different_states` (۲۵۳–۲۶۸) | «بله» در idle دردسر، پشت گوّارهٔ پروپوزال تأیید | `chat("بله")` در idle؛ سپس `chat("بله", state=PROPOSAL_REVIEW)` | idle: status == CHAT و `registry.active() is None`؛ gated: status == ERROR و `response == NO_KEY` (دقیق، فارسی) | «کلِ نقطهٔ ماشین حالت در یک تست»؛ «بله» تا جایی که بدون کلید ممکن است جلو می‌رود (روی گوّاره به no_key می‌خورد). |
| `test_a_note_at_the_proposal_gate_is_a_revision_not_a_new_project` (۲۷۱–۲۹۰) | «رنگ اصلی رو آبی کن» در idle ابهام است؛ پشت گوّاره بازبینیِ پروپوزال | assert `screen_message == "unclear"` (۲۸۱)؛ idle: CHAT (۲۸۳–۲۸۴)؛ gated: `chat(..., state=PROPOSAL_REVIEW)` (۲۸۶–۲۸۸) | gated: status == ERROR، `response in REFUSED`؛ `sess.data["state"] == PROPOSAL_REVIEW` («بازبینی گوّاره را ریست نکرد»)؛ `sess.data["notes"] == []` («یادداشتی برای نوبتی که هرگز اجرا نشد نگه داشته نشد») | مسیر revision در `_review_proposal` (session.py:۶۲۱–۶۳۶) اول `_ready()` (۶۳۱) بعد `_append_revision` (۶۳۴) — امتناعِ تمیز بدون نیم‌اعمال‌شده. |
| `test_the_blueprint_gate_offers_two_honest_options` (۲۹۳–۳۰۱) | گوّارهٔ blueprint بازبینی نمی‌پذیرد | `chat("فونت رو عوض کن", state=BLUEPRINT_REVIEW)` | status == CHAT؛ `response == S._MESSAGES["Persian"]["blueprint_no_revise"]` | مرزِ صادقانه session.py:۸۰۰–۸۰۳: `build_blueprint` note سطح‌بالا نمی‌گیرد، پس به‌جای لوله‌کشیِ دروغین دو گزینهٔ بله/برگرد. |
| `test_back_at_the_blueprint_gate_returns_to_the_proposal` (۳۰۴–۳۰۶) | «برگرد» یک پله پایین | `chat("برگرد", state=BLUEPRINT_REVIEW)` | `sess.data["state"] == PROPOSAL_REVIEW` | BACK در `_review_blueprint` (session.py:۷۹۷–۷۹۹). |
| `test_no_at_the_program_gate_returns_to_the_blueprint` (۳۰۹–۳۱۱) | «نه» پشت گوّارهٔ برنامه یک پله پایین | `chat("نه", state=PROGRAM_REVIEW)` | `sess.data["state"] == BLUEPRINT_REVIEW` | `_review_program` (session.py:۸۴۳–۸۴۵) — برنامه از blueprint کامپایل شده و چیزی برای چانه ندارد. |
| `test_a_conversational_message_after_a_build_is_still_conversation` (۳۱۴–۳۲۳) | بعد از build تمام‌شده، سلام همچنان گفتگوست | `chat("سلام", state=BUILT)` | status == CHAT؛ `registry.active() is None` | مسیر `built`: هر چیز غیرِ بله/نه به idle برمی‌گردد (docstring ۳۱۶–۳۱۹) — سلام بعد از build «نهِ نصب» خوانده نمی‌شود. |

### ۵.۳) گروه ۳ — «قفل busy» (خطوط ۳۲۶–۳۶۱)

| نام (خط) | سناریو | گام‌ها | assertهای کلیدی | چه قراردادی قفل می‌شود |
|---|---|---|---|---|
| `test_a_message_during_a_build_is_answered_not_swallowed` (۳۳۰–۳۴۴) | پیام وسط build پاسخ می‌گیرد، نه بلعیده می‌شود | `gate = threading.Event()`؛ `registry.start("build", lambda job: gate.wait(5), label="build")`؛ `handle("یه سایت میخوام")` در try؛ `gate.set()` در finally | `status == S.WORKING`؛ `out["job"]` حقیقت دارد؛ `"build" in out["response"]` (label در پیام busy) | docstring (۳۳۱–۳۳۵): چک busy **همان قفل** است — در حین job، نخِ کارگر تنها نویسندهٔ `session.json` است (session.py:۳۸۲–۳۹۰) و نوبتِ میانه build رد می‌شود تا زیر پای thread state را تغییر ندهد. |
| `test_stop_is_a_request_not_a_kill` (۳۴۷–۳۵۵) | stop درخواست توقف است، نه کشتن | job با gate؛ `S.Session(...).stop()`؛ `gate.set()` در finally | `out["job"] == job.id`؛ `job.stopping is True` | `stop()` (session.py:۱۰۶۴–۱۰۷۰) پرچم می‌گذارد؛ موتورها در مرز امن می‌ایستند. |
| `test_stop_with_nothing_running_says_so` (۳۵۸–۳۶۱) | stop بدون کارِ در جریان | `stop()` بدون job | `status == S.CHAT`؛ `out["job"] == ""` | پیام «nothing» (session.py:۱۰۶۷–۱۰۶۸) با شکل پاسخ CHAT. |

### ۵.۴) گروه ۴ — «زبان و ماندگاری» (خطوط ۳۶۴–۴۲۵)

| نام (خط) | سناریو | گام‌ها | assertهای کلیدی | چه قراردادی قفل می‌شود |
|---|---|---|---|---|
| `test_the_reply_follows_the_language_of_the_request` (۳۶۸–۳۷۹) | زبان پاسخ از زبان درخواست | دو `handle` روی دو Session: فارسی و «I want an online shop for my bakery» | `persian["response"] == NO_KEY`؛ `english["response"] == NO_KEY_EN` | docstring (۳۶۹–۳۷۳): هر دو درخواست جدی‌اند (شرط ست‌کردن زبان — session.py:۳۹۸–۴۰۱) و هر دو به همان دلیل رد می‌شوند؛ تنها متغیر، زبان است. |
| `test_a_stray_ok_does_not_flip_the_conversation_to_english` (۳۸۲–۳۸۷) | یک ok حواس‌پرت زبان را عوض نمی‌کند | `handle("سلام")`؛ assert زبان؛ `handle("ok")` | قبل: `"Persian"`؛ بعد: همچنان `"Persian"` («یک کلمهٔ filler زبان را عوض کرد») | زبان فقط با پیامِ substantive ست می‌شود (session.py:۳۹۹–۴۰۱). |
| `test_a_session_with_no_project_still_answers` (۳۹۰–۳۹۹) | نصب تازه = بدون پروژه | `sess.project is None`؛ `handle("سلام")`؛ `sess.save()` | status == CHAT؛ `save()` no-op و raise نمی‌کند | `Session.__init__` → `projects.current` = None؛ `_read` blank (session.py:۳۰۷–۳۱۱)؛ `save` گارد (۳۱۸–۳۲۰) — اولین کارِ کاربرِ جدید سلام است و جایی برای ذخیره هم نیست. |
| `test_state_survives_between_turns` (۴۰۲–۴۱۰) | هر درخواست Session نو می‌سازد، پس گوّاره باید روی دیسک باشد | پروژه بساز+current؛ `first.data["state"]=BLUEPRINT_REVIEW; first.save()`؛ Session سوم | `S.Session(...).state == BLUEPRINT_REVIEW` | ماندگاری state از طریق `session_path` (projects.py:80) و `_read` (session.py:۳۱۲–۳۱۶). |
| `test_only_stable_states_are_written_to_disk` (۴۱۳–۴۲۵) | فقط وضعیت‌های باثبات روی دیسک می‌روند | پروژه + Session تازه + `save()`؛ `projects.read_json(project.session_path, default={})` | `stored["state"] in (IDLE, PROPOSAL_REVIEW, BLUEPRINT_REVIEW, PROGRAM_REVIEW, BUILT, LIVE)` | docstring (۴۱۴–۴۱۸): state `proposing` که از crash جان سالم می‌برد، گفتگو را در مرحله‌ای بدون نخ کارگر گِرِه می‌کند؛ «در حال اجرا» مالِ job registry است نه فایل session (وضعیت‌های گذرا: `LIVE_EDITING` session.py:49 و شفای آن در handle:۳۹۲–۳۹۶). |

### ۵.۵) گروه ۵ — «باگ گزارش‌شده: blueprint تمام شد اما گوّاره بسته ماند» (خطوط ۴۲۸–۵۳۹)

کامنت بلوکی ۴۲۸–۴۳۹ شرح باگ زندهٔ گزارش‌شده است: blueprint.json با ۳۸ واحد روی دیسک بود و گفتگو هنوز در proposal_review می‌نشست؛ «بله» مرحلهٔ پانزده‌دقیقه‌ای را از نو شروع می‌کرد به‌جای رفتن به مرحلهٔ بعد. علت ماشین حالت نبود: `_settle(BLUEPRINT_REVIEW)` خطِ بعد از `build_blueprint(...)` است و هر خروج از آن مسیر دیگر — raise یا بازگشت با واحدِ بدهکار — گذار را رد می‌کرد. «هر دو مسیر اینجا پین شده‌اند.»

| نام (خط) | سناریو | گام‌ها | assertهای کلیدی | چه قراردادی قفل می‌شود |
|---|---|---|---|---|
| `test_the_fixtures_agree_with_the_engine` (۴۹۲–۴۹۵) | پیش‌فرض دو تست بعد، چک‌شده نه فرض‌شده | `remaining_units(_units(_WHOLE))` و `remaining_units(_units(_WHOLE-1))` | `== 0` و `== 1` | ثابت `_WHOLE` واقعاً «کل کار» موتور است؛ فیکسچر و موتور هم‌زبان‌اند. |
| `test_a_finished_blueprint_opens_the_next_gate` (۴۹۸–۵۰۴) | مسیر خوشحال، یک‌بار بیان‌شده | `_blueprint_ready(..., lambda *a, **k: _units(_WHOLE), depth="standard")` | `after.state == BLUEPRINT_REVIEW`؛ `job.state == jobs.DONE` | کارِ کامل گفتگو را جلو می‌برد: `_settle(BLUEPRINT_REVIEW)` در session.py:۷۸۷. |
| `test_a_blueprint_that_raises_leaves_a_gate_that_resumes` (۵۰۷–۵۲۲) | باگ گزارش‌شده — مسیر raise | `explode` = `raise RuntimeError("quota exhausted")`؛ `_blueprint_ready(..., explode, depth="standard")` | `job.state == jobs.FAILED`؛ `after.state == PROPOSAL_REVIEW` («مرحلهٔ مرده session را سرگردان نکرد»)؛ `S._matches("بله", S._YES)` | docstring (۵۰۹–۵۱۳): همهٔ واحدهای تمام‌شده checkpoint شده‌اند؛ fix نبودنِ آن‌ها نیست، رهاکردنِ گفتگو در جایی است که یک کلمه stage را از سر می‌گیرد — `_settle(PROPOSAL_REVIEW)` قبل از `raise` در session.py:۷۱۴–۷۲۴. |
| `test_a_half_built_blueprint_does_not_pass_as_finished` (۵۲۵–۵۳۹) | مسیر بازگشتِ عادی با بدهی | `half = _units(_WHOLE - 2)`؛ `_blueprint_ready(..., lambda: half, depth="standard")` | `job.state == jobs.DONE`؛ `after.state == PROPOSAL_REVIEW`؛ `job.result["status"] == S.ERROR`؛ `"2" in job.result["response"]` («به کاربر گفته نمی‌شود چقدر مانده») | docstring (۵۲۷–۵۳۱): «نخ raise نکرد» ≠ «طراحی کامل است»؛ بازکردن گوّارهٔ بعد اینجا برنامه‌ای از blueprintِ بی‌اکثرِ کلاس‌هاش کامپایل می‌کرد — چکِ `remaining_units` در session.py:۷۶۵–۷۸۵ و پیام `blueprint_partial` (خط ۱۳۸) با `{left}`. |

### ۵.۶) گروه ۶ — «پیشرفت: چیزی که حباب و نوار مرحله می‌خوانند» (خطوط ۵۴۲–۷۱۵)

| نام (خط) | سناریو | گام‌ها | assertهای کلیدی | چه قراردادی قفل می‌شود |
|---|---|---|---|---|
| `test_engine_log_lines_become_a_step_count` (۵۴۶–۵۶۳) | خطوط لاگ انگلیسی موتور به شمارندهٔ مرحله بدل می‌شوند | `job = jobs.Job("blueprint","blueprint")`؛ `report = S._stage_reporter(job, 10)`؛ `report("[1/10] reading the proposal...")`؛ `report("wrote a file")`؛ `report("[4/10] designing each class...")` | `job.total == 10` قبل از اولین خط؛ `(job.done, job.now) == (1, "خواندن پیش‌زمینهٔ پروژه")`؛ خط بی‌شماره: `job.done == 1`؛ `(4, "طراحی کلاس‌ها")`؛ `len(job.snapshot()["log"]) == 3` («خط بی‌شماره از لاگ حذف نشد») | `_stage_reporter` (session.py:۱۱۹۳–۱۲۳۸): `plan(total)` فوری؛ regex `_STAGE_LINE` (۱۰۸۰)؛ برچسب فارسی `_STAGE_LABELS_FA` (۱۱۵۴–۱۱۶۶)؛ خطوط بی‌شماره فقط لاگ. باگِ پیشینه: poll route با total=0 کلمهٔ لخت «blueprint» را ۱۵ دقیقه نشان می‌داد. |
| `test_a_resumed_stage_never_reads_as_going_backwards` (۵۶۶–۵۷۲) | مرحلهٔ ازسرگرفته عقب‌رفتن نیست | `report("[7/10] tables")` سپس `report("[3/10] a late line...")` | `job.done == 7` | `at()` شماره‌اش را خودش می‌گوید (session.py:۱۲۳۰–۱۲۳۳)؛ skip نباید نوار را برگرداند. |
| `test_a_backwards_announcement_says_what_is_happening` (۵۷۵–۵۹۱) | اعلامِ عقب‌رفته صادقانه نام‌گذاری می‌شود | `report("[6/10] mapping entities...")` سپس `report("[4/10] designing each class...")`؛ `snap = job.snapshot()` | `snap["done"] == 6` («شمارنده نباید عقب برود»)؛ `"عقب‌مانده" in snap["now"]`؛ `"4" in snap["now"]`؛ خط خام در `snap["log"]` | گزارش مالک روی 5.13.0 (docstring ۵۷۶–۵۸۰): high-water mark + یادداشتِ «تکمیل بخش‌های عقب‌ماندهٔ مرحلهٔ 4 از 10» (session.py:۱۲۳۴–۱۲۳۶). |
| `test_the_stage_note_speaks_persian` (۵۹۴–۵۹۹) | اعلام انگلیسی موتور = نام فارسی مرحله | `report("[6/10] mapping entities onto tables...")` | `job.snapshot()["now"] == "نگاشت موجودیت‌ها روی جدول‌ها"` | نگاشت `_STAGE_LABELS_FA[6]` (session.py:۱۱۶۱). |
| `test_quick_depth_dispatches_the_one_call_blueprint` (۶۰۲–۶۴۵) | depth پیش‌فرض باید به موتور تک‌کال برود، نه ماراتن | شمارندهٔ `seen`؛ پچ هر دو موتور؛ Session با `PROPOSAL_REVIEW`؛ `handle("بله")`؛ polling تا پایان job | `seen == {"quick": 1, "standard": 0}`؛ `after.state == BLUEPRINT_REVIEW`؛ `"یک کال" in job.result["response"]` | درزِ گزارش مالک (docstring ۶۰۴–۶۰۹): 5.13.0 نقشهٔ quick را کتابخانه‌ای فرستاد ولی session حلقهٔ ده‌مرحله‌ای را می‌رفت؛ انتخاب depth در session.py:۶۵۴–۶۶۲ و پیام `blueprint_quick` (۱۴۹). |
| `test_quick_degrade_is_named_openly` (۶۴۸–۶۷۷) | وقتی مدل در دسترس نیست، پرکردن قاعده‌محور دلیلش را همان‌جا می‌گوید | `quick_outcome` با `degraded=True` و `degraded_reasons=["the API was unreachable"]`؛ همان سناریوی تأیید | `job.state == DONE`؛ `"قالب" in response`؛ `"unreachable" in response`؛ `after.state == BLUEPRINT_REVIEW` («quickِ degraded همچنان کامل است — گوّاره را باز می‌کند») | «کامل بالعِهدِ ساخت» (session.py:۷۲۶–۷۵۳): ledger degrade به فارسی ترجمه/منتقل می‌شود (`_quick_reason_fa` ۱۱۰۴–۱۱۴۵) و گوّاره باز می‌شود. |
| `test_a_numbered_job_finishes_full_and_not_one_over` (۶۸۰–۶۹۵) | پایانِ دقیقاً پر: 10/10، نه 11/10، نه گیر 8/10 | numbered: `reporter(job,10)("[8/10] api")` + `job._finish(DONE)`؛ counted (سبک executor): `plan(3)`، `step`×۳، `_finish(DONE)` | `(numbered.done, numbered.total) == (10, 10)`؛ `counted.done == 3` | دو سبک شمارش `jobs.Job`: `at()`-محور `_finish` آخرین پله را خودش پر می‌کند؛ `step()`-محور از قبل شمرده (jobs.py:۷۸/۸۳/۱۶۱) — هر دو باید دقیقاً full تمام شوند. |
| `test_a_failed_job_keeps_the_count_it_reached` (۶۹۸–۷۰۳) | مرحله‌ای که در 4/10 مرد، 4/10 می‌گوید | `report("[4/10] methods")`؛ `job._finish(FAILED, "quota exhausted")` | `(job.done, job.total) == (4, 10)` | گِردکردن به بالا شکست را می‌پوشاند؛ ممنوع. |
| `test_every_message_key_exists_in_every_language` (۷۰۶–۷۱۵) | کلیدِ گم‌شده = KeyError روی نخِ job، در انتهای طولانی‌ترین مرحله | `keys = {lang: set(table) for lang, table in S._MESSAGES.items()}`؛ مقایسهٔ سه‌گانه | `keys["Persian"] == keys["English"] == keys["Arabic"]`؛ برای ۶ state پایدار `isinstance(state, str)` | یکپارچگی جدول پیام‌ها (Persian ۱۲۶، English ۲۰۰، و alias عربی `_MESSAGES["Arabic"] = _MESSAGES["English"]` session.py:۲۷۵) — اگر عربی جدول ترجمهٔ خودش را با کلید کمتر بگیرد، تست می‌گیرد. |

### ۵.۷) گروه ۷ — «هر مرحله، نه فقط همان که گزارش شد» (خطوط ۷۱۸–۸۰۳)

کامنت بلوکی ۷۲۱–۷۲۶: باگ blueprint یک نمونه از خطر عمومی بود — نخِ کاری که از مسیر برنامه‌ریزی‌نشده خارج شود `_settle`ِ بعدش را رد می‌کند و گفتگو روی گوّاره‌ای می‌نشیند که جوابش چیز مرده را از سر نمی‌گیرد. به‌جای اعتماد به شانسِ سه مرحلهٔ دیگر، هر یک اینجا کشته می‌شود و پرسیده می‌شود کاربر را کجا گذاشت.

| نام (خط) | سناریو | گام‌ها | assertهای کلیدی | چه قراردادی قفل می‌شود |
|---|---|---|---|---|
| `test_a_dead_blueprint_lands_on_a_gate_that_resumes` (۷۵۶–۷۶۴) | blueprint استاندارد می‌میرد | `config.data["build_depth"]="standard"`؛ `arrange` = پچ `load_proposal` + `build_blueprint=_boom`؛ `_crash(config, registry, PROPOSAL_REVIEW, "بله", arrange)` | state بازگشتی == `PROPOSAL_REVIEW` | همان قرارداد تست ۵۰۷ به‌صورت استانداردشده با helper `_crash`. |
| `test_a_dead_build_lands_on_a_gate_that_resumes` (۷۶۷–۷۸۰) | executor می‌میرد | کلاس محلی `Dead` با `run()` که raise می‌کند؛ `arrange` = `patch.setattr(S.executor, "Executor", Dead)`؛ `_crash(..., PROGRAM_REVIEW, "بله", ...)` | state بازگشتی == `PROGRAM_REVIEW` | docstring: executor وضعیت هر instruction را می‌نویسد، پس «بله» فقط بقیه را می‌پردازد — `_settle(PROGRAM_REVIEW)` در session.py:۸۹۹–۹۰۷. |
| `test_a_dead_install_lands_on_a_gate_that_resumes` (۷۸۳–۷۸۸) | نصب می‌میرد | `arrange` = `patch.setattr(S.toolchain, "build", _boom)`؛ `_crash(..., BUILT, "بله", ...)` | state بازگشتی == `BUILT` | docstring: نصبِ ناموفق درخت تولیدشده را دست‌نخورده می‌گذارد، پس «بله» مجانی retry می‌کند — session.py:۹۴۲–۹۴۸. |
| `test_a_dead_stage_never_strands_the_conversation` (۷۹۱–۸۰۳) | گزارهٔ عمومی | حلقه روی `{PROPOSAL_REVIEW, BLUEPRINT_REVIEW, PROGRAM_REVIEW, BUILT}`: Session بساز، state بگذار، assert `_matches("بله", _YES)`؛ در انتها assert `S.LIVE not in handled` | هر ۴ state «بله» را حکم می‌خوانند؛ LIVE عضو مجموعهٔ حکم‌پذیر نیست | docstring (۷۹۲–۷۹۷): هر state‌ای که crash باقی می‌گذارد باید در مسیریاب handler داشته باشد — state بدون handler به `_idle` می‌افتد و «بله» آنجا حکم نیست؛ کارِ روی دیسک غیرقابل‌دسترس می‌شود. (⚠ این تست خودش هیچ crashی نمی‌سازد — نقد در بخش ۷.) |

### ۵.۸) گروه ۸ — «blueprint گیرکرده» (خطوط ۸۰۶–۸۸۹)

کامنت بلوکی ۸۰۶–۸۱۰: واحدی که دو بار شکست بخورد نوشته‌off می‌شود ولی `remaining_units` هنوز می‌شماردش؛ پس resume «۱ واحد مانده» گزارش می‌کرد، هیچ کالی نمی‌زد و دوباره همان را گزارش می‌کرد — حلقهٔ دیده‌شده در میدان که فقط با فلگ CLI قابل‌فرار بود و web راهی به آن ندارد.

| نام (خط) | سناریو | گام‌ها | assertهای کلیدی | چه قراردادی قفل می‌شود |
|---|---|---|---|---|
| `test_written_off_units_are_told_apart_from_transient_ones` (۸۱۹–۸۲۶) | قلم‌شده ≠ گذرا | `design = _failed_twice()`؛ `B.mark_failed(design, "classes:C", "429 rate limited", transient=True)`؛ `stuck = B.exhausted_units(design)` | `stuck == {"methods:Post": "not a JSON object"}` | فقط واحدهایِ past-cap گیرکرده‌اند؛ 429 گذراست (blueprint_store.py:۱۲۸–۱۶۱، `transient` در شمارش attempts نمی‌آید). |
| `test_clear_attempts_reopens_only_the_written_off` (۸۲۹–۸۳۶) | پاک‌کردن تلاش‌ها فقط قلم‌شده‌ها را باز می‌کند | `design = _failed_twice()`؛ `B.mark_failed(design, "classes:C", "boom")` (یک تلاش)؛ `B.clear_attempts(design)` | بازگشت `== 1`؛ `attempts_on(design,"methods:Post") == 0` (باز شد)؛ `attempts_on(design,"classes:C") == 1` (دست نخورد) | `clear_attempts` (blueprint_store.py:۱۸۱) انتخابی است — «بله» یعنی تلاشِ سخت‌تر، نه فراموشیِ خطاها. |
| `test_a_stuck_blueprint_names_the_unit_and_retries_next_time` (۸۳۹–۸۷۷) | دو اجرا: اول نام واحد و دلیل؛ دوم `retry_failed` واقعی | پچ کامل: `has_key`، `load_proposal→{"x":1}`، `load_blueprint→design`، `save_blueprint→None`، `remaining_units→1`، `build_blueprint→lambda proposal, **kw: (seen.append(kw.get("retry_failed")) or design)`؛ تابع محلی `resume()` (state=PROPOSAL_REVIEW، «بله»، polling) | اجرای اول: `"methods:Post" in first` و `"not a JSON object" in first`؛ بعد از اجرای دوم: `seen == [False, True]` | جفت‌قرارداد session.py:۶۴۸–۶۷۵ + ۷۷۱–۷۸۱: `blueprint_stuck` ست می‌شود، resume بعدی با `retry_failed=True` می‌رود و پیام `blueprint_stuck` (session.py:۱۴۵) نام و دلیل واحد را می‌آورد (`_describe_stuck` ۱۳۱۴–۱۳۲۵) — وگرنه کاربر به همان حلقه برمی‌گردد. |
| `test_approving_with_a_verb_is_not_read_as_a_revision` (۸۸۰–۸۸۹) | «بله تایید میکنم» سه کلمهٔ موافقت است، نه بازبینی | دو حلقهٔ `_matches` با `_YES` | ۴ عبارت موافقت (`"بله تایید میکنم"`, `"بله لطفا"`, `"yes please"`, `"yes, do it"`) → True؛ ۳ بازبینی (`"بله ولی رنگش رو عوض کن"`, `"کامپایل کن"`, `"اسمش رو عوض کن"`) → False | دقتِ واژگانی `_matches` (session.py:۷۵–۹۱): موافقتِ چندکلمه‌ای به FILLER (gates_vocabulary.py:94–105: `میکنم`، `لطفا`، `do`، `it`) تکیه دارد؛ «بله» در ابتدای بازبینی باز هم بازبینی است — در غیر این صورت بازنویسیِ ۴ دقیقه‌ای پروپوزال و ماندن روی همان گوّاره. |

### ۵.۹) گروه ۹ — «T7.11 — بهداشت session» (خطوط ۸۹۲–۹۶۴)

| نام (خط) | سناریو | گام‌ها | assertهای کلیدی | چه قراردادی قفل می‌شود |
|---|---|---|---|---|
| `test_a_no_at_the_install_gate_archives_instead_of_claiming_live` (۸۹۶–۹۰۳) | LIVE یعنی سایتی در حال سرویس است؛ «نه» پروژه را بسته بود | `chat("نه", state=S.BUILT)` | `sess.data["state"] == S.ARCHIVED`؛ `!= S.LIVE` | docstring: state باید «بسته» را بگوید نه «live» — `_review_built` (session.py:۴۷۹–۵۰۳، `ARCHIVED` در ۵۰۳). |
| `test_an_archived_session_still_takes_a_new_project` (۹۰۶–۹۱۶) | archived به idle می‌رود: توصیفِ پروژهٔ جدید اینجا کار می‌کند | Session با `state=ARCHIVED`؛ `handle("میخوام یه فروشگاه آنلاین برای لوازم هنری بسازم")` | `out["response"] in REFUSED` | docstring+کامنت (۹۰۷–۹۱۰): بدون کلید، `_idle` بریف را می‌پذیرد و `_begin` روی کلید امتناع می‌کند — همین امتناع ثابت می‌کند state archived به طبقه‌بند رسید (router ARCHIVED→`_idle` در session.py:۴۱۰). |
| `test_revision_notes_cannot_grow_without_bound` (۹۱۹–۹۳۱) | تاریخچهٔ بازبینی بی‌کران نباشد | `FakeConfig(config.base_dir, key="k")` (تنها کلیددار)؛ state=PROPOSAL_REVIEW؛ `description="base"`؛ ۱۵ بار `handle(f"تغییر شمارهٔ {index}: " + "ظ"*300)` | `len(sess.data["notes"]) <= S._MAX_NOTES` (۱۰)؛ `len(sess.data["description"]) <= S._MAX_DESCRIPTION_CHARS` (۴۰۰۰) | هر بازبینی در `description` می‌رفت که پرامپت‌های بعدی تزریقش می‌کنند (session.py:۱۲۴۱–۱۲۵۹): ترنسکریپت بی‌کران هر کالِ آینده را طلبکار می‌کرد. (⚠ ریسک flaky ظریف در بخش ۷.) |
| `test_the_proposal_summary_shows_what_the_user_is_confirming` (۹۳۴–۹۶۴) | خلاصهٔ پروپوزال باید سند را توصیف کند | فیکسچر proposal با `one_liner`، ۵ `core_features`، ۴ item (۲ ناموفق) و `audit`؛ `S._describe_proposal(proposal)` | `"A portfolio for selected projects." in summary`؛ `"gallery" and "contact form" in summary`؛ `"admin panel" not in summary` (چهار ویژگی، نه dump)؛ `"2/4 answers failed the quality gates" in summary`؛ `"core_goal" not in summary` | docstring (۹۳۵–۹۳۷): کلید مردهٔ `core_goal` خوانده می‌شد و `one_liner`/features/تعداد گوّاره‌های ردشده هرگز — قرارداد `_describe_proposal` (session.py:۱۲۷۰–۱۲۹۲): `one_liner[:200]`، حداکثر ۴ ویژگی (۱۲۷۹)، شمارش `sufficient is False` از `proposal_engine.iter_items` (۱۲۸۱–۱۲۸۶). |

## ۶) پوشش ترتیبی فایل

| خطوط | چه چیزی هست | چرا لازم است |
|---|---|---|
| ۱–۱۷ | docstring ماژول: «گفتگو به‌مثابه ماشین حالت»، تاریخچهٔ جایگزینی test_classify.py، قرارداد صفر-کال | سندِ نیت؛ کلید فهم این‌که چرا assertها روی status/state اند نه روی متن طبقه‌بند. |
| ۱۸–۲۴ | importهای `threading`, `time`, `pytest`, `intake`, `jobs`, `projects`, `session as S` | تمام ابزار تست؛ بدون آن‌ها نه نخ واقعی نه patch درز ممکن است. |
| ۲۷–۳۱ | کلاس `FakeConfig` | بدلِ حداقلی Config با کلید خالی — موتورِ «امتناع به‌جای خرج‌کردن». |
| ۳۴–۳۷ | fixture `config` | هر تست tmp_path خودش را دارد؛ ایزوله‌سازی دیسک. |
| ۴۰–۴۳ | fixture `registry` | رجیستری خصوصی — تست هیچ job دیگری را نمی‌بیند. |
| ۴۶–۵۳ | fixture `chat` | ارسال یک‌خطی پیام با امکان تزریق state؛ سکوی همهٔ تست‌های گفتگو. |
| ۵۶–۵۸ | `NO_KEY`/`NO_KEY_EN`/`REFUSED` | سنجش هویتِ متن امتناع در دو زبان. |
| ۶۱–۷۲ | سرگروه idle + `test_a_greeting_is_answered_and_builds_nothing` | پایین‌ترین قرارداد: سلام = CHAT بدون job. |
| ۷۵–۸۸ | `test_asking_what_lazarus_is_never_builds_a_website` | باگ تیتری دمو؛ دستهٔ about در intake + مسیر web آن. |
| ۹۱–۱۰۹ | filler + تشدید نردبان | پرکننده نورت می‌شود؛ چهار نوبت مبهم = چهار پاسخ متفاوت. |
| ۱۱۲–۱۲۶ | درخواست واقعی → گوّارهٔ پروپوزال | امتناعِ no_key نشانهٔ رسیدن به `_begin`؛ «سایت میخوام» کوتاه عمداً هست. |
| ۱۲۹–۱۴۹ | `REPORTED` + تست پیام گزارش‌شده | فیکسچر باگ «وب لاگ» با فاصله → signal. |
| ۱۵۲–۱۷۰ | بریفِ ناشناخته برای واژگان | مسیر `unclear`-اما-جودی با `local_readiness`/«partial». |
| ۱۷۳–۱۸۷ | سقف دو-دورِ پرسش | آینهٔ MAX_CLARIFY_ROUNDS: دور سوم ساختن است. |
| ۱۹۰–۲۱۸ | گارد nudge + پایان‌بندهای کلامی + صفر-هزینه | زیر READY_SCORE فقط nudge؛ نه job نه پوشهٔ projects قبل از کلید. |
| ۲۲۱–۲۵۰ | سرگروه گوّاره‌ها + تست‌های واژگان YES/NO و حکم+دستور | یک واژگان حکم برای همهٔ گوّاره‌ها؛ تطبیق کل-پیام. |
| ۲۵۳–۳۲۳ | همان-کلمه-معنای-دیگر، بازبینی/برگشت در سه گوّاره، گفتگو بعد از build | قراردادهای `_review_proposal/_review_blueprint/_review_program/built`. |
| ۳۲۶–۳۶۱ | قفل busy و stop | busy هم قنداق هم قفلِ تنها-نویسنده؛ stop پرچم است. |
| ۳۶۴–۳۸۷ | زبان پاسخ + ok حواس‌پرت | زبان فقط با پیام substantive ست می‌شود. |
| ۳۹۰–۴۲۵ | session بدون پروژه، ماندگاری state، فقط-state-باثبات | blank بدون دیسک؛ گوّاره روی دیسک؛ وضعیت‌های گذرا به فایل session راه ندارند. |
| ۴۲۸–۴۸۹ | کامنت باگ گزارش‌شده + `_blueprint_ready` + `_units` + `_WHOLE` | زیرساخت تست مسیرهای خروج از `build_blueprint` (raise/ناقص/کامل). |
| ۴۹۲–۵۳۹ | چهار تستBlueprint-finish | گوّارهٔ بعدی با کارِ کامل؛ resume با مرگ؛ ردِ نیم‌بنا با پیامِ «۲ باقی مانده». |
| ۵۴۲–۶۱۳ | شمارندهٔ مرحله (۳ تست) | `_stage_reporter`: total فوری، خط بی‌شماره فقط لاگ، high-water، یادداشت عقب‌مانده، برچسب فارسی. |
| ۶۰۲–۶۴۵ *(هم‌پوشان با پارهٔ قبل — dispatch quick)* | `test_quick_depth_dispatches_the_one_call_blueprint` | فقط `quick_blueprint` صدا زده می‌شود؛ پیام «یک کال». |
| ۶۴۸–۷۱۵ | degrade شفاف، پایانِ دقیقاً-پر (دو سبک)، شمارشِ شکست، یکپارچگی زبان‌ها | quick-degraded گوّاره را باز می‌کند؛ `_finish` دو قرارداد؛ `_MESSAGES` سه‌زبانه. |
| ۷۱۸–۸۰۳ | helper `_crash`/`_boom` + مرگ ۴ مرحله + گزارهٔ عمومی | هر مرحله‌ای که بمیرد روی گوّارهٔ قابل-resume می‌نشیند. |
| ۸۰۶–۸۳۶ | کامنت stuck + `_failed_twice` + تفکیک قلم‌شده/گذرا + انتخابی‌بودن clear_attempts | لایهٔ blueprint_store پشت رفتار resume. |
| ۸۳۹–۸۸۹ | نام‌بردن واحد گیرکرده + retry_failed و موافقتِ فعلی | حلقهٔ بی‌فرارِ میدان بسته می‌شود؛ «بله تایید میکنم» بازبینی خوانده نمی‌شود. |
| ۸۹۲–۹۳۱ | T7.11: ARCHIVED به‌جای LIVE، پروژهٔ جدید بعد از archive، سقف notes/description | صداقتِ state و بهداشتِ پرامپت. |
| ۹۳۴–۹۶۴ | قرارداد `_describe_proposal` | خلاصه‌ای که کاربر تأیید می‌کند واقعاً سند را توصیف کند (one_liner، ۴ ویژگی، شمار گوّاره‌های ردشده، بدون کلید مرده). |

## ۷) بازبینی سخت‌گیرانه

1. **خط ۷۹۱–۸۰۳ — تستِ «گزارهٔ عمومی» عملاً هیچ crashی نمی‌سازد.** `test_a_dead_stage_never_strands_the_conversation` فقط عضویت مجموعه را چک می‌کند و `_matches("بله", _YES)` را می‌سنجد؛ نه جدول route (session.py:۴۰۳–۴۱۱) بازرسی می‌شود و نه `handle` صدا زده می‌شود. قراردادی که docstring اعلام می‌کند («هر state باید handler داشته باشد») با این assert قفل نمی‌شود؛ اگر state پنجمی به dict اضافه شود و handler نداشته باشد، سبز می‌ماند. (سه تست crashِ ۷۵۶–۷۸۸ واقعی‌اند؛ این یکی تشریفاتی/sanity-گونه است.)
2. **خط ۴۱۳–۴۲۵ — نامِ تست از عملکردش جلوتر است.** `test_only_stable_states_are_written_to_disk` فقط state پیش‌فرض (`IDLE`) را ذخیره و assert می‌کند؛ هیچ مکانیزم فیلتری در `save()` (session.py:۳۱۸–۳۲۲) وجود ندارد و state گذرایی مثل `LIVE_EDITING` اگر روی data باشد همان‌طور نوشته می‌شود (شفایش فقط در `handle`:۳۹۲–۳۹۶ انجام می‌شود). تستِ واقعیِ «گذراها ذخیره نمی‌شوند» وجود ندارد — تست فعلی پاس می‌شود حتی اگر فردا `save()` هر stateی را بنویسد.
3. **خط ۹۱۹–۹۳۱ — تنها تست کلیددار، ریسک race ظریف دارد.** با `key="k"` هر `handle` مسیر revision → `_run_proposal` → `_launch` را می‌رود و job واقعی به `http://stub/v1/` می‌زند. اگر اتصال فوری رد شود (حالت عادی)، هر ۱۵ نوبت note را اضافه می‌کنند و trim واقعی (`_MAX_NOTES=10`، `_MAX_DESCRIPTION_CHARS=4000`) آزموده می‌شود؛ اما اگر نخ job هنوز RUNNING باشد، نوبت‌های بعدی `WORKING/busy` می‌گیرند و هیچ noteی append نمی‌شود — assertهای `<=` هر دو حالت را سبز می‌گذارند، یعنی مسیر trim گاهی اصلاً اجرا نمی‌شود و قابلیت تشخیص تست نوسان دارد. (شکستِ تست فقط وقتی است که هر ۱۵ note اضافه شوند **و** کرانه‌ها حذف شده باشند.)
4. **خط ۷۰۶–۷۱۵ — حلقهٔ دوم تقریباً بی‌اثر است.** `assert isinstance(state, str)` برای ثابت‌هایی که خودشان literal رشته‌اند هیچ گارد واقعی نمی‌سازد؛ به نظر می‌رسد قصد بررسیِ «این stateها کلید/جدول مربوط خود را دارند» بوده. ارزش تست فقط در مقایسهٔ سه‌گانهٔ کلیدهای `_MESSAGES` است (که به لطف alias عربی در session.py:۲۷۵ امروز همان شیء است).
5. **خط ۵۳۹ — assert `"2" in response` نرم است.** هر عددِ «۲» دیگری در متن پیام (`blueprint_partial`، خط ۱۳۸) هم سبز می‌کند؛ قفلِ «به کاربر گفته می‌شود چقدر مانده» دقیق نیست.
6. **خط ۵۶ و ۳۰۱ — دسترسی مستقیم به خصوصی‌های session (`S._MESSAGES`، `S._matches`، `S._YES/_NO`، `S._stage_reporter`، `S._MAX_NOTES`، `S._describe_proposal`، زیرماژول‌های `S.lib/S.proposal_engine/S.blueprint_engine/S.executor/S.toolchain`).** این انتخاب آگاهانهٔ white-box است (پچ روی همان درزی که session صدا می‌زند)، اما بازآرایی نام‌ها در session.py این فایل را به‌صورت خطای collection می‌شکند — بدهی نگهداری پذیرفته‌شده.
7. **خط ۴۸۹ — `_WHOLE` در زمان import با موتور واقعی محاسبه می‌شود.** اگر `remaining_units` روی ساختار-خالی raise کند یا برنامهٔ موتور تغییر کند، کل فایل در collection یا در `test_the_fixtures_agree_with_the_engine` می‌شکند. این همان «تغییر برنامه = تغییر تست» است، اما یعنی هیچ حالتِ مستقل-از-موتور برای این گروه وجود ندارد.
8. **خط ۳۳۷/۳۴۹ — نخ‌های واقعی با `gate.wait(5)`.** اگر به هر دلیلی `finally: gate.set()` اجرا نشود (کرشِ سخت بین try و finally، عملاً غیرممکن در pytest اما در بازآرایی‌ها ممکن)، ۵ ثانیه در هر تست هدر می‌رود؛ حلقه‌های polling (۴۶۲–۴۶۷، ۶۳۶–۶۳۹، ۸۶۶–۸۶۹) هم سقف ۵ ثانیه‌ای دارند — روی CIِ شلوغ ریسک flaky مرزی.
9. **خط ۱۰۶–۱۰۹ — قرارداد نردبان به‌طور ضمنی.** `len(set(replies)) == 4` طول ≥۴ و تمایز `_LADDER` (gates_vocabulary.py) را می‌قفل‌د، اما اگر نردبان ۵ پله شود تست همچنان سبز است (۴ نوبت = ۴ پاسخ اول)؛ کرانِ بالا عمداً شل است.
10. TODO/کد مرده/ریسک امنیتی: **یافت نشد** — فایل تست است و مسیر شبکه‌ای واقعی باز نمی‌کند؛ نزدیک‌ترین چیز، socket-attempt به `http://stub/v1/` در بند ۳ است که هرگز به API واقعی نمی‌رسد.

## ۸) اتصال‌ها

**چه کسانی این فایل را ارجاع می‌کنند** (Grep در src/ و tests/ و CI):
- `tests/test_fastmode_fc.py:591` — فقط ارجاع متنی در docstring: «Runs the work function inline, the way `tests/test_session.py` does.» (الگوبرداری سبکی، نه import).
- هیچ فایلی در `src/` این فایل را import یا فراخوانی نمی‌کند (تست‌ها ورودی مصرف‌کننده ندارند).
- `.github/workflows/ci.yml:24` — `pytest -q` هر دو فایل را در گیتِ CI اجرا می‌کند (step «Run test suite»).

**این فایل چه چیزهایی را مصرف می‌کند:**
- `src/lazarus/modules/session.py` — سوژهٔ اصلی: `Session` (۲۹۹)، `handle` (۳۷۸)، `stop` (۱۰۶۴)، `_matches` (۷۵)، stateها (۳۹–۵۴)، `CHAT/WORKING/ERROR` (۵۷–۵۹)، `_MESSAGES` (۱۲۵، alias عربی ۲۷۵)، `_stage_reporter` (۱۱۹۳)، `_STAGE_LABELS_FA` (۱۱۵۴)، `_MAX_NOTES/_MAX_DESCRIPTION_CHARS` (۱۲۴۵–۱۲۴۶)، `_append_revision` (۱۲۴۹)، `_describe_proposal` (۱۲۷۰)، `_ready` (۳۶۹)، `_review_proposal` (۶۲۱)، `_run_blueprint` (۶۴۲)، `_review_blueprint` (۷۹۴)، `_review_program` (۸۴۰)، `_review_built` (۴۷۹)، `_start_build` (۸۸۷)، `_start_install` (۹۲۷)، `_launch` (۱۰۴۲)، `_settle` (۳۲۴)، `save/_read` (۳۰۷–۳۲۲).
- `src/lazarus/modules/jobs.py` — `Registry` (۱۸۰)، `Registry.start/get/active` (۲۵۰/۲۱۸/۲۴۱)، `Job` (۴۹) با `plan/step/snapshot/_finish/stopping` (۷۸/۸۳/۱۳۷/۱۶۱/۱۳۱)، `RUNNING/DONE/FAILED` (۴۳–۴۵).
- `src/lazarus/modules/projects.py` — `get` (۱۷۵)، `set_current` (۱۹۰)، `read_json` (۲۳۰)، `Project.session_path` (۸۰).
- `src/lazarus/engine/intake.py` — `screen_message` (۲۵۴)، `local_readiness` (۳۰۴)، `READY_SCORE` (۴۴)، `USELESS_KINDS` (۵۰)، `canned` (re-export از `gates_vocabulary.canned` در ۲۹۸).
- `src/lazarus/engine/gates_vocabulary.py` — غیرمستقیم: `YES/NO/FILLER` (۶۵–۱۰۵) پشت `_matches` و نردبان `_LADDER`.
- `src/lazarus/engine/blueprint_engine.py` + `blueprint_store.py` — غیرمستقیم: `remaining_units` (۱۳۵)، `build_blueprint` (۱۶۸)، `quick_blueprint` (۴۵۸)، `mark_failed` (store:۱۲۸)، `attempts_on` (store:۱۴۸)، `exhausted_units` (store:۱۶۱)، `clear_attempts` (store:۱۸۱)، `MAX_UNIT_ATTEMPTS=2` (store:۳۷).
- `src/lazarus/modules/executor.py` / `toolchain.py` / `proposal_engine.py` / `lib.py` — فقط به‌عنوان درز patch: `executor.Executor` (۳۹۴)، `toolchain.build` (۶۲۷)، `proposal_engine.load_proposal`، `lib.has_key`.
