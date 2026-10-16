# مستند کامل فایل `tests/test_executor.py`

> تولیدشده در بازبینی عمیق ۴-عاملی LAZARUS · commit 00c699e · tag v5.13.3 · 2026-10-16

## ۱) شناسنامه

| ویژگی | مقدار |
|---|---|
| مسیر | `tests/test_executor.py` |
| تعداد خطوط واقعی | ۳۶۵ خط (`wc -l`) |
| حجم | ۱۴٬۷۰۰ بایت (`stat -c %s`) |
| نوع فایل | Python — ماژول تست یکپارچه pytest |
| جایگاه در پکیج | زیردرخت `tests/`، جفت‌سند اجرایی ماژول `src/lazarus/modules/executor.py` |
| نقش یک‌خطی | اثبات این‌که «برنامهٔ کامپایل‌شده» به یک پروژهٔ واقعی روی دیسک بدل می‌شود: اجرای کامل تمام می‌شود، اجرای ازسرگرفته فقط بقیه را می‌پردازد، و checkpoint اجازه نمی‌دهد ساخت روی حفره بایستد — همه با مدل استاب و **صفر کال API**. |

آمار تست‌ها (شمارش دقیق از کد):
- **۱۷ تابع تست** بدون parametrize → ۱۷ کیس اجرایی، در ۴ گروه (اجرای کامل ۶ / resume ۲ / شکست ۷ / خودِ برنامه و شکل پرامپت ۲).
- ۳ fixture (`project`، `program`، `blueprint` — دومی‌ها روی fixture سراسری `reference` از conftest سوارند)، ۱ تابع کمکی `run`، ۱ کلاس کمکی `FakeConfig` و ۲ کلاس استاب مشتق‌شده (`_DeafAuditor`، `_Recording`).

## ۲) جایگاه در معماری

این فایل مستقیم‌ترین مشتری رفتاریِ `src/lazarus/modules/executor.py` است — حلقه‌ای که پس از تأیید کاربر پشت گوّارهٔ `program_review` توسط `session._start_build` (session.py:۸۸۷–۹۲۵) روی نخ job اجرا می‌شود و دستورالعمل‌های برنامهٔ کامپایل‌شده را یکی‌یکی با `ask` به فایل واقعی در `project.src` بدل می‌کند. سرشتر (خطوط ۱–۱۲) جایگزینی را اعلام می‌کند: `test_pipeline.py` قدیمی سه فایل استاتیک را stage و rollback می‌کرد؛ واحد کار حالا «یک برنامهٔ کامل» است — ۸۴ دستورالعمل و ده‌ها فایل — پس آنچه باید اثبات شود سه چیز است: اجرای کامل، هزینهٔ resume = فقط باقی‌مانده، و توقفِ checkpoint روی حفره. ترفند آفلاین‌بودن در `conftest.StubModel` است (conftest.py:۷۸–۱۰۴): استاب فایل را از `test.assertions` خودِ همان دستورالعمل می‌سازد، پس چکِ executor و فایلِ بازگشتی از یک منبع می‌آیند و کل مسیر build بدون یک کال API تا `complete` می‌رود. تست‌ها عمداً از **برنامهٔ واقعی مرجع** استفاده می‌کنند (`reference` fixture در conftest.py:۱۰۷–۱۱۸: `reference_rom.blueprint()` کامپایل‌شده با `compiler_engine.compile_blueprint` واقعی، یک‌بار per-session و deep-copy per-test) تا هم شکل خروجی کامپایلر و هم رفتار executor هم‌زمان قفل شود.

## ۳) وابستگی‌ها

