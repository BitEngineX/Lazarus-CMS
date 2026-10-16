# مستند کامل فایل `src/lazarus/modules/session.py`

> تولیدشده در بازبینی عمیق ۴-عاملی LAZARUS · commit 00c699e · tag v5.13.3 · 2026-10-16

## ۱) شناسنامه

| ویژگی | مقدار |
|---|---|
| مسیر | `src/lazarus/modules/session.py` |
| تعداد خطوط | ۱۳۵۳ (`wc -l`) |
| حجم | ۷۲٬۴۵۰ بایت |
| نوع فایل | Python module (ماشین حالت + ارکستراسیون stageها) |
| جایگاه در پکیج | `lazarus.modules.session` — لایهٔ میانی بین وب (`web/app.py`) و موتور (`lazarus.engine`) |
| نقش یک‌خطی | قلب state پروژه: یک گفتگو را به‌صورت ماشین حالت نگه می‌دارد (`idle → proposal_review → blueprint_review → program_review → built → live`، به‌علاوهٔ `live_editing` و `archived`)، هر پیام کاربر را در همان state روت می‌کند، stageهای پرداختی را روی نخِ job اجرا می‌کند و فقط stateهای پایدار را در `session.json` ذخیره می‌کند. |

## ۲) جایگاه در معماری

این فایل «گفتگو به‌مثابهٔ ماشین حالت» است و مستقیماً زیر وب‌بک‌اند می‌ایستد: `web/app.py` آن را با نام مستعار `chat_session` import می‌کند (خط ۱۸) و در سه نقطه مصرف می‌کند — `Session(cfg()).handle(msg)` برای `/api/chat` (app.py:860)، `Session(cfg()).stop()` برای توقف (app.py:886) و `Session(config)` برای snapshot وضعیت و `resume_hint` (app.py:914-929 و 1124-1129). هیچ جزء دیگری از `src/` آن را import نمی‌کند. `Session` مالکیت کامل فایل `session.json` هر پروژه را دارد (مسیر از `projects.Project.session_path`، projects.py:80-81؛ سرنوشت فایل در projects.py:11 به همین ماژول واگذار شده است). به موتور کاری ندارد جز از طریق API عمومی آن: `proposal_engine` (ساخت/بازنویسی پروپوزال)، `blueprint_engine` (نقشهٔ فنی استاندارد و quick)، `compiler_engine` (کامپایل آفلاین برنامهٔ ساخت)، `executor` (اجرای دستورها)، `toolchain` (نصب) و `live_edit` (پچ سایت زنده) — هر کاری پرداختی روی نخِ `jobs.registry` می‌رود و نتیجه به‌صورت payload هم‌شکلِ `handle()` برمی‌گردد تا مسیر poll بدون ترجمهٔ دوم آن را به صفحه بدهد (app.py:893). پیشرفت موتور را با `_stage_reporter` از لاگ‌های شماره‌دار `[n/m]` به شمارندهٔ نوار progress ترجمه می‌کند. واژگان تأیید/رد (`_YES/_NO/_BACK/_LADDER`) با CLI مشترک است تا همان کلمه در هر سه پشته یک معنا بدهد (`gates_vocabulary.py:5-8`).

## ۳) وابستگی‌ها

| واردشده | از کجا | دقیقاً برای چه |
|---|---|---|
| `annotations` | `__future__` (خط ۲۹) | امضاهای `str \| None` و ارجاع جلو در تایپ‌ها |
| `re` | stdlib (خط ۳۱) | `_STAGE_LINE` (خط ۱۰۸۰)، الگوهای داخل `_short_call_error` و `_quick_reason_fa` |
| `time` | stdlib (خط ۳۲) | `time.time()` در `save()` (خط ۳۲۱) |
| `Path` | `pathlib` (خط ۳۳) | ساخت `Path(output_dir)` در `_published` (خط ۱۳۵۰) |
| `blueprint_engine` | `..engine` (خط ۳۵) | `STAGE_COUNT=10`، `QUICK_STAGE_COUNT=4`، `load_blueprint`، `clear_attempts`، `save_blueprint`، `quick_blueprint`، `build_blueprint`، `remaining_units`، `exhausted_units` |
| `compiler_engine` | `..engine` (خط ۳۵) | `compile_blueprint`، `save_program`، `CompileError` |
| `intake` | `..engine` (خط ۳۵) | `normalize`، `detect_language`، `is_substantive`، `screen_message`، `canned`، `review_nudge`، `local_readiness` و ثابت `READY_SCORE` |
| `lib` | `..engine` (خط ۳۵) | `use_config` (تنظیم config سراسری در هر نخ)، `has_key`، `ask_ai` (پاس ترمیم)، `describe_endpoint` (لاگ شروع) |
| `proposal_engine` | `..engine` (خط ۳۵) | `STAGE_COUNT=5`، `QUICK_STAGE_COUNT=3`، `load_proposal`، `apply_change`، `save_proposal`، `quick`، `build_proposal`، `iter_items` |
| `executor` | `.` (خط ۳۷) | `executor.Executor(project, job=job).run()` در `_start_build` |
| `jobs` | `.` (خط ۳۷) | `jobs.registry` (پیش‌فرض registry فرآیند)، `jobs.Busy` در `_launch` |
| `live_edit` | `.` (خط ۳۷) | `live_edit.run_edit(...)` در `_start_live_edit` |
| `projects` | `.` (خط ۳۷) | `current`، `get`، `set_current`، `read_json`، `write_json`؛ روی شیء Project: `session_path`، `proposal_path`، `blueprint_path`، `program_path`، `activate()`، `set_name()` |
| `toolchain` | `.` (خط ۳۷) | `toolchain.build(project, output_dir, job, ask)` در `_start_install` و ثابت `PUBLISH_MANIFEST` در `_published` |
| `BACK as _BACK` | `..engine.gates_vocabulary` (خط ۶۴، `noqa: E402` چون بعد از ثابت‌هاست) | تشخیص «برگرد» در `_review_blueprint` (خط ۷۹۷) |
| `lang_key` | همان (خط ۶۶) | `_family` — نگاشت زبان به جدول پیام («Persian»/«English»، نه «fa») |
| `FILLER as _FILLER` | همان (خط ۶۷) | کلمات بی‌ضرر مجاز در `_matches` |
| `LADDER as _LADDER` | همان (خط ۶۸) | نردبان تشدید پاسخ به پیام مبهم در `_idle` و `_live_chat` |
| `NO as _NO` | همان (خط ۶۹) | واژگان رد در گیت‌ها |
| `norm_set as _norm_set` | همان (خط ۷۰) | ساخت مجموعهٔ نرمال `_INSTALL` در import |
| `YES as _YES` | همان (خط ۷۱) | واژگان تأیید در همهٔ گیت‌ها |

نکتهٔ قراردادی: `gates_vocabulary` عمداً بعد از ثابت‌های ماژول import شده (خط ۶۱-۶۴ کامنت T7.2) تا ترتیب خواندن فایل، «حالت‌ها → وضعیت‌ها → واژگان» را حفظ کند؛ `noqa: E402` همین را به ruff می‌گوید.

## ۴) ثابت‌ها و متغیرهای سطح ماژول

### ۴.۱) نام stateها (خطوط ۳۹-۵۴) — مقادیری که در `session.json["state"]` نوشته می‌شوند

| نام | نوع | مقدار | نقش و اثر |
|---|---|---|---|
| `IDLE` | `str` | `"idle"` | بدون پروژهٔ فعال؛ تنها stateای که پیام را classify می‌کند (روت به `_idle`) |
| `PROPOSAL_REVIEW` | `str` | `"proposal_review"` | پروپوزال روی دیسک آماده و منتظر بله/رد/تغییر |
| `BLUEPRINT_REVIEW` | `str` | `"blueprint_review"` | نقشهٔ فنی آماده؛ فقط تأیید یا بازگشت به پروپوزال |
| `PROGRAM_REVIEW` | `str` | `"program_review"` | برنامهٔ ساخت کامپایل شده؛ بله = شروع build، رد = بازگشت به گیت نقشه |
| `BUILT` | `str` | `"built"` | فایل‌ها ساخته شده ولی نصب نشده؛ گیت نصب |
| `LIVE` | `str` | `"live"` | سایت نصب و در حال سرو است؛ پیامهای بعدی = درخواست ویرایش |
| `LIVE_EDITING` | `str` | `"live_editing"` | حالت گذرای ویرایش زنده (Fast Mode M3)؛ فقط وقتی job ویرایش در جریان است روی دیسک می‌ماند و `handle()` در صورت یتیم شدن آن را به `LIVE` برمی‌گرداند (خطوط ۴۵-۴۸ و ۳۹۲-۳۹۶) |
| `ARCHIVED` | `str` | `"archived"` | کاربر در گیت نصب «نه» گفت؛ پروژهٔ بسته‌شده ولی `_idle` را می‌پذیرد تا بریف جدید همان‌جا شروع شود (خطوط ۵۰-۵۴) |

### ۴.۲) وضعیت‌های payload (خطوط ۵۶-۵۹)