| واردشده | از کجا | دقیقاً برای چه |
|---|---|---|
| `copy` | stdlib | `copy.deepcopy(reference[1])` در fixture `program` (خط ۴۰) — چون executor `status` و `todo` را **درون** برنامه‌ای که گرفته می‌نویسد، هر تست کپی خصوصی می‌خواهد. |
| `json` | stdlib | `json.loads(package.json)` در خط ۹۶ — اثبات این‌که package.json نه فقط بایت، بلکه JSON قابل‌پارس است. |
| `pytest` | pytest | `@pytest.fixture` (۳۲، ۳۷، ۴۳) و `pytest.raises` (۳۱۶، ۳۲۲). |
| `StubModel, file_for` | `conftest` (tests/conftest.py:۷۸، :۴۳) | مدل استاب شمارندهٔ کال + سازندهٔ فایلِ معقول برای target دلخواه؛ تنها فایلی که مستقیماً از conftest import می‌کند (کارگروه PM-B6 همین را «تنها مصرف‌کنندهٔ conftest» ثبت کرده). |
| `compiler_engine` | `lazarus.engine` (خط ۱۹) | ⚠ **import مرده** — هیچ ارجاعی به آن در بدنهٔ فایل نیست؛ کامپایل برنامهٔ مرجع در fixture `reference` داخل خود conftest انجام می‌شود (conftest.py:۱۱۶–۱۱۸). |
| `executor` | `lazarus.modules` (src/lazarus/modules/executor.py) | `Executor` (۵۱، ۱۴۹، ۲۹۱، ۲۹۸، ۳۰۵، ۳۱۷، ۳۲۳، ۳۵۶)، `executor.DONE` (۱۱۶، ۱۲۵–۱۲۶، ۱۹۱)، `executor.FLAWED` (۲۹۴)، `executor.MAX_ATTEMPTS` (۳۰۱)، `executor.ExecutionError` (۳۱۶، ۳۲۲)، `executor._target_of` (۳۵۱). |
| `projects` | `lazarus.modules` (src/lazarus/modules/projects.py) | `projects.get(...)` + `.activate()` در fixture `project` (خط ۳۴)، `projects.read_json(project.program_path)` (خط ۱۲۴). |

وابستگی غیرمستقیم مهم: `StubModel`/`_DeafAuditor` روی متن پرامپت‌های `src/lazarus/engine/assembler.py` قفل‌اند — `"You write that one file: {target}"` (assembler.py:۹۵۷، regex conftest.py:۲۳) و `"You produce no file"` (assembler.py:۹۴۱، رشتهٔ conftest.py:۹۶ و `_DeafAuditor` خط ۲۷۳).

## ۴) ثابت‌ها و متغیرهای سطح ماژول

| نام | نوع | مقدار/پیش‌فرض | نقش و اثر |
|---|---|---|---|
| — | — | — | **هیچ ثابت یا متغیر سطح ماژولی وجود ندارد**؛ فایل فقط importها، کلاس‌ها، fixtureها، helper `run` و ۱۷ تابع تست دارد. عدد‌های جادویی (۸۴/۰/۰، ۶۱، ۷۸، ۸، ۱۲، ۷۵) به‌جای ثابت، داخل assertهای خودِ تست‌ها لخت نوشته شده‌اند (بخش ۷، بند ۲). |

## ۵) کلاس‌ها و توابع

### ۵.۰) کلاس‌ها، fixtureها و helper (پیش‌نیاز همهٔ تست‌ها)

**کلاس `FakeConfig` — خط ۲۳–۲۹**
- امضا: `FakeConfig(base)`. docstring: «به‌اندازهٔ `core.config.Config` که `projects` لازم دارد: یک base و یک output.»
- گام‌ها: `base_dir = base`؛ `output_dir = base/"output"`؛ `data = {"api": {"url": "http://stub/v1/", "key": "k", "model": "m"}}` — برخلاف نسخهٔ test_session.py (خط ۲۷–۳۱ آن فایل) کلید **پر** است چون executor اصلاً `_ready` ندارد و استاب جای `ask` تزریق می‌شود.
- عوارض: هیچ IO؛ فقط attribute.

**fixture `project(tmp_path)` — خط ۳۲–۳۴**
- `return projects.get(FakeConfig(tmp_path), "reference shop").activate()` — پروژهٔ واقعی زیر `tmp_path` با پوشه‌سازی کامل (`activate` در projects.py:141). `project.src` (projects.py:75) همان جایی است که executor می‌نویسد.

**fixture `program(reference)` — خط ۳۷–۴۰**
- `copy.deepcopy(reference[1])` — docstring: «کپی خصوصی: executor وضعیت `status` را درون همان برنامه‌ای می‌نویسد که گرفته.» `reference[1]` = برنامهٔ کامپایل‌شدهٔ مرجع.

**fixture `blueprint(reference)` — خط ۴۳–۴۵**
- `return reference[0]` — blueprint خام مرجع (فقط برای پاس‌دادن به سازندهٔ Executor).

**تابع `run(project, blueprint, program, answers=None, **kw) -> tuple[Executor, StubModel, dict]` — خط ۴۸–۵۲**
- گام‌ها: `model = StubModel(program, answers)`؛ `ex = executor.Executor(project, ask=model, blueprint=blueprint, program=program, **kw)`؛ `return ex, model, ex.run()`.
- قفل ضمنی: امضای سازندهٔ Executor (`project, *, ask=..., blueprint=..., program=...` — executor.py:۴۰۳–۴۰۴) و این‌که `run()` خلاصهٔ دیکشنری برمی‌گرداند نه raise.