| نام | نوع | مقدار | نقش و اثر |
|---|---|---|---|
| `CHAT` | `str` | `"chat"` | پاسخ گفتگویی عادی |
| `WORKING` | `str` | `"working"` | job در جریان است؛ در این حالت `handle()` ذخیره نمی‌کند (نویسنده = نخ job) |
| `ERROR` | `str` | `"error"` | شکست stage یا پیش‌شرط |
| (لیترال `"done"`) | `str` | `"done"` | وضعیت موفقیت پایانِ job که **ثابت ندارد** و فقط در خطوط ۹۶۰ و ۱۰۳۲ به‌صورت رشتهٔ خام رد می‌شود؛ صفحه (`chat.html`) روی همین رشته انشعاب می‌کند (کامنت خط ۵۶) |

### ۴.۳) واژگان و پیام‌ها

| نام | نوع | مقدار/پیش‌فرض | نقش و اثر |
|---|---|---|---|
| `_INSTALL` | `set[str]` | ۱۷ عبارت فارسی/انگلیسی نصب (`"نصب"، "نصبش"، "راه اندازی"، "راه بنداز"، "بالا بیار"، "اجرا"، "اجراش"، "دیپلوی"، "منتشر"، "انتشار"، "install"، "deploy"، "publish"، "launch"، "run"، "ship"، "setup"`) از `_norm_set` (خطوط ۹۸-۱۰۲) | تنها جای فایل که تطبیق زیررشته‌ای درست است: در گیت BUILT کاربر معنای دیگری ندارد و رد شدنِ «نصب کن» یعنی دور ریختن یک ساعت build (کامنت ۹۴-۹۷) |
| `_MESSAGES["Persian"]` | `dict[str, str]` | ۳۶ کلید (خطوط ۱۲۵-۱۹۹) | جدول پیام‌های CMS به فارسی؛ تفکیک عمدی از `intake._CANNED` تا تغییر متن پیام CMS نیازی به دست‌زدن به موتور نداشته باشد (کامنت ۱۱۷-۱۲۳) — کلیدها در ۴.۴ |
| `_MESSAGES["English"]` | `dict[str, str]` | همان ۳۶ کلید (خطوط ۲۰۰-۲۷۲) | جدول انگلیسی؛ پوشش کامل برای تست توازن کلیدها |
| `_MESSAGES["Arabic"]` | alias | `_MESSAGES["English"]` (خط ۲۷۵) | فارسی‌زبان‌ها را با ترجمهٔ ماشینی بدتر نکند؛ عربی‌زبان جواب intake را عربی می‌گیرد ولی خطوط stage انگلیسی |
| `_STAGE_LINE` | `re.Pattern` | `\[(\d+)\s*/\s*(\d+)\]\s*(.*)` (خط ۱۰۸۰) | خط شماره‌دار stage موتور («[3/10] naming classes...») را به (index، denominator، برچسب) باز می‌کند |
| `_STAGE_LABELS_FA` | `dict[int, str]` | ۱۰ برچسب (خطوط ۱۱۵۴-۱۱۶۶) | برچسب فارسی مرحله‌های blueprint استاندارد (۱: خواندن پیش‌زمینهٔ پروژه … ۱۰: اعتبارساجی و ترمیم)؛ نقشهٔ پیش‌فرض `_stage_reporter` |
| `_QUICK_BLUEPRINT_LABELS_FA` | `dict[int, str]` | ۴ برچسب (خطوط ۱۱۶۹-۱۱۷۴) | ترسیم نقشه با یک کال / نگاشت موجودیت‌ها / دروازهٔ سریع / اعتبارسنجی و ذخیره — از 5.13.2 به بعد هر خط‌لوله نقشهٔ خودش را دارد تا «پاسخ‌دادن به همهٔ بخش‌ها» پروپوزال «طراحی معماری» blueprint خوانده نشود |
| `_STANDARD_PROPOSAL_LABELS_FA` | `dict[int, str]` | ۵ برچسب (خطوط ۱۱۷۷-۱۱۸۳) | ساخت بریف / پاسخ‌دادن به همهٔ بخش‌ها / دروازه‌های کیفی محلی / بررسی تناقض / دور ترمیم |
| `_QUICK_PROPOSAL_LABELS_FA` | `dict[int, str]` | ۳ برچسب (خطوط ۱۱۸۶-۱۱۹۰) | پیش‌نویس در یک کال / اعمال پاسخ‌ها / دروازه‌های محلی و ذخیره |
| `_MAX_NOTES` | `int` | `10` (خط ۱۲۴۵) | سقف تاریخچهٔ revision که در `notes` سوار می‌شود؛ هر دو فیلد به پرامپت‌های بعدی (بریف، پاس ترمیم) تزریق می‌شوند (کامنت ۱۲۴۱-۱۲۴۴) |
| `_MAX_DESCRIPTION_CHARS` | `int` | `4000` (خط ۱۲۴۶) | سقف کاراکتر `description` پس از الحاق revisionها — بودجهٔ پرامپت |

### ۴.۴) کلیدهای درونی `_MESSAGES` (هر دو جدول فارسی/انگلیسی، ۳۶ کلید)

| کلید | جای مصرف | معنا/اثر |
|---|---|---|
| `no_key` | `_ready` (۳۷۲) | «اول API را وارد کنید» — پاسخ همهٔ گیت‌های پرداختی بدون کلید |
| `busy` | `handle` ۳۸۹، `_launch` ۱۰۶۰ | کار دیگر در جریان است با label آن |
| `starting` | — | **هیچ‌جا مصرف نمی‌شود**؛ کلید مرده (یافتهٔ بخش ۷) |
| `proposal_started` | `_begin` ۵۳۰ | opening نخ پروپوزال تازه |
| `proposal_ready` | ۶۱۶ | متن گیت پروپوزال با `{summary}` |
| `revising` | `_review_proposal` ۶۳۶ | opening نخ بازنویسی |
| `blueprint_started` | ۷۹۲ | opening نخ blueprint |
| `blueprint_ready` | ۷۸۸ | گیت نقشه با `{summary}` |
| `blueprint_partial` | ۷۸۴ | ناتمام به‌دلیل سهمیه؛ «{left} بخش باقی مانده» |
| `blueprint_stuck` | ۷۸۰ | بخش‌های مکرراً شکسته با `{details}` از `_describe_stuck` |
| `blueprint_retry` | ۶۷۵ | لاگ «این بار {count} بخشِ شکسته را از نو تلاش می‌کنم» |
| `blueprint_quick` | ۷۴۵ | نقشهٔ یک‌کالی موفق با `{pages} {entities} {calls} {seconds}` |
| `blueprint_quick_degraded` | ۷۳۴ | degrade به قالب پیش‌فرض با `{reasons}` ترجمه‌شده |
| `blueprint_no_revise` | ۷۹۹+۸۴۸ | مرز صادقانه: اینجا فقط تأیید یا بازگشت |
| `back_to_proposal` | ۷۹۹ | بازگشت از گیت نقشه |
| `program_ready` | ۸۳۲ | گیت کامپایل با `{summary}` و `{calls}` (فقط دستورهای غیر CHECKPOINT) |
| `build_started` | `_start_opening` ۸۸۵ | شروع ساخت: «{total} دستور» |
| `build_resumed` | ۸۸۳ | ادامه از دستور {done} — {remaining} از {total} |
| `built` | ۹۱۸ | پایان ساخت کامل: {done} از {total}، {files} فایل |
| `built_flawed` | ۹۱۵ | پایان ساخت ناقص: {flawed} فایل ناتمام، {failed} دستور شکسته |
| `install_started` | ۹۶۲ | opening نخ نصب |
| `edit_started` | ۱۰۳۵ | opening نخ ویرایش زنده (حداکثر ۲ دقیقه/۲ کال) |
| `edit_done` | ۱۰۲۸ | «اعمال شد: {files}» |
| `edit_rolled_back` | ۱۰۲۴ | برگردان کامل با {reason} |
| `edit_nothing` | ۱۰۲۷ | پچ قابل‌اعمالی پیدا نشد |
| `install_gate` | ۵۰۵ | بازپرسش گیت نصب («نصب کن»/«نه») |
| `live` | ۹۵۶ | بدون url: «از /preview/index.html ببینید» |
| `live_at` | ۹۵۵ | با `{url}`: بک‌اند و فرانت‌اند از یک origin |
| `repaired` | ۹۵۸ | «{count} فایل بعد از خطای واقعی اصلاح شد: {files}» |
| `cancelled` | ۵۰۴، ۸۴۵ | «متوقف شد؛ هر وقت خواستید دوباره» |
| `nothing` | `stop` ۱۰۶۸ | کاری در جریان نیست |
| `stopped` | ۵۷۰، ۶۰۲، ۷۶۲، ۹۱۰، ۱۰۷۰ | توقف امن در نقطهٔ سالم |
| `failed` | ۸۲۶، ۹۰۶، ۹۴۶ | «❌ {stage} شکست خورد: {reason}» |
| `resume` | ۵۷۱، ۶۰۳، ۷۶۳، ۷۸۵، ۹۰۷، ۹۴۸ | «دوباره بگویید تا ادامه دهم» |
| `resume_after_restart` | `resume_hint` ۸۶۹ | ساخت ناتمام روی دیسک پس از ری‌استارت |
| `proposal_retry` | ۶۰۳ | «هیچ‌چیز ذخیره نشده — دوباره بفرستید» |

### ۴.۵) کلیدهای `self.data` (بدنهٔ `session.json`) که این ماژول می‌خواند/می‌نویسد