---

### ۵.۱) گروه ۱ — «اجرای کامل» (خطوط ۵۵–۱۲۶)

| نام (خط) | سناریو | گام‌ها | assertهای کلیدی | چه قراردادی قفل می‌شود |
|---|---|---|---|---|
| `test_the_whole_program_builds` (۵۷–۶۵) | کل برنامهٔ مرجع با استاب ساخته می‌شود | `run(project, blueprint, program)` | `report["complete"] is True`؛ `report["halted"] == ""`؛ `(done, failed, pending) == (84, 0, 0)`؛ `len(report["files"]) == 61`؛ `model.calls == 78` | قفلِ سه‌گانهٔ شکل خروجی کامپایلر و executor: ۸۴ دستورالعمل، ۶ تای CHECKPOINT که کالی نمی‌خرند (۸۴−۶=۷۸)، ۶۱ فایل؛ `report` در executor.py:۸۱۷–۸۳۶. |
| `test_the_generated_project_gets_its_own_tests` (۶۸–۸۵) | پروژهٔ تولیدشده خودِ تست هم دارد | `run(...)`؛ glob `project.src/"backend"/"tests"/"test_*.py"`؛ خواندن test_smoke.py | `"test_smoke.py" in tests`؛ `len(tests) >= 2` («هیچ تست per-module نوشته نشد»)؛ `"create_app" in smoke` و `"def test_" in smoke` | docstring (۶۹–۷۶): لازاروس صدها تست دارد و زمانی پروژه‌ای بی‌تست تحویل می‌داد؛ «یک smoke + یکی به‌ازای هر route module، کف است نه هدف.» |
| `test_the_files_are_really_on_disk` (۸۸–۹۷) | فایل‌ها واقعاً روی دیسک‌اند | `run(...)`؛ بررسی سه path و پارس package.json | `backend/app.py`، `frontend/src/main.jsx`، `backend/migrations/001_create_accounts.sql` فایل‌اند؛ `json.loads(package.json)` موفق و `"react" in package` | خروجی روی دیسک واقعی است نه فقط در `artifacts` حافظه؛ «package.json باید به‌صورت JSON قابل‌پارس زنده بماند، نه فقط بایت.» |
| `test_assertions_are_satisfied_so_nothing_is_flawed` (۱۰۰–۱۰۹) | چون استاب از خود assertions می‌سازد، هیچ چیز flawed نمی‌ماند | `run(...)` | `report["flawed"] == 0`؛ `report["todo"] == []` | docstring (۱۰۲–۱۰۶): اگر flawed بالاتر از صفر برود یعنی executor چیزی را چک کرده که کامپایلر نخواسته — رانش بین دو سر؛ fail باید برود. |
| `test_audits_are_recorded_not_written` (۱۱۲–۱۱۹) | VERIFYها ممیزی می‌شوند، فایل تولید نمی‌کنند | `run(...)`؛ شمارش `model.audits`؛ فیلتر `op == "VERIFY"` از program؛ فیلتر todo با `t.get("check")` | `model.audits == 8`؛ همهٔ VERIFYها `status == executor.DONE`؛ همهٔ todoهایِ دارای check `status == "clear"` | docstring تک‌خطی ۱۱۷: «ممیزی تمیز todo خودش را می‌بندد»؛ ۸ = تعداد VERIFYهای برنامهٔ مرجع؛ مسیر audit = پرامپت «You produce no file» (assembler.py:۹۴۱، conftest.py:۹۶–۹۸). |
| `test_status_is_saved_to_disk_as_it_goes` (۱۲۲–۱۲۶) | وضعیت هم‌زمان با پیشرفت روی دیسک ذخیره می‌شود | `run(...)`؛ `projects.read_json(project.program_path)` | `stored["instructions"][0]["status"] == executor.DONE`؛ همهٔ instructions روی دیسک `DONE` | مبنای کل قرارداد resume: `_save()` (executor.py:۴۲۶–۴۲۷) در حین اجرا؛ بدون آن «بله» بعد از توقف از صفر می‌خرید. |

### ۵.۲) گروه ۲ — «resume» (خطوط ۱۲۹–۱۵۳)

| نام (خط) | سناریو | گام‌ها | assertهای کلیدی | چه قراردادی قفل می‌شود |
|---|---|---|---|---|
| `test_a_resumed_run_only_pays_for_what_is_left` (۱۳۱–۱۳۷) | اجرای دومِ برنامهٔ تمام‌شده مجانی است | `run` اول → `first.calls == 78`؛ `run` دوم همان program (همه DONE) | `second.calls == 0` («برنامهٔ تمام‌شده از صفر rebuild شد»)؛ `report["complete"] is True` | گوّارهٔ PROGRAM_REVIEW پس از توقف/تکمیل، «بله» را فقط به اندازهٔ باقی‌مانده خرج می‌کند (session.py:۸۹۹–۹۰۲ به همین قرارداد تکیه دارد). |
| `test_resume_reloads_artifacts_from_disk` (۱۴۰–۱۵۳) | executor resume شده فروشگاه artifact خالی می‌گیرد و باید از دیسک بخواند | `run` اول؛ `ex = Executor(project, ask=StubModel(program), ...)` (بدون run)؛ assert؛ `ex.run()` | قبل از run: `ex.artifacts == {}`؛ بعد از run: `ex.artifacts["fs:backend/app.py"].startswith("# backend/app.py")` | docstring (۱۴۱–۱۴۶): اگر فایل‌های run قبلی خوانده نشوند، assembler به مدلِ دستورالعمل‌های باقی‌مانده «declaration مشتق‌شده برای فایلی که هست» می‌دهد و بقیهٔ برنامه بر stubِ پروژهٔ خودش ساخته می‌شود؛ `_reload_artifacts` (executor.py:۴۵۸–۴۶۸) درون run اجرا می‌شود و assert اول دقیقاً همین را از init جدا می‌کند. |

### ۵.۳) گروه ۳ — «شکست» (خطوط ۱۵۶–۳۱۰)