| کلید | پیش‌فرض `_read` | نویسنده/خواننده | معنا |
|---|---|---|---|
| `state` | `"idle"` | همه | state فعلی ماشین |
| `language` | `"Persian"` | `handle` ۴۰۱، `_begin` ۵۲۲-۵۲۴ | زبان کاربر («Persian»/«English»)؛ فقط پیام substantive آن را عوض می‌کند |
| `description` | `""` | `_begin` ۵۲۵، `_append_revision` ۱۲۵۸ | بریف پروژه (سقف ۴۰۰۰ کاراکتر) |
| `notes` | `[]` | `_begin` ۵۲۶، `_append_revision` ۱۲۵۵-۱۲۵۷ | آخرین ۱۰ درخواست revision |
| `unclear` | `0` | `_idle` ۴۲۷/۴۴۳، `_weigh` ۴۶۹-۴۷۶، `_live_chat` ۹۸۳/۹۹۲ | شمارندهٔ پیام‌های مبهم پیاپی (نردبان/اجبار) |
| `updated` | `0.0` | `save` ۳۲۱ | timestamp آخرین ذخیره |
| `blueprint_stuck` | — (اختیاری) | `_run_blueprint` ۶۵۲-۶۵۳ و ۷۷۸ | فلگ «واحدهای written-off»؛ بله بعدی یعنی retry |
| `site_url` | — (اختیاری) | `_start_install` ۹۴۹ | URL سایت زنده پس از نصب موفق |

## ۵) کلاس‌ها و توابع

### ۵.۱) توابع سطح ماژول — پیش از `Session`

#### `_matches(message: str, vocabulary: set[str]) -> bool` — خطوط ۷۵-۹۱
- ورودی: پیام خام کاربر، مجموعهٔ واژگان نرمال (`_YES`/`_NO`/`_BACK`).
- خروجی: `True` فقط وقتی کل پیام همان verdict است.
- منطق: (۱) `norm = intake.normalize(message)`؛ خالی → `False`. (۲) تطبیق کل رشته با واژگان → `True`. (۳) واژه‌به‌واژه: حداقل یک توکن در واژگان **و** همهٔ توکن‌ها یا در واژگان یا در `_FILLER` → `True`. (۴) در غیر این صورت `False` — یعنی محتواست و به stateِ صاحبِ محتوا می‌رسد. («نه، رنگش رو عوض کن» هرگز «نه» ساده خوانده نمی‌شود.)
- عوارض جانبی: هیچ (pure). کال API: ندارد.

#### `_contains_install(message: str) -> bool` — خطوط ۱۰۵-۱۱۴
- ورودی: پیام خام. خروجی: آیا فعل نصب/دیپلوی **جایی در** پیام هست.
- منطق: نرمال‌سازی؛ اشتراک مجموعهٔ توکن‌ها با `_INSTALL`؛ سپس تطبیق زیررشته‌ای فقط برای افعال چندواژه‌ای («راه اندازی») که نرمال‌سازی به‌صورت عبارت نگه می‌دارد.
- IO/API: ندارد. این تنها جایی است که زیررشته‌خوانی عمداً انتخاب شده (کامنت ۹۴-۹۷).

#### `_family(language: str) -> str` — خطوط ۲۷۸-۲۸۳
- ورودی: نام زبان. خروجی: `lang_key(language)` — یعنی «Persian» یا «English» (**نه** «fa»؛ همین تله در 5.13.3 یک باگ تست ساخت).
- نقش: نگاشت مشترک جدول پیام برای همهٔ پشته‌ها.

### ۵.۲) کلاس `Session` — خطوط ۲۹۰-۱۰۷۰

> «یک گفتگو. به‌ازای هر request از دیسک خوانده و پس از هر نوبت ذخیره می‌شود.» `registry` و `project` تزریق‌پذیرند تا تست بدون `~/.lazarus` و با registry خودش کل جریان را براند.

#### صفات نمونه

| صفت | نوع | منشأ | نقش |
|---|---|---|---|
| `config` | شیء config | آرگومان | منبع `data["build_depth"]`، `output_dir` و کلید API |
| `registry` | `jobs.JobRegistry` | آرگومان یا `jobs.registry` (۳۰۱) | مالک نخ‌ها؛ `active()`/`start()`/`get()` |
| `project` | `Project \| None` | آرگومان یا `projects.current(config)` (۳۰۲) | پروژهٔ جاری؛ مسیر `session.json` و بقیهٔ artifacts |
| `data` | `dict` | `_read()` (۳۰۳) | تصویر درون‌حافظه‌ای `session.json` — کلیدها در ۴.۵ |

#### `__init__(self, config, project=None, *, registry=None)` — خطوط ۲۹۹-۳۰۳
سه صفت بالا را می‌نشاند و `self.data = self._read()`. IO: خواندن `session.json`.

#### `_read(self) -> dict` — خطوط ۳۰۷-۳۱۶
(۱) `blank` با کلیدهای پیش‌فرض ۴.۵. (۲) `project is None` → blank. (۳) `projects.read_json(self.project.session_path, default=None)`؛ غیر-dict → blank. (۴) `blank.update(stored)` — کلیدهای ناشناخته هم حفظ می‌شوند (سازگاری رو‌به‌جلو).raises: ندارد (خطاها را read_json هضم می‌کند).

#### `save(self) -> None` — خطوط ۳۱۸-۳۲۲
`project is None` → بی‌صدا return؛ وگرنه `data["updated"] = time.time()` و `projects.write_json(session_path, data)`. نوشتن اتمیک در projects انجام می‌شود تا نخِ مرده نیمه‌نوشته جا نگذارد.

#### `_settle(self, state: str, **fields) -> None` — خطوط ۳۲۴-۳۳۵
ثبت پایان یک stage از داخل نخ job: **اول دوباره می‌خواند** (`self.data = self._read()`) چون نمونه‌ای که job را start کرده ساعت‌ها در حافظه مانده و نوشتن نسخهٔ کهنه‌اش هر چه stage خودش ثبت کرده را خراب می‌کند؛ سپس `state` و `fields` را می‌گذارد و `save()`. تنها نقطه‌ای که ضمن اجرای job مجاز به نوشتن است (نویسندهٔ انحصاری = نخ job).

#### `state` (property) — ۳۳۹-۳۴۱: `data.get("state") or IDLE`. `language` (property) — ۳۴۳-۳۴۵: `data.get("language") or "Persian"`.

#### `_say(self, reply: str, status: str = CHAT, **extra) -> dict` — خطوط ۳۴۷-۳۶۰
payload شکل ثابت `{"response", "status", "state", "files": [], "job": ""}` + `extra`. **عمداً دیسک را لمس نمی‌کند**: stageای که زود تمام می‌شود (مدل stub در تست، کامپایل) خودش از نخ job روی state می‌نشیند در حالی که request هنوز در حال برگشتن است؛ اگر `_say` هم save می‌کرد، آخرین نوشتن stateِ پیش از launch را پس می‌گذاشت و گذار گم می‌شد — ذخیره فقط در نقاط نام‌گذاری‌شده: قبل از launch و توسط خود job.

#### `_canned(self, key: str) -> str` — ۳۶۲-۳۶۳: `intake.canned(self.language, key)` (خطوط intake، نه جدول این ماژول).
#### `_text(self, key: str, **fields) -> str` — ۳۶۵-۳۶۷: `_MESSAGES[_family(self.language)][key].format(**fields)`.
#### `_ready(self) -> str` — ۳۶۹-۳۷۲: `lib.use_config(self.config)`؛ خروجی `""` اگر `lib.has_key()` وگرنه متن `no_key` — پیش‌شرط هر stage پرداختی.

#### `handle(self, message: str) -> dict` — خطوط ۳۷۸-۴۱۷ — «تنها نقطهٔ ورود»
خروجی = دقیقاً بدنهٔ `/api/chat`. گام‌ها:
1. `running = self.registry.active()`؛ اگر هست → پاسخ `busy` با `WORKING` و `job=running.id`. دو دلیل برای اول بودن این چک (کامنت ۳۸۱-۳۸۶): صداقت (کاربر بداند build در جریان است) و ساختاری (نخِ job تا وقتی اجراست **تنها نویسندهٔ** `session.json` می‌ماند؛ کاربر نمی‌تواند session را در حین نوشتنِ نخ خراب کند).
2. اگر `state == LIVE_EDITING` و threadای پشتش نیست → `self.data["state"] = LIVE` (اثر انگشت کرش؛ خود سایت هنوز زنده است).
3. `detected = intake.detect_language(message)`؛ اگر `intake.is_substantive(message)` → `data["language"] = detected` («ok» سرگردانی زبان را برنمی‌گرداند).
4. روت با جدول state→متد (۴۰۳-۴۱۱): `PROPOSAL_REVIEW→_review_proposal`، `BLUEPRINT_REVIEW→_review_blueprint`، `PROGRAM_REVIEW→_review_program`، `BUILT→_review_built`، `LIVE/LIVE_EDITING→_live_chat`، `ARCHIVED→_idle`؛ پیش‌فرض `_idle` (IDLE و هر state ناشناخته).
5. اگر `payload["status"] != WORKING` → `self.save()` (نخیدی در جریان نیست؛ شمارنده‌ها امن‌اند).
6. بازگشت payload. raises: استثنای روت‌ها فقط وقتی به بیرون می‌رسد که WORKING نباشند؛ مسیرهای WORKING خطا را داخل نخ job هضم و به‌صورت payload برمی‌گردانند.