| نام (خط) | سناریو | گام‌ها | assertهای کلیدی | چه قراردادی قفل می‌شود |
|---|---|---|---|---|
| `test_a_refusal_halts_at_its_checkpoint_but_keeps_the_good_files` (۱۵۸–۱۷۷) | امتناعِ مدل در بخش data توسط checkpoint همان بخش گرفته می‌شود | `run(..., answers={"backend/models/post.py": "I cannot help."})` | `report["halted"]` حقیقت دارد؛ `"data.model.Post" in halted`؛ `report["failed"] == 2` (دستورالعمل + checkpointی که گرفت)؛ `backend/app.py` و `models/account.py` روی دیسک‌اند؛ `models/post.py` وجود ندارد | docstring (۱۶۰–۱۶۷): همهٔ پایین‌دستی `Post` را import می‌کنند و checkpoint نقطه‌ای است که ساخت روی حفره ادامه نمی‌دهد؛ «فایل‌های درستِ قبل از امتناع سر جایشان می‌مانند.» |
| `test_resuming_after_a_halt_only_pays_for_what_the_halt_left` (۱۸۰–۱۹۶) | بعد از halt، resume فقط به‌اندازهٔ باقی‌مانده می‌پردازد | `run` با امتناعِ post.py؛ شمارش `owed` (غیر-CHECKPOINTهایی که status != DONE)؛ `run` دوم | `0 < owed < 75` («halt یا هیچ باقی نگذاشت یا هیچی نکرد»)؛ `second.calls == owed`؛ `report["complete"] is True` | docstring (۱۸۱–۱۸۶): «نقطهٔ نوشتن status به‌ازای هر دستورالعمل»؛ بله-دوباره = باقی‌مانده و بس. |
| `test_a_failed_file_stops_the_build_at_its_checkpoint` (۱۹۹–۲۱۶) | مرگ فایلِ نخست در checkpoint بوت‌استرپ می‌ایستد | `run(..., answers={"backend/app.py": "I cannot help."})` | `halted` شامل `"bootstrap"` و `"bootstrap.backend.app"`؛ `report["pending"] > 60` («ساخت از checkpoint گذشت»)؛ `model.calls == 12` | docstring (۲۰۰–۲۰۸): «دوازده کال نه یازده: پاسخ مرگبار یک‌بار retry می‌شود — تنها چیزی که می‌ارزد دومی خرج شود» (`MAX_ATTEMPTS=2` executor.py:۶۷)؛ یازده دستورالعمل تا checkpoint بوت‌استرپ + یک retry. |
| `test_a_retried_file_is_kept_when_the_second_reply_is_better` (۲۱۹–۲۳۲) | پاسخ دومِ تمیز جایگزین پاسخ اولِ ناقص می‌شود | `replies = [thin_reply, file_for(target, wanted)]`؛ `answers={target: lambda n: replies[min(n, 2) - 1]}` (n یک‌مبنا از conftest.py:۱۰۳) | `report["flawed"] == 0`؛ `model.calls == 79` («retry تلاش نشد»)؛ فایل روی دیسک `"def create_app" دارد` | `_severity` (executor.py:۳۷۶–۳۸۷) پاسخ بهتر را برمی‌دارد؛ ۷۸+۱ = یک retry موفق به‌ازای کل build. |
| `test_a_worse_retry_does_not_overwrite_a_near_miss` (۲۳۵–۲۵۱) | retryِ خالی‌برگشته فایلِ «کمی نقص‌دار» را پاک نمی‌کند | `thin` = فایل استابِ بی‌assertion؛ `answers={target: lambda n: thin if n == 1 else ""}` | `report["failed"] == 0` («retryِ خالی فایلِ قابل‌استفاده را جایگزین کرد»)؛ فایل روی دیسک با `"# backend/app.py"` شروع می‌شود؛ `report["flawed"] == 1`؛ `any(t["check"] == "bootstrap.backend.app" for t in report["todo"])` | docstring (۲۳۶–۲۴۰): نگه‌داشتنِ retry خالی = تبدیل «فایلی که فقط substring کم دارد» به «هیچ فایل» — downgrade‌ای که executor یک کال می‌خرید تا نکند؛ مقایسهٔ شدت در `_severity` (executor.py:۳۸۰–۳۸۲). |
| `test_a_file_that_does_not_parse_is_never_written` (۲۵۴–۲۶۶) | پاسخی که همهٔ substringها را دارد ولی parse نمی‌شود هرگز نوشته نمی‌شود | `broken = "def create_app(:\n    CORS\n    register_blueprints\n"`؛ `run(..., answers={"backend/app.py": broken})` | `not (src/"backend"/"app.py").exists()`؛ `report["halted"]` («فایلی که parse نمی‌شود نوشته شد») | docstring (۲۵۵–۲۵۹): substring-check از آن می‌گذرد؛ parser است که می‌گیرد — وگرنه SyntaxError شصت کال بعد، سرِ `pip install` ظاهر می‌شود؛ گیت parse + `_STARTERS` (executor.py:۹۰، ۱۲۷). |
| `test_an_unreadable_audit_counts_toward_the_attempt_cap` (۲۸۰–۳۱۰، با کلاس `_DeafAuditor` خط ۲۶۹–۲۷۷) | VERIFY پاسخ JSON-ناخوانا باید به سقف تلاش بخورد وگرنه resume برای همیشه همان ممیزی را دوباره می‌پرسد | `_DeafAuditor` = StubModelی که به پرامپتِ ممیزی («You produce no file» در system، خط ۲۷۳) متن غیر-JSON می‌دهد؛ سه Executor متوالی روی همان program: `ex.run` → `ex2.run` → `ex3.run` با استاب سوم `third` | اجرای ۱: همهٔ VERIFYها `FLAWED` با `attempts == 1`؛ اجرای ۲: `attempts == executor.MAX_ATTEMPTS` (۲)؛ اجرای ۳: `third.audits == 0` («verifyِ پشت MAX_ATTEMPTS باز هم تلاش شد») و `report["complete"] is True` | docstring (۲۸۱–۲۸۷): VERIFY تنها فرمانی بود که مسیر شکستش `attempts` را جا می‌انداخت — cap در سرِ حلقه (executor.py:۵۰۳–۵۱۱) هرگز فعال نمی‌شد و هر resume یک کال تازه روی پاسخِ مسلماً ناخوانا می‌سوزاند، «برای همیشه.» fix: شمارش attempts روی VERIFY + نوشتن status. |

### ۵.۴) گروه ۴ — «خودِ برنامه» و «شکل پرامپت» (خطوط ۳۱۳–۳۶۵)

| نام (خط) | سناریو | گام‌ها | assertهای کلیدی | چه قراردادی قفل می‌شود |
|---|---|---|---|---|
| `test_a_program_with_no_instructions_is_refused` (۳۱۵–۳۱۸) | برنامهٔ بی‌دستورالعمل رد می‌شود | `pytest.raises(executor.ExecutionError)` دور `Executor(project, ask=StubModel({}), blueprint=blueprint, program={"instructions": []}).run()` | raise از نوع `ExecutionError` | گارد برنامهٔ خالی — به‌جای ساختِ «پروژهٔ» خالی با گزارش سبز. |
| `test_a_missing_program_is_named_in_the_error` (۳۲۱–۳۲۳) | نبودِ program در پیام خطا نام برده می‌شود | `pytest.raises(executor.ExecutionError, match="program")` دور `Executor(project, ask=StubModel({}), blueprint=blueprint)` (بدون program) | پیام خطا شامل `"program"` | مسیر `_load` (executor.py:۴۰۹–۴۱۲ و ۴۲۰–۴۲۴: `no usable program at ...`) — عیب‌یابیِ بدون بازکردن دیباگر. |
| `test_a_retry_prompt_carries_one_correction_block` (۳۳۹–۳۶۵، با کلاس `_Recording` خط ۳۲۶–۳۳۶) | پرامپت retry بلوک اصلاح را دقیقاً یک‌بار می‌برد | `instruction["note"] = "imports a module or name this project does not have: admin_bp"` روی دستورالعملِ `backend/app.py` (پیدا‌شده با `executor._target_of`، خط ۳۵۰–۳۵۳)؛ `_Recording` با پاسخ اول broken و دوم good؛ `ex.run()`؛ شمارش `"read this before replying again"` در هر پرامپتِ شامل آن | `counts` خالی نیست («هیچ بلوک اصلاحی فرستاده نشد»)؛ `all(c == 1 for c in counts)` («پرامپتی بلوک اصلاح را دوبار برد») | docstring (۳۴۱–۳۴۵): وقتی دستورالعمل از قبل gate-note داشت، اصلاحِ note در پرامپت می‌رفت و retry دومی را هم می‌چسباند — مدل همان «بخوان قبل از پاسخ دوباره» را دو بار می‌دید؛ قفلِ `_CORRECTION` (executor.py:۳۶۶–۳۷۳) و پیوستِ تک‌بارِ آن (کامنت executor.py:۵۹۹). `_Recording.__call__` پرامپت را ثبت و به `super().__call__` می‌سپارد. |

## ۶) پوشش ترتیبی فایل

| خطوط | چه چیزی هست | چرا لازم است |
|---|---|---|
| ۱–۱۲ | docstring ماژول: جایگزینی test_pipeline.py، واحدِ کارِ نو («یک برنامهٔ کامل»)، سه چیزِ قابل‌اثبات، صفر-کال | سندِ نیت؛ توضیح ترفند استابِ assertions-محور. |
| ۱۳–۲۰ | importها (`copy`, `json`, `pytest`, `conftest`, `compiler_engine`, `executor`, `projects`) | ابزار تست؛ `compiler_engine` مرده است (بخش ۷). |
| ۲۳–۲۹ | کلاس `FakeConfig` | حداقلِ Config برای `projects`؛ کلید پر چون executor `_ready` ندارد. |
| ۳۲–۳۴ | fixture `project` | پروژهٔ واقعی زیر tmp_path با `.activate()`. |
| ۳۷–۴۵ | fixtureهای `program` و `blueprint` | کپی خصوصیِ deep از برنامهٔ مرجع (چون executor درونش می‌نویسد) + blueprint خام. |
| ۴۸–۵۲ | helper `run` | ساخت استاب + Executor + یک‌خطی اجرا؛ امضای سازنده را ضمنی قفل می‌کند. |
| ۵۵–۶۵ | `test_the_whole_program_builds` | پینِ عددیِ کل build: ۸۴/۰/۰، ۶۱ فایل، ۷۸ کال. |
| ۶۸–۹۷ | تست‌های خروجی دیسک (تست‌های همراه، سه فایل کلیدی، package.json قابل‌پارس) | «فایل واقعی» نه artifact حافظه؛ پروژهٔ تحویلی تست دارد. |
| ۱۰۰–۱۱۹ | صفر-flawed + ممیزی ثبت‌شده | رانشِ چک/کامپایلر ممنوع؛ VERIFYها کالِ audit می‌خورند و todo را می‌بندند. |
| ۱۲۲–۱۲۶ | ذخیرهٔ وضعیت روی دیسک | شالودهٔ resume. |
| ۱۲۹–۱۵۳ | گروه resume (دو تست) | مجانی‌بودنِ اجرای دوم + خواندن artifacts از دیسک در Executor تازه. |
| ۱۵۶–۱۹۶ | امتناع در data section + resume پس از halt | checkpoint روی حفره می‌ایستد، فایل‌های خوب می‌مانند، هزینهٔ resume = باقی‌مانده. |
| ۱۹۹–۲۳۲ | مرگ بوت‌استرپ (۱۲ کال) + retryِ بهتر برنده | retryِ یک‌بارهٔ پاسخ مرگبار؛ جایگزینی فقط با پاسخِ بهتر. |
| ۲۳۵–۲۶۶ | retry بدتر overwrite نمی‌کند + فایلِ non-parse نوشته نمی‌شود | مقایسهٔ شدت (`_severity`) و گیت parser. |
| ۲۶۹–۳۱۰ | `_DeafAuditor` + cap تلاشِ VERIFY | fixِ فراموشیِ attempts در مسیر ممیزی؛ resume سوم صفر کال ممیزی. |
| ۳۱۳–۳۲۳ | گاردهای ورودی برنامه (خالی/غایب) | `ExecutionError` با نام‌بردنِ چیزی که نیست. |
| ۳۲۶–۳۶۵ | `_Recording` + تک‌بلوک‌بودنِ اصلاح در پرامپت retry | شکل پرامپت بخشی از قرارداد executor است. |