#### `_idle(self, message: str) -> dict` — خطوط ۴۲۳-۴۴۸ — «تنها stateای که classify می‌کند»
`kind = intake.screen_message(message)`؛ سپس:
- `greeting/about/smalltalk/nonsense` → `unclear=0` و پاسخ کنسرو معادل (`greet/about/smalltalk/nonsense`) — صفر کال.
- `quit` → کنسرو `bye` (state عوض نمی‌شود).
- `unclear` ولی `is_substantive` → `_weigh(message)`.
- `empty/filler/unclear` → نردبان `_LADDER[step]` با `step = min(unclear, len(_LADDER)-1)` و `unclear += 1` (ملایم → صریح → قالب → هشدار؛ تکرار یک جمله یعنی «کسی گوش نمی‌دهد»).
- `signal` و `force` → `unclear=0` و `_begin(message, forced=(kind=="force"))` — اصرار کاربر به‌عنوان بریف پذیرفته می‌شود.

#### `_weigh(self, message: str) -> dict` — خطوط ۴۵۰-۴۷۷
بریف‌های بلند ولی بدون کلیدواژه (مثل «وب لاگ» با فاصله) که screen گیر می‌کند: (۱) `intake.local_readiness(message) >= intake.READY_SCORE` → شروع واقعی. (۲) `unclear >= 2` → `_begin(forced=True)` — آینهٔ `intake.MAX_CLARIFY_ROUNDS` (بدون import؛ نکتهٔ بخش ۷). (۳) وگرنه `unclear += 1` و کنسرو `partial` (پرسیدن بایندِ intake).

#### `_review_built(self, message: str) -> dict` — خطوط ۴۷۹-۵۰۵ — باریک‌ترین گیت فایل
- `_matches(_YES)` **یا** `_contains_install` → `_start_install()`. (افتادن به `_idle` گران‌ترین باگ جریان بود: پس از یک ساعت build، «نصب کن» به‌عنوان بریف جدید پروپوزال می‌نوشت.)
- `_matches(_NO)` → `state = ARCHIVED` + `cancelled` (LIVE یعنی سایت واقعاً سرو می‌شود؛ دو پروژه نمی‌توانند هر دو باشند؛ ARCHIVED هنوز بریف جدید می‌پذیرد).
- بقیه → بازپرسش `install_gate` به‌جای حدس.

#### `_begin(self, message: str, *, forced: bool = False) -> dict` — خطوط ۵۱۱-۵۳۰
بریف واقعی رسید: (۱) گیت `_ready()` → در صورت بسته بودن `no_key` با `ERROR`. (۲) `self.project = projects.get(config, message)` و `projects.set_current` — ساخت/انتخاب پروژه. (۳) `language` فعلی نگه داشته می‌شود، `self.data = self._read()` (session تازه، نه میراث پروژهٔ قبلی)، `description = message`، `notes = []`؛ اگر `forced` → کنسرو `forced` به notes. (۴) `save()` و `_run_proposal(self._text("proposal_started"))`.

#### `_run_proposal(self, opening: str, change: str = "") -> dict` — خطوط ۵۳۲-۶۱۹ — Stage 1
`work(job)` (روی نخ):
1. `lib.use_config`، `project.activate()`، لاگ `endpoint: {lib.describe_endpoint()}`.
2. `depth` از `config.data["build_depth"]`؛ پیش‌فرض و هر مقدار نامعتبر → `"quick"` (۵۴۵-۵۴۷). از 5.13.2 مسیر quick واقعاً وصل شد (قبلاً `quick()` کتابخانهٔ بی‌مصرف بود و حلقهٔ ۵-مرحله‌ای ۱۰-۲۰ کال می‌سوخت).
3. شاخه‌ها:
   - `change` (بازنویسی): رپورتر با `_STANDARD_PROPOSAL_LABELS_FA`؛ `load_proposal`؛ `apply_change(proposal, change, progress, should_stop=lambda: job.stopping)`؛ اگر stop شد → `_settle(PROPOSAL_REVIEW)` + `stopped/resume` (apply_change فقط در پایان کامل save می‌کند؛ روی دیسک آخرین سند کامل مانده). وگرنه `save_proposal`.
   - `quick`: `proposal_engine.quick(description, path, progress(QUICK_STAGE_COUNT=3, _QUICK_PROPOSAL_LABELS_FA), language, should_stop)`. هیچ چکِ stopping بعدش نیست — quick **به‌طراحی سند کامل** می‌نویسد (حتی degrade اسکلت کامل قاعده‌محور می‌سازد)؛ نشستن در `PROPOSAL_REVIEW` فرود صادقانه است، نه idle-with-retry (کامنت ۵۸۴-۵۸۸).
   - `standard`: `build_proposal(..., STAGE_COUNT=5, _STANDARD_PROPOSAL_LABELS_FA, ...)`؛ اگر stop → `_settle(IDLE)` + `stopped/proposal_retry` (build_proposal روی توقف هیچ‌چیز save نمی‌کند).
4. `except Exception` → `_settle(PROPOSAL_REVIEW)` و re-raise — stateای که با «بله» قابل resume است، نه بن‌بست بی‌پاسخ.
5. `project_name` از `proposal["project_brief"]` → `project.set_name`؛ `_settle(PROPOSAL_REVIEW)`؛ پاسخ `proposal_ready` با `_describe_proposal`.
خروجی از طریق `self._launch("proposal", work, opening, label="proposal")`. کال API: بسته به مسیر (quick = ۱ کال؛ standard = ۱۰-۲۰ کال؛ revision = بخش‌های تحت‌تأثیر).

#### `_review_proposal(self, message: str) -> dict` — خطوط ۶۲۱-۶۳۶
`_YES` → `_run_blueprint()`؛ `_NO` → `intake.review_nudge(self.language, 1)`؛ بقیه = درخواست تغییر: گیت `_ready`، `_append_revision(self.data, message)`، `save()`، `_run_proposal(self._text("revising"), change=message)` (apply_change ارزان‌تر از rebuild است و بریف بایند را اول آپدیت می‌کند).

#### `_run_blueprint(self) -> dict` — خطوط ۶۴۲-۷۹۲ — Stage 2
پیش از launch (نخِ request): گیت `_ready`؛ `retry = bool(data["blueprint_stuck"])` و صفر کردن فلگ (با `save()` در `_launch` روی دیسک می‌رود) — «بله»ی بعدی یعنی «دوباره تلاش کن»، وگرنه `_run_units` واحدهای written-off را skip می‌کرد و همان «N بخش باقی مانده» برای همیشه برمی‌گشت؛ `depth` مثل Stage 1.
`work(job)`:
1. `lib.use_config`، `activate`، `load_proposal`.
2. `retry and depth=="standard"` → `load_blueprint` + `clear_attempts` + `save_blueprint` + لاگ `blueprint_retry(count=cleared)`.
3. در مسیر standard: شمارش `done_before` از `prior.progress.completed` و لاگ «ادامه از دیسک: N بخش انجام‌شده پرش می‌خورد» — تا «4/10» کارِ ازدست‌رفته خوانده نشود.
4. `try`: `quick` → `quick_blueprint(proposal, path, proposal_path, progress(QUICK_STAGE_COUNT=4, _QUICK_BLUEPRINT_LABELS_FA), should_stop)`؛ `standard` → `build_blueprint(..., retry_failed=retry, progress(STAGE_COUNT=10), should_stop)`. `except` → `_settle(PROPOSAL_REVIEW)` و re-raise (چک‌پوینت هر واحد روی دیسک است؛ PROPOSAL_REVIEW همان گیت resume است).
5. اگر `blueprint["quick"]`: `_settle(BLUEPRINT_REVIEW)`؛ کلید پیام `blueprint_quick_degraded` یا `blueprint_quick`؛ دلایل degrade فقط برای خانوادهٔ فارسی با `_quick_reason_fa` ترجمه می‌شوند (`_family(...) == "Persian"`) و پیش‌فرض «مدل پاسخ قابل‌استفاده نداد»/«the model was unreachable» — ردهٔ دو‌زبانه‌بودنی که 5.13.3 فیکس کرد.
6. اگر `job.stopping` (مرز امن بین stageها) → `_settle(PROPOSAL_REVIEW)` + `stopped/resume` — «بله»ی بعدی چک‌پوینت را resume می‌کند.
7. `left = blueprint_engine.remaining_units(blueprint)`؛ اگر مانده: `stuck = exhausted_units` — اگر stuck → `_settle(PROPOSAL_REVIEW, blueprint_stuck=True)` + `blueprint_stuck(left, details=_describe_stuck(stuck))` با `ERROR` (تفکیک «API قطع شد» از «این واحدها همیشه می‌شکنند»)؛ وگرنه `_settle(PROPOSAL_REVIEW)` + `blueprint_partial(left) + resume` با `ERROR`.
8. کامل → `_settle(BLUEPRINT_REVIEW)` + `blueprint_ready(summary=_describe_blueprint(blueprint))`.
توجه: طراحی quick «کامل-به‌ساخت‌باش» است؛ ledger استانداردِ completeness روی طرح quick معنا ندارد (کامنت ۷۲۶-۷۳۲). launch: `_launch("blueprint", work, blueprint_started, label="blueprint")`.

#### `_review_blueprint(self, message: str) -> dict` — خطوط ۷۹۴-۸۰۳
`_YES` → `_compile()`؛ `_BACK` **یا** `_NO` → `state = PROPOSAL_REVIEW` + `back_to_proposal`؛ بقیه → `blueprint_no_revise` (build_blueprint نت سطح‌بالا نمی‌گیرد؛ دو گزینهٔ صادقانه بهتر از پلاumbing جعلی).

#### `_compile(self) -> dict` — خطوط ۸۰۹-۸۳۴ — Stage 3، آفلاین و **همگام در نخِ request**
`activate`؛ `load_blueprint`؛ `depth` از config (پیش‌فرض quick — build چنددقیقه‌ای همان است که کاربر در حلقه می‌مانَد)؛ `compiler_engine.compile_blueprint(blueprint, depth, blueprint_path)`؛ `CompileError` → `failed(stage="compile", reason)` با `ERROR`؛ وگرنه `save_program`، `self.data["state"] = PROGRAM_REVIEW` (ذخیرهٔ نهایی در `handle` انجام می‌شود چون status != WORKING)، شمارش `calls = تعداد instructionهای با op != "CHECKPOINT"` و پاسخ `program_ready(summary=_describe_program(program), calls)`. قابل توقف نیست (کامنت ۸۰۶: آفلاین است).

#### `_review_program(self, message: str) -> dict` — خطوط ۸۴۰-۸۴۸
`_YES` → `_start_build()`؛ `_NO` → `state = BLUEPRINT_REVIEW` + `cancelled` (بحث به بالادست تعلق دارد؛ برنامه از نقشه بدون مدل کامپایل شده)؛ بقیه → `blueprint_no_revise`.

#### `resume_hint(self) -> str | None` — خطوط ۸۵۰-۸۷۰
پس از ری‌استارت، registry خالی است ولی executor وضعیت هر دستور را save کرده. اگر `state == PROGRAM_REVIEW` و برنامه روی دیسک ناتمام است (شمارش `status != "done"` > 0) → متن `resume_after_restart(remaining, total)`؛ در هر شرایط دیگر `None`. مصرف‌کننده: app.py:1129. خواندن دیسک دارد؛ کال API ندارد.

#### `_start_opening(self, instructions: list) -> str` — خطوط ۸۷۲-۸۸۵
خط آغاز build: `done = تعداد status=="done"`؛ اگر done → `build_resumed(done, remaining, total)`؛ وگرنه `build_started(total)` — resume نباید «شروع شد» دروغ بگوید (گزارش کاربر واقعی).

#### `_start_build(self) -> dict` — خطوط ۸۸۷-۹۲۵ — Stage 4
گیت `_ready`؛ سپس `work(job)`: `lib.use_config`، `activate`، `report = executor.Executor(project, job=job).run()`؛ سپس:
- `report["halted"]` → `_settle(PROGRAM_REVIEW)` + `failed(stage="build", reason=halted) + resume` با `ERROR` (گیت می‌ماند؛ «بله»ی بعدی فقط باقیمانده را می‌پردازد).
- `report["pending"]` → `_settle(PROGRAM_REVIEW)` + `stopped/resume` (توقف امن).
- وگرنه `_settle(BUILT)`؛ `failed/flawed` → `built_flawed(flawed, failed)`؛ کامل → `built(done, total, files=len(report["files"]))`.
opening از `program = projects.read_json(project.program_path, default={})` (خط ۹۲۲، قبل از launch) با `_start_opening`. launch: `_launch("build", work, opening, label="build")`.

#### `_start_install(self) -> dict` — خطوط ۹۲۷-۹۶۳
بدون گیت `_ready` (نگاه بخش ۷). `work(job)`: `lib.use_config(self.config)` — در resume در فرآیند تازه هیچ‌کس config را ست نکرده و پاس ترمیم داخل toolchain بی‌کلید می‌مرد (کامنت ۹۳۲-۹۳۶)؛ `result = toolchain.build(project, self.config.output_dir, job=job, ask=lib.ask_ai)` (پاس `ask` یعنی درختی که import نمی‌کند می‌تواند با traceback واقعی ترمیم شود). اگر `not result["ok"]` → `failed(stage=result["failed"], reason=result["reason"]) + resume` با `ERROR` — state در BUILT می‌ماند؛ درخت دست‌نخورده است و retry یک کلمه و صفر کال است. موفق: `_settle(LIVE, site_url=result.get("url") or "")`؛ جمع آوری `fixed` از `result["repairs"]` با dedupe حفظِ ترتیب (۹۵۱-۹۵۴)؛ پیام `live_at(url)` یا `live`؛ در صورت وجود ترمیم، سطر `repaired` اضافه؛ پاسخ `_say(message, "done", files=_published(self.config.output_dir))`. launch: `label="install"`.

#### `_live_chat(self, message: str) -> dict` — خطوط ۹۶۹-۱۰۰۱ — سایت زنده
پیش از این state، LIVE به `_idle` روت می‌شد و پیام بعد از build به‌عنوان پروژهٔ *جدید* screen می‌شد — همان که directive مالک منع کرده بود. منطق: گپ (`greeting/about/smalltalk/nonsense` و `not is_substantive`) → کنسرو و `unclear=0`؛ `quit` → `bye`؛ `empty/filler` یا `unclear` بدون محتوا → نردبان `_LADDER` با افزایش شمارنده؛ **همهٔ بقیه** (`signal/force/project/partial` و unclear بامحتوا) = درخواست ویرایش: گیت `_ready` → `_start_live_edit(message)` (قرارداد AI Studio: کاربر به سایت زنده‌اش اشاره می‌کند؛ حرفش را بگیر).

#### `_start_live_edit(self, message: str) -> dict` — خطوط ۱۰۰۳-۱۰۳۶
«یک پیام، یک job کوچک، سایت تمام مدت زنده.» گیت `_ready` (دوباره؛ تکرار دفاعی). `work(job)`: `lib.use_config`، `activate`؛ `result = live_edit.run_edit(project, message, job=job, ask=lib.ask_ai, output_dir=config.output_dir)`؛ `_settle(LIVE)` بی‌قید‌وشرط (پچ نگه‌داشته‌شده سایت را بهتر، برگردانده‌شده همان‌جا می‌گذارد)؛ سپس: `rolled_back` → `edit_rolled_back(reason)` با `ERROR`؛ `applied` خالی → `edit_nothing` با `CHAT`؛ وگرنه `edit_done(files=", ".join(applied))` + تک‌تک نوت‌های `(result["telemetry"])["degradations"]` با بولت؛ پاسخ `_say(reply, "done", files=[{"name": n} for n in applied])`. launch: `label="live edit"`.

#### `_launch(self, kind: str, work, opening: str, *, label: str) -> dict` — خطوط ۱۰۴۲-۱۰۶۲
۱) `self.save()` **قبل از** start (نخِ worker اولین کارش re-read است؛ save بعدی race می‌شود). ۲) `job = self.registry.start(kind, work, label=label)`؛ `jobs.Busy` → پاسخ `busy` با label/id آن job. ۳) `_say(opening, WORKING, job=job.id)`. **job id ذخیره نمی‌شود** — مالِ این فرآیند است و id مانده از ری‌استارت به هیچ‌جا اشاره می‌کرد. work همان شکل payloadِ `handle` را برمی‌گرداند تا poll بدون ترجمهٔ دوم تحویل صفحه دهد.

#### `stop(self) -> dict` — خطوط ۱۰۶۴-۱۰۷۰
`registry.active()`؛ نیست → `nothing`؛ هست → `running.request_stop()` و `_say("stopped", WORKING, job=running.id)` — توقف فقط «درخواست» است و در نزدیک‌ترین نقطهٔ امن موتور عملی می‌شود.

### ۵.۳) توابع سطح ماژول — پس از `Session`

#### `_short_call_error(err: str) -> str` — خطوط ۱۰۸۳-۱۱۰۱
یک بند فارسی کوتاه برای خطای کالِ شکسته در حباب چت (5.13.3). فشرده‌سازی فاصله‌ها؛ به‌ترتیب: «429» یا «rate limit» → «محدودیت نرخ API (429)»؛ «timed out» → «پایان مهلت پاسخ»؛ `HTTP (\d{3})` → «خطای HTTP N»؛ بقیه → برش ۸۰ کاراکتر + «…» به‌جای حدس. JSON خام ارائه‌دهنده دیگر به چت نمی‌آید.

#### `_quick_reason_fa(reason: str) -> str` — خطوط ۱۱۰۴-۱۱۴۵
ترجمهٔ ledger degrade نقشهٔ سریع (انگلیسی موتور) به فارسی؛ الگوهای شناخته‌شده به‌ترتیب: `stopped by request mid-map` / `stopped by request` / `seconds budget of (\d+)s` / `call budget of (\d+)` / `the API is rate limiting` / `no usable map after (\d+) call\(s\): (.*)` (بخش خطا با `_short_call_error`) / `quick gate failed with (\d+)` / `validation reports (\d+)` / `(\d+) page\(s\) dropped - the quick cap is (\d+)`؛ الگوی ناشناخته دست‌نخورده رد می‌شود.