## ۷) بازبینی سخت‌گیرانه

1. **خط ۱۹ — import مرده.** `compiler_engine` وارد می‌شود ولی هیچ‌جا استفاده نمی‌شود؛ کامپایل برنامهٔ مرجع داخل `conftest.reference` انجام می‌شود (conftest.py:۱۱۶–۱۱۸). احتمالاً بازماندهٔ نسخه‌ای که تست خودش کامپایل می‌کرد؛ فقط بار lint، بدون اثر اجرایی.
2. **خطوط ۶۲–۶۵، ۱۱۴، ۲۱۶ — پین‌های عددی چندلایه روی برنامهٔ مرجع.** `(84, 0, 0)` + `len(files) == 61` + `calls == 78` در یک تست، `audits == 8` و `calls == 12` در دو تست دیگر: هر تغییرِ کوچک کامپایلر (یک صفحهٔ تازه، یک VERIFY) سه assert را هم‌زمان می‌شکند. این عمداً «قراردادِ آگاهانه» است (تغییر برنامه = تغییر تست)، اما نگهداری آن گران است و هیچ‌کدام از این عددها از ثابتِ مشترک نمی‌آیند.
3. **خطوط ۱۱۵–۱۲۶ — پایداریِ `todo` روی دیسک صریحاً تست نشده.** `test_audits_are_recorded_not_written` وضعیت `todo` را از **کپی in-memory** می‌خواند و `test_status_is_saved_to_disk_as_it_goes` فقط `instructions` را از دیسک assert می‌کند؛ «todoهای clear روی دیسک می‌مانند» ناخواسته بدون گارد است (برخلاف بستِ todo که قراردادش هست).
4. **خط ۲۱۶ — عددِ ۱۲ به ترتیب دستورالعمل‌ها گره خورده.** «یازده دستورالعمل تا checkpoint بوت‌استرپ + یک retry» فقط با چیدمان فعلی برنامهٔ مرجع و `MAX_ATTEMPTS == 2` (executor.py:۶۷) برقرار است؛ جابه‌جایی `backend/app.py` یا تغییر سیاست retry، پیامِ نامربوط می‌دهد نه شرحِ علت.
5. **خطوط ۲۸۸–۳۱۰ — وابستگی به capِ ثابت و به «کامل» با flawed.** assert دوم از خود ثابت `executor.MAX_ATTEMPTS` استفاده می‌کند (خوب — مقاوم به تغییر مقدار)، اما اجرای سوم `report["complete"] is True` را در حالی می‌گیرد که VERIFYها `FLAWED` مانده‌اند: قراردادِ پنهان این است که دستورالعملِ قلم‌شدهٔ past-cap «complete» را بلاک نمی‌کند و فقط در todo ثبت می‌شود. اگر فردا تعریف `complete` در executor.py:۸۳۳–۸۳۴ سخت‌گیرانه‌تر شود، این تست می‌شکند — درست است، اما پیامش «audit دوباره تلاش شد» نخواهد بود.
6. **خطوط ۲۶۹–۲۷۷ — `_DeafAuditor` روی لحنِ پرامپت ممیزی سفید‌باکس است.** رشتهٔ `"You produce no file"` باید عیناً در system پیام ممیزی بماند (assembler.py:۹۴۱)؛ تغییر جزئیِ لحن (مثلاً «You do not produce a file») تشخیص audit را در StubModel و `_DeafAuditor` هر دو می‌شکند و تست‌های `audits` با پیام گمراه‌کننده می‌میرند.
7. **خط ۲۲۸ — فهرست‌بندی lambda با `min(n, 2) - 1`.** n یک‌مبناست (conftest.py:۱۰۳: `self.targets.count(target)` پس از append) و پاسخ سوم به بعد همیشه `replies[1]` می‌ماند؛ درست اما به‌سختی خوانده می‌شود و اگر n صفر-مبنا شود تست بی‌سروصدا پاسخ اشتباه می‌گیرد.
8. **خطوط ۱۹۰–۱۹۲ — کرانهٔ بالا `owed < 75` دلبخواهی است.** بیشینهٔ واقعی owed برابر ۷۸ (۸۴−۶ checkpoint) است؛ کرانِ ۷۵ هیچ ویژگی سیستم را نمی‌قفل‌د و فقط «نیمه‌کاره بودِ halt» را می‌سنجد — قابل‌قبول ولی باید همان ۷۸ نوشته می‌شد تا قراردادِ شمرده‌شدن checkpointها هم تکرار شود.
9. **خطوط ۲۳–۲۹ — کپیِ FakeConfig از test_session.py:۲۷–۳۱ با واگرایی عمدی (`key="k"` در برابر `""`).** دو نسخهٔ مستقل یعنی تغییر آیندهٔ شکل `config.data["api"]` باید دو جا اصلاح شود؛ اتحاد در conftest ارزان‌تر بود.
10. TODO / کد مرده / ریسک امنیتی: **غیر از import مردهٔ بند ۱، یافت نشد.** تست‌ها به tmp_path محدودند، socket واقعی باز نمی‌کنند (استاب جای `ask` نشسته) و فایل‌های تولیدشده در tmp می‌مانند.