#### `_stage_reporter(job, total: int, labels: dict | None = None)` — خطوط ۱۱۹۳-۱۲۳۸
`progress` callbackای که شمارندهٔ job را هم می‌راند: بدنش `report(message)` است که (۱) هر خط را `job.log` می‌کند، (۲) با `_STAGE_LINE.search` خطوط شماره‌دار را می‌گیرد، (۳) `job.plan(int(declared) or total)` — مخرج خود موتور authoritative است تا دو نسخه از هم نپاشند، (۴) اگر `index >= high` (فقط رو به جلو): `high=index` و `job.at(index, names.get(index) یا برچسب خام تمیزشده یا "stage i")`، (۵) وگرنه (اعلان رو به عقب در resume): `job.at(high, "تکمیل بخش‌های عقب‌ماندهٔ مرحلهٔ X از Y — بخش‌های انجام‌شده از دیسک پرش می‌خورند")` — شمارندهٔ رو به عقب = کارِ ازدست‌رفته دیده می‌شود، همان گزارش 5.13.0. پیش‌فرض `names` = `_STAGE_LABELS_FA`. بدون این، blueprint فقط log می‌ریخت و `job.plan/step` نمی‌خواند و poll نه total داشت نه now (فیکس 5.13.1/5.13.2).

#### `_append_revision(data: dict, note: str) -> None` — خطوط ۱۲۴۹-۱۲۵۹
`note.strip()`؛ خالی → return. `notes` append و `del notes[:-_MAX_NOTES]` (۱۰ نوت آخر)؛ `description = (old + " " + note).strip()[-_MAX_DESCRIPTION_CHARS:]` — برش از انتها یعنی tail تازه می‌ماند (نکتهٔ بخش ۷).

#### خلاصه‌سازها — «نام و شمارش فقط» (خطوط ۱۲۶۲-۱۳۳۹)
- `_describe_proposal(proposal: dict) -> str` — ۱۲۷۰-۱۲۹۲: `**نام**`، `نوع · زبان محتوا`، one_liner تا ۲۰۰ کاراکتر، تا ۴ `core_features`؛ اگر `"project_proposal" in proposal`: شمارش آیتم‌های `sufficient is False` از `proposal_engine.iter_items` با سطر «failed the quality gates»؛ سطر `audit: status[, N contradictions]`.
- `_describe_blueprint(blueprint: dict) -> str` — ۱۲۹۵-۱۳۱۱: «N tables · N classes»، «N endpoints · N screens»، «N units built, N calls»؛ اگر `progress.failed` خالی نیست → سطر «⚠ N units did not finish» (پنهان نمی‌شود؛ نقشهٔ ناقص برنامهٔ کوچک‌تر می‌سازد).
- `_describe_stuck(stuck: dict[str, str]) -> str` — ۱۳۱۴-۱۳۲۵: به‌ازای هر واحد نوشته‌شده: «  — unit: reason» (`"unknown"` → `"unknown reason"`) — دلایل خام («429 ... rate limit») عمداً دیده می‌شوند.
- `_describe_program(program: dict) -> str` — ۱۳۲۸-۱۳۳۹: instructions/files، checks، «~N,000 output tokens» با جداکنندهٔ هزار، و شمار `gaps`.

#### `_published(output_dir) -> list[dict]` — خطوط ۱۳۴۲-۱۳۵۳
خواندن `projects.read_json(Path(output_dir) / toolchain.PUBLISH_MANIFEST, default={})` و برگرداندن `[{"name": n}]` فقط برای فایل‌های منتها به `.html` — از manifest نه از پیمایش درخت، تا فایلی که خود کاربر گذاشته «ساختهٔ لازاروس» معرفی نشود.

## ۶) پوشش ترتیبی فایل

| خطوط | چه چیزی هست | چرا لازم است |
|---|---|---|
| ۱-۲۷ | docstring ماژول + نمودار حالت idle→…→live | قرارداد کل فایل: state ابهام را حل می‌کند، فقط stateهای پایدار به دیسک می‌روند، registry داورِ «در حال اجرا» است |
| ۲۹-۳۳ | `__future__` و importهای stdlib (`re`، `time`، `Path`) | پیش‌نیاز regex، timestamp و manifest path |
| ۳۵-۳۷ | import موتور (`blueprint_engine، compiler_engine، intake، lib، proposal_engine`) و ماژول‌ها (`executor، jobs، live_edit، projects، toolchain`) | تمام APIهایی که Session ارکستر می‌کند |
| ۳۹-۴۴ | پنج ثابت state پایه (`IDLE` تا `LIVE`) | واژگان state که در `session.json` می‌نشیند و روتِ `handle` |
| ۴۵-۴۹ | `LIVE_EDITING` + کامنت M3 | حالت گذرای ویرایش زنده و سیاست بهبود خودکار به LIVE |
| ۵۰-۵۴ | `ARCHIVED` + کامنت | گرهٔ گیت نصب «نه»: بسته ولی بریف‌پذیر، بدون دروغ LIVE |
| ۵۶-۵۹ | `CHAT/WORKING/ERROR` | قرارداد status با صفحه (و یادآوری اینکه «done» هم همین‌جا رد و بدل می‌شود) |
| ۶۱-۷۲ | import `gates_vocabulary` با aliasهای `_` | واژگان مشترک verdict با CLI (T7.2) — «نعم» عربی هم همین‌جا verdict است |
| ۷۵-۹۱ | `_matches` | تطبیق whole-message با پذیرش filler؛ محتوا را از verdict جدا می‌کند |
| ۹۴-۱۰۲ | `_INSTALL` با `_norm_set` | فعل‌های نصب؛ استثنای عمدی زیررشته‌خوانی |
| ۱۰۵-۱۱۴ | `_contains_install` | تطبیق توکن‌ها + عبارت‌های چندواژه‌ای |
| ۱۱۷-۱۲۴ | کامنت جداسازی `_MESSAGES` از `intake._CANNED` | مرز مالکیت متن‌ها: CMS بدون دست‌زدن به موتور |
| ۱۲۵-۱۹۹ | جدول فارسی `_MESSAGES` (۳۶ کلید) | متن‌های فارسی همهٔ گیت‌ها و وضعیت‌ها |
| ۲۰۰-۲۷۲ | جدول انگلیسی | هم‌ارز کلید‌به‌کلید؛ زیرساخت تست توازن |
| ۲۷۳-۲۷۵ | alias `Arabic → English` | سیاست صریح: ترجمهٔ ماشینیِ بد ممنوع |
| ۲۷۸-۲۸۳ | `_family` | نگاشت زبان→جدول با `lang_key` |
| ۲۸۶-۲۸۸ | کامنت «The session» | شروع بدنهٔ کلاس |
| ۲۹۰-۳۰۳ | کلاس `Session` + `__init__` | تزریق registry/project برای تست؛ خواندن اولیه |
| ۳۰۵-۳۱۶ | `_read` | blank + merge با دیسک؛ محافظه‌کاری در برابر فایل خراب |
| ۳۱۸-۳۲۲ | `save` | timestamp + write اتمیک از طریق projects |
| ۳۲۴-۳۳۵ | `_settle` | re-read قبل از نوشتن از نخ job — ضدِ خراب‌کردن رکورد stage |
| ۳۳۷-۳۴۵ | propertyهای `state`/`language` | دسترسی امن با fallback |
| ۳۴۷-۳۶۰ | `_say` | شکل payload + سیاست «ذخیره در نقاط نام‌گذاری‌شده» |
| ۳۶۲-۳۶۳ | `_canned` | پل به خطوط intake |
| ۳۶۵-۳۶۷ | `_text` | پل به جدول خود ماژول با format |
| ۳۶۹-۳۷۲ | `_ready` | گیت کلید API (use_config + has_key) |
| ۳۷۴-۴۱۷ | `handle` | busy اول؛ بهبود LIVE_EDITING یتیم؛ تغییر زبان فقط برای substantive؛ روت state؛ شرط save |
| ۴۱۹-۴۴۸ | `_idle` | classify تک‌لایه: کنسروها، quit، وزن‌دهی، نردبان، `_begin(forced)` |
| ۴۵۰-۴۷۷ | `_weigh` | بریف‌های بی‌کلیدواژه: `local_readiness`/`READY_SCORE`، سقف ۲ پرسش، `partial` |
| ۴۷۹-۵۰۵ | `_review_built` | گیت نصب باریک: install-verb یا yes → نصب؛ no → ARCHIVED؛ بقیه → بازپرسش |
| ۵۰۷-۵۳۰ | کامنت Stage 1 + `_begin` | ساخت پروژه، session تازه، حفظ زبان، نوت forced، launch پروپوزال |
| ۵۳۲-۶۱۹ | `_run_proposal` | سه مسیر (revision/quick/standard) + قراردادهای stop و except + set_name + `_launch` |
| ۶۲۱-۶۳۶ | `_review_proposal` | بله→نقشه؛ نه→nudge intake؛ بقیه→revision با `_append_revision` |
| ۶۳۸-۶۴۱ | کامنت Stage 2 | جداکنندهٔ بخش blueprint |
| ۶۴۲-۷۹۲ | `_run_blueprint` | retry/clear_attempts، resume-log، دو مسیر quick/standard، شاخهٔ quick و ترجمهٔ degrade، stop، partial/stuck، ready — کامل‌ترین متد فایل |
| ۷۹۴-۸۰۳ | `_review_blueprint` | بله→کامپایل؛ back/نه→بازگشت؛ بقیه→مرز `blueprint_no_revise` |
| ۸۰۵-۸۰۸ | کامنت Stage 3 | اعلام آفلاین‌بودن کامپایل (نخِ request) |
| ۸۰۹-۸۳۴ | `_compile` | load→compile(depth)→save→PROGRAM_REVIEW→`program_ready` با شمارش کال غیر-CHECKPOINT |
| ۸۳۶-۸۳۹ | کامنت Stage 4 | build و سپس toolchain |
| ۸۴۰-۸۴۸ | `_review_program` | بله→build؛ نه→بازگشت به گیت نقشه؛ بقیه→no_revise |
| ۸۵۰-۸۷۰ | `resume_hint` | کشف «build قابل ادامه» پس از ری‌استارت برای صفحه |
| ۸۷۲-۸۸۵ | `_start_opening` | تمایز «شروع شد» از «ادامه از دستور N» |
| ۸۸۷-۹۲۵ | `_start_build` | اجرای Executor و سه سرنوشت halted/pending/complete + settleهای متناظر |
| ۹۲۷-۹۶۳ | `_start_install` | toolchain.build با ask؛ BUILT→LIVE؛ جمع repairs؛ files از manifest |
| ۹۶۵-۹۶۷ | کامنت Live site | زمینهٔ M3 و چرا LIVE دیگر به `_idle` نمی‌رود |
| ۹۶۹-۱۰۰۱ | `_live_chat` | گپ صفر-کال؛ بقیه = ویرایش زنده |
| ۱۰۰۳-۱۰۳۶ | `_start_live_edit` | run_edit + `_settle(LIVE)` بی‌قید + سه سرنوشت rolled_back/nothing/applied |
| ۱۰۳۸-۱۰۴۱ | کامنت Jobs | جداکنندهٔ مدیریت job |
| ۱۰۴۲-۱۰۶۲ | `_launch` | save قبل از thread؛ Busy؛ WORKING + job id |
| ۱۰۶۴-۱۰۷۰ | `stop` | درخواست توقف از job فعال |
| ۱۰۷۳-۱۰۸۰ | کامنت پیشرفت + `_STAGE_LINE` | موتور callback شمارنده ندارد؛ regex از لاگ می‌خواند |
| ۱۰۸۳-۱۱۰۱ | `_short_call_error` | خطای کال خام → بند فارسی کوتاه |
| ۱۱۰۴-۱۱۴۵ | `_quick_reason_fa` | ۹ الگوی ledger degrade → فارسی؛ ناشناخته دست‌نخورده |
| ۱۱۴۸-۱۱۶۶ | کامنت نقشه‌ها + `_STAGE_LABELS_FA` | ۱۰ برچسب blueprint استاندارد؛ درس نقشهٔ مشترک |
| ۱۱۶۸-۱۱۷۴ | `_QUICK_BLUEPRINT_LABELS_FA` | ۴ گام واقعی نقشهٔ سریع |
| ۱۱۷۶-۱۱۸۳ | `_STANDARD_PROPOSAL_LABELS_FA` | ۵ مرحلهٔ پروپوزال استاندارد |
| ۱۱۸۵-۱۱۹۰ | `_QUICK_PROPOSAL_LABELS_FA` | ۳ گام پروپوزال سریع |
| ۱۱۹۳-۱۲۳۸ | `_stage_reporter` | log→plan/at با مخرج موتور و شمارندهٔ یک‌طرفه |
| ۱۲۴۱-۱۲۴۷ | `_MAX_NOTES`/`_MAX_DESCRIPTION_CHARS` + کامنت | بودجهٔ پرامپت برای تاریخچهٔ revision |
| ۱۲۴۹-۱۲۵۹ | `_append_revision` | ثبت bounded درخواست تغییر |
| ۱۲۶۲-۱۲۶۸ | کامنت Summaries | فلسفه: نام و شمارش، نه paste سند |
| ۱۲۷۰-۱۲۹۲ | `_describe_proposal` | خلاصهٔ گیت پروپوزال |
| ۱۲۹۵-۱۳۱۱ | `_describe_blueprint` | خلاصهٔ گیت نقشه با هشدار ناقصی |
| ۱۳۱۴-۱۳۲۵ | `_describe_stuck` | خط به خط واحدهای written-off |
| ۱۳۲۸-۱۳۳۹ | `_describe_program` | خلاصهٔ گیت کامپایل |
| ۱۳۴۲-۱۳۵۳ | `_published` | فایل‌های .html از manifest انتشار |