## ۸) اتصال‌ها

**چه کسانی این فایل را ارجاع می‌کنند** (Grep در src/ و tests/):
- هیچ فایلی در `src/` یا بقیهٔ `tests/` آن را import یا نام نمی‌برد (تنها ارجاع متنیِ tests به یکی از این دو فایل، docstring `test_fastmode_fc.py:591` است که به `test_session.py` اشاره می‌کند، نه به این فایل).
- `.github/workflows/ci.yml:24` — `pytest -q` این فایل را در گیت CI اجرا می‌کند (step «Run test suite»).

**این فایل چه چیزهایی را مصرف می‌کند:**
- `tests/conftest.py` — `StubModel` (خط ۷۸: شمارش `calls`/`audits`، تشخیص audit با «You produce no file»، استخراج target با regex «You write that one file»)، `file_for` (خط ۴۳: سازندهٔ فایلِ معقول per-extension)، fixture `reference` (خط ۱۰۷: `reference_rom.blueprint()` + `compiler_engine.compile_blueprint`، scope="session").
- `src/lazarus/modules/executor.py` — سوژهٔ اصلی: `Executor` (۳۹۴: `__init__` ۴۰۳ با تزریق `ask`، `_load` ۴۲۰، `_save` ۴۲۶، `_reload_artifacts` ۴۵۸، `run` ۴۷۲ با cap ۵۰۳–۵۱۱، `report` ۸۱۷)، `DONE/FLAWED/PENDING` (۵۷/۵۸/۵۶)، `MAX_ATTEMPTS` (۶۷)، `ExecutionError` (۷۶)، `_STARTERS` (۹۰)، `_severity` (۳۷۶)، `_CORRECTION` (۳۶۶)، `_target_of` (۸۴۰).
- `src/lazarus/modules/projects.py` — `get` (۱۷۵)، `activate` (۱۴۱)، `Project.src` (۷۵)، `program_path` (۹۶)، `read_json` (۲۳۰).
- `src/lazarus/engine/assembler.py` — غیرمستقیم از راه استاب‌ها: پرامپت ممیزی «You produce no file» (۹۴۱) و «You write that one file: …» (۹۵۷).
- `src/lazarus/engine/compiler_engine.py` + `reference_rom.py` — غیرمستقیم از راه fixture `reference` (خط ۱۹ خودِ فایل import مرده است).
- `src/lazarus/modules/session.py` — مصرف‌کنندهٔ تولیدیِ همان رفتار: `executor.Executor(project, job=job).run()` در session.py:۸۹۷ و تفسیر `report["halted"/"pending"/"failed"/"flawed"/"done"/"total"/"files"]` در ۸۹۹–۹۲۰.