(فایل دقیقاً در خط ۱۳۵۳ تمام می‌شود؛ هیچ بازه‌ای جا نیفتاده است.)

## ۷) بازبینی سخت‌گیرانه

1. **مسابقهٔ read-modify-write در غیاب job (خطوط ۳۸۷-۳۹۰، ۲۹۹-۳۰۳، ۳۱۸-۳۲۲، ۴۱۴-۴۱۶):** «تنها نویسنده بودنِ نخ job» فقط تا وقتی job اجراست برقرار است. دو POST هم‌زمانِ `/api/chat` در سرور threaded (بدون job فعال) هر دو همان `session.json` را می‌خوانند و آخرین نویسنده می‌برد (مثلاً شمارندهٔ `unclear` یکی سطر جا می‌افتد). `Session` قفل داخلی ندارد و `jobs` فقط شروع job را قفل می‌کند. احتمال کم، ولی واقعی.
2. **کلید مردهٔ `starting` (خطوط ۱۲۹ و ۲۰۳):** در کل فایل هیچ `_text("starting")` وجود ندارد (grep کل فایل: فقط تعریف). کد مردهٔ بی‌ضرر ولی باید حذف یا وصل شود.
3. **وضعیت جادویی `"done"` (خطوط ۹۶۰ و ۱۰۳۲):** سه وضعیت ثابت‌شده داریم (`CHAT/WORKING/ERROR`، خطوط ۵۶-۵۹) اما وضعیت موفقیت پایان job رشتهٔ خام `"done"` است — همان چیزی که صفحه رویش انشعاب می‌کند (کامنت ۵۶). typo-پذیر؛ یک ثابت `DONE` باید اضافه شود.
4. **خلاصه‌سازها دوزبانه (خطوط ۱۲۸۵-۱۲۹۱، ۱۳۰۲-۱۳۱۰، ۱۳۳۰-۱۳۳۸):** بولت‌های `_describe_proposal/_describe_blueprint/_describe_program` انگلیسی سخت‌کد‌شده‌اند («failed the quality gates…»، «⚠ N units did not finish») حتی برای کاربر فارسی. همین ردهٔ درزِ دو‌زبانه در 5.13.3 برای `blueprint_quick_degraded` (خطوط ۷۴۱-۷۵۳) کاربر را آزار داده بود؛ خلاصه‌ها باقی مانده‌اند.
5. **`_start_install` بدون گیت `_ready` (خطوط ۹۲۷-۹۴۱ در برابر ۸۸۸-۸۹۰):** `_start_build` قبل از launch کلید را چک می‌کند؛ install نمی‌کند. نصب خودش آفلاین است، اما پاس ترمیم (`ask=lib.ask_ai`) بدون کلید دیرهنگام داخل job شکست می‌خورد — به‌جای پیام صادقانهٔ `no_key` قبل از شروع.
6. **آینهٔ سخت‌کد `MAX_CLARIFY_ROUNDS` (خط ۴۷۱):** `intake.MAX_CLARIFY_ROUNDS = int(os.environ.get("LAZARUS_CLARIFY_ROUNDS", "2"))` (intake.py:35) است، ولی session عدد `2` را literal نوشته. اگر اپراتور env را بدهد، نردبانِ session با intake ناهم‌گام می‌شود. `intake.READY_SCORE` خلافش import شده (خط ۴۶۸) — ناسازگاری داخلی.
7. **توقف در مسیر quick پروپوزال ACK نمی‌شود (خطوط ۵۷۳-۵۸۸ در برابر ۵۹۷-۶۰۳):** بعد از `quick()` هیچ `job.stopping` چکی نیست؛ پاسخ همیشه «آماده شد» است. کامنت درون‌خطی تصمیم را مستند می‌کند (سند کامل ذخیره شده)، ولی از دید کاربری که stop زده، نامتقارن با مسیر standard (که صریح «متوقف شد» می‌گوید) است.
8. **برش `description` از انتها (خطوط ۱۲۵۸-۱۲۵۹):** با انباشت revisionها، ابتدای بریف اصلی (نام/نوع پروژه — لنگرهای پرامپت بریف و پاس ترمیم) می‌تواند بی‌صدا بیفتد؛ فقط tailِ ۴۰۰۰ کاراکتری می‌ماند. هویت پروژه در پروپوزال ذخیره است، ولی `data["description"]` به‌عنوان ورودی پرامپت تخریب می‌شود.
9. **نقشهٔ تکراری kind→canned (خطوط ۴۲۹-۴۳۰ و ۹۸۵-۹۸۶):** دیکشنر `{"greeting": "greet", ...}` دو بار نوشته شده؛ تغییر نام kindها در intake دو نقطه را می‌شکند (DRY).
10. **خواندن program برای opening قبل از launch (خط ۹۲۲):** اگر `program.json` بین گیت کامپایل و «بله» حذف/خراب شده باشد، opening می‌گوید «ساخت شروع شد: 0 دستور» و شکست واقعی فقط از لاگ job پیداست — لبهٔ کم‌احتمال، پیام گمراه‌کننده.
11. **`_compile` همگام و غیرقابل‌توقف (خطوط ۸۰۶-۸۳۴):** طبق کامنت آفلاین است، اما روی نقشهٔ بزرگ می‌تواند request را چند ثانیه بلوکه کند و چون thread نیست، `stop()` روی آن اثری ندارد. پذیرش طراحی؛ باید در ریسک کارایی شمرده شود.
12. **تلهٔ نام‌گذاری زبان (خط ۷۴۱):** `_family` مقدار «Persian»/«English» برمی‌گرداند، نه «fa». مقایسهٔ `== "fa"` در چرخهٔ 5.13.3 یک باگ تست ساخت (worklog) — این نکته باید هنگام هر افزودن شاخهٔ زبان به یاد بماند.

یافتهٔ امنیتی مستقیم (نشتی secret، تزریق، مسیر) در این فایل یافت نشد: `session.json` بدون secret است (state/language/description/notes/site_url) و `_published` فقط نام فایل از manifest را بیرون می‌دهد.

## ۸) اتصال‌ها

### چه کسی این فایل را import/فراخوانی می‌کند (Grep در `src/` و `tests/`)

| فراخوان | محل | دقیقاً چه |
|---|---|---|
| `web/app.py` | خط ۱۸: `from ..modules import jobs, session as chat_session` | import واحد در src |
| `web/app.py` | ۸۶۰: `chat_session.Session(cfg()).handle(msg)` | مسیر POST `/api/chat` |
| `web/app.py` | ۸۸۶: `chat_session.Session(cfg()).stop()` | مسیر توقف |
| `web/app.py` | ۹۱۴-۹۲۹: `sess = chat_session.Session(config)`؛ `sess.data`، `sess.state` | ترکیب snapshot با poll route (app.py:893 قرارداد payload را توضیح می‌دهد) |
| `web/app.py` | ۱۱۲۴-۱۱۲۹: `sess.state`، `sess.resume_hint()` | وضعیت صفحه + پیام «build قابل ادامه» |
| `modules/__init__.py` | خط ۹ | توضیح نقش: «session — the conversation, as a state machine» |
| `modules/projects.py` | ۱۱ و ۸۰-۸۱ | مالکیت `session.json` واگذارشده به این ماژول |
| `engine/gates_vocabulary.py` | ۵-۸ | سه پشتهٔ مصرف‌کنندهٔ واژگان مشترک؛ «web session's `_YES` had 77 words» (پیش از ادغام) |
| `engine/blueprint_engine.py` | ۴۵، ۴۸۷، ۵۲۷ | قرارداد دسترسی module-attribute و قرارداد اعلان‌های شماره‌دار که `_stage_reporter` مصرف می‌کند |
| `engine/proposal_engine.py` | ۱۱۵۳ | همان قرارداد numbered-announcement برای پروپوزال |

تست‌های مستقیم (import صریح ماژول):
- `tests/test_session.py` (خط ۲۴، alias `S`) — سوییت اصلی؛ مصرف: `Session`، `handle`، `stop`، `save`، `state`، `CHAT`، `BLUEPRINT_REVIEW`، `_MESSAGES` (۵۶-۵۷، ۳۰۱، ۷۱۱)، `_matches` با `_YES/_NO` (۲۳۰-۲۵۰، ۵۲۲، ۸۰۲، ۸۸۷-۸۸۹)، `_stage_reporter` (۵۵۴-۵۹۷، ۶۸۷، ۷۰۱)، `_MAX_NOTES`/`_MAX_DESCRIPTION_CHARS` (۹۳۰-۹۳۱)، `_describe_proposal` (۹۵۸).
- `tests/test_stop_signal.py` (۲۵، `S`) — توقف/ماندن در گیت‌ها: `PROPOSAL_REVIEW`، `IDLE`، stop وسط stageها.
- `tests/test_fastmode_fc.py` (۲۶-۲۷، `S`) — ویرایش زنده با `Session(config, project=..., registry=...)` و توازن کلیدهای `_MESSAGES` فارسی/انگلیسی (۶۸۱-۶۸۲).
- `tests/test_quick_stage_notes.py` (۲۴، `S`) — `_STAGE_LINE` (۵۷)، `_stage_reporter` با سه نقشهٔ برچسب (۱۴۹-۱۶۳) و `_STAGE_LABELS_FA[2]` (۱۶۳).
- `tests/test_retry_visibility.py` (۲۷ و ۲۷۷، `S`) — `_quick_reason_fa` (۲۲۲، ۲۳۹) و پیام‌های session زیر 429.
- `tests/test_gate_vocabulary.py` (۲۸) — هم‌رسانی واژگان بین web session و CLI.
- `tests/test_web.py` (۶۵۶؛ ۸۲۰-۸۷۰) — در پنج تست، `Session.handle` با `monkeypatch` جایگزین می‌شود تا رفتار مسیرهای web در خطا سنجیده شود.
- `tests/conftest.py` (docstring خط ۲) — «stub model, shared by the executor and session tests» — مدل جعلی مشترک هر دو.
تست‌های غیرمستقیم (بدون import ماژول؛ رفتار را از مسیر web/jobs می‌سنجند): `test_budget_gates.py`، `test_blueprint_quick.py`، `test_fast_mode_ui.py`، `test_ask_ai.py`، `test_runtime_repair.py`، `test_web_security.py`.

### این فایل چه چیزهایی را مصرف می‌کند (خلاصهٔ جهت دوم)
از موتور: `proposal_engine.quick/build_proposal/apply_change/load_proposal/save_proposal/iter_items`، `blueprint_engine.quick_blueprint/build_blueprint/load_blueprint/save_blueprint/clear_attempts/remaining_units/exhausted_units`، `compiler_engine.compile_blueprint/save_program/CompileError`، `intake.*`، `lib.use_config/has_key/ask_ai/describe_endpoint`، `gates_vocabulary.*`؛ از ماژول‌ها: `jobs.registry/Busy`، `projects.current/get/set_current/read_json/write_json`، `executor.Executor`، `toolchain.build/PUBLISH_MANIFEST`، `live_edit.run_edit`. در جهت دیگری هیچ ماژولی از `modules/` این فایل را import نمی‌کند — `session` سرِ زنجیره است و به همین دلیل import حلقه‌ای ندارد (`__init__.py:16` صراحتاً یادآوری می‌کند که session از طریق executor تا موتور را لود می‌کند و چیزی re-export نمی‌شود).

---

## به‌روزرسانی STATE — PB-02: عدم persist در ok:false (2026-10-16)

> نویسنده: عامل STATE · PR: agent/state/pb02-atomic-apply-change

شاخهٔ change در `_run_proposal` اکنون نتیجهٔ `apply_change` را می‌خواند (`change_report`): `ok:false` (خارج از stop) یعنی `raise lib.AIError(report["error"])` → فرود خطای موجود job (settle PROPOSAL_REVIEW + FAILED با متن خطا) و `save_proposal` هرگز اجرا نمی‌شود — proposal تأییدشده روی دیسک معتبر می‌ماند. شاخهٔ stop دست‌نخورده است.
## به‌روزرسانی STATE — PB-10: فرود quick متوقف‌شده (2026-10-16)

> نویسنده: عامل STATE · PR: agent/state/pb10-quick-stop

شاخهٔ quick در `_run_proposal` پس از بازگشت `proposal_engine.quick()` نشان `quick_stopped` را می‌بیند و به‌جای گیت PROPOSAL_REVIEW برای سندی که هرگز نوشته نشد، به IDLE + پیام «متوقف/دوباره بفرست» می‌نشیند (هم‌سان با فرود استاندارد). کامنت قدیمی «quick همیشه سند کامل ذخیره می‌کند» اکنون به صراحت برای مسیر غیر-stop معتبر است.
## به‌روزرسانی STATE — PB-04: شاخهٔ quick session بر اساس mode (2026-10-16)

> نویسنده: عامل STATE · PR: agent/state/pb04-mode-authority

شاخهٔ تصمیم در `_run_blueprint` (خطوط ~726-740) از `blueprint.get("quick")` به `blueprint_engine.blueprint_mode(blueprint) == "quick"` تغییر کرد — وجود کلید تاریخی دیگر فرود «quick کامل» را برای ران استانداردِ ناقص نمی‌خرد.
## به‌روزرسانی STATE — MRT-05: گیت dispatch (2026-10-16)

> نویسنده: عامل STATE · PR: agent/state/mrt05-project-context

`Session.handle()` کل dispatch را زیر `_DISPATCH_GATE` (قفل سطح پردازه) به `_handle()` منتقل می‌کند: چک busy → انتخاب project/pointer → ثبت job اکنون یک critical section است — دو درخواست هم‌زمان دیگر نمی‌توانند هر دو «فعال نیست» را ببینند و pointer/session را قبل از ثبت هر دو جهش دهند. گیت ارزان است: هر stage کند روی thread خودش اجرا می‌شود، نه زیر گیت. محدودیت مستند: `.current` همچنان singleton تک‌کاربره است — انتقال واقعی به user/request context نیازمند identity است (قلمرو WEBCLI-09، تیم SEC).
