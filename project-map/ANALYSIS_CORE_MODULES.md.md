# مستند کامل فایل `ANALYSIS_CORE_MODULES.md`

> تولیدشده در بازبینی عمیق ۴-عاملی LAZARUS · commit 00c699e · tag v5.13.3 · تاریخ 2026-10-16

## ۱) شناسنامه

| ویژگی | مقدار |
|---|---|
| مسیر کامل | `ANALYSIS_CORE_MODULES.md` |
| تعداد خطوط واقعی | ۴۵۷ خط |
| نوع فایل | Markdown — سند تحلیلی مالکیت‌شده (نه کد) |
| جایگاه در پکیج | ریشهٔ ریپو؛ خروجی یک دور بازبینی قبلی روی ماژول‌های هسته |
| خلاصهٔ یک‌خطی | تحلیل عمیق ۸ واحد هسته‌ای لازاروس (`__main__`، `config.py`، `session.py`، `gates_vocabulary.py`، `intake.py`، `memory.py`، `cleanup`/`toolchain`، `migration`) با الگوهای طراحی مشترک و جریان داده |

سند به فارسی است، سرصفحه نسخهٔ «5.10.3» را ذکر می‌کند (یعنی خروجی دور بازبینی مربوط به 5.10.3 است، نه 5.13.3).

## ۲) جایگاه در معماری

این فایل سند است و در پایپ‌لاین chat→Proposal→Blueprint→ISA→ASM→executor→website اجرایی نیست؛ اما خودش دقیقاً همان هستهٔ حاکم بر پایپ‌لاین را توضیح می‌دهد: نقطهٔ ورود CLI/وب (`__main__`)، پیکربندی و احراز هویت (`config.py`)، ماشین حالت مکالمه که Proposal/Blueprint/Build را هدایت می‌کند (`session.py`)، فرهنگ لغت دروازه‌های تصمیم (`gates_vocabulary.py`)، دروازهٔ ورود پیام (`intake.py`) و حافظهٔ پایدار (`memory.py`). مخاطب آن بازبین‌ها و عامل‌های توسعه است؛ برای مأموریت فعلی (project-map) به‌عنوان منبع زمینهٔ معماری عمل می‌کند. هیچ کدی به آن ارجاع نمی‌دهد؛ مالکیتش «راستی‌آزمایی مستندات با کد» است و بر اساس خطوط سند، از دور بازبینی 5.10.3 به‌روزرسانی نشده است.

## ۳) وابستگی‌ها (import ها)

سند md قابل import نیست. وابستگی‌های مفهومی — فایل‌های سورسی که این سند توصیف می‌کند:

| ماژول توصیف‌شده | از کجا | نقش طبق سند |
|---|---|---|
| `__main__.py` | `src/lazarus/__main__.py` | نقطه ورود CLI؛ راه‌اندازی دو سرور (ادمین + output) |
| `config.py` | `src/lazarus/core/config.py` | پیکربندی و PBKDF2 |
| `session.py` | `src/lazarus/modules/session.py` | ماشین حالت مکالمه |
| `gates_vocabulary.py` | `src/lazarus/engine/gates_vocabulary.py` | فرهنگ لغت مشترک دروازه‌ها |
| `intake.py` | `src/lazarus/engine/intake.py` | دروازه ورود و ارزیابی آمادگی |
| `memory.py` | `src/lazarus/core/memory.py` | حافظه پایدار مکالمات/حقایق |
| `toolchain.py` | `src/lazarus/modules/toolchain.py` | محل واقعی cleanup (`_prune_empty`) |
| `test_migration.py` | `tests/test_migration.py` | جدول ۷ تست مهاجرت |

فایل‌هایی که به این سند ارجاع می‌دهند: در `src/` و `tests/` یافت نشد (هیچ کد/تستی رشتهٔ `ANALYSIS_CORE_MODULES` را ذکر نمی‌کند؛ README ریشه هم لینکی به آن ندارد).

## ۴) ثابت‌ها و متغیرهای سطح ماژول

مربوط به سند نیست (کد ندارد). «ثابت‌های» ارزشمند سند یعنی داده‌های کمّی/قراردادهایی که دربارهٔ کد ادعا می‌کند — به‌ترتیب ظهور در سند:

| خط | نام (در کد مقصد) | مقدار طبق سند | نقش و اثر |
|---|---|---|---|
| ۱۶ | `_debug_allowed(host, debug)` | فقط loopback `127.0.0.1`/`localhost`/`::1` | دیباگر Werkzeug = حفره RCE؛ با host=0.0.0.0 غیرفعال حتی با LAZARUS_DEBUG=1 |
| ۱۹ | پارسر CLI | `--host` پیش‌فرض 127.0.0.1، `--port` پیش‌فرض 5000، `--version` | قرارداد CLI |
| ۲۳ | پورت output app | بازهٔ 5200–5299 | سرور مجزای محتوای تولیدشده |
| ۳۳ | رمز ادمین | فقط در حافظه پروسه | هرگز به دیسک نوشته نمی‌شود |
| ۴۵–۴۷ | `_HASH_NAME`/`_ITERATIONS`/`_SALT_BYTES` | `sha256` / 200,000 / 16 | ثابت‌های PBKDF2 در config.py |
| ۸۴ | فرمت هش | `sha256$200000$salt_hex$digest_hex` | قرارداد ذخیره password_hash |
| ۹۶–۹۷ | تولید usr/pass | `usr_` + ۱۰ کاراکتر تصادفی؛ رمز ۲۰ کاراکتری با shuffle | setup ادمین |
| ۱۲۰–۱۲۷ | نمودار حالت‌ها | idle→proposal_review→blueprint_review→program_review→building→live (+archived) | نقشهٔ ماشین حالت |
| ۱۳۳–۱۳۹ | ثابت‌های وضعیت | IDLE/PROPOSAL_REVIEW/BLUEPRINT_REVIEW/PROGRAM_REVIEW/BUILT/LIVE/ARCHIVED با مقادیر string | جدول وضعیت‌های session |
| ۱۹۸–۱۹۹ | `_MAX_NOTES` / `_MAX_DESCRIPTION_CHARS` | 10 / 4000 | سقف‌های session |
| ۲۲۴–۲۲۹ | verdict sets | YES ~77، NO ~30، BACK ~12، FILLER ~55 کلمه | مقیاس فرهنگ لغت دروازه‌ها |
| ۲۴۵ | کلیدهای CANNED | greet، again، template، warn، abort، bye، partial، nonsense، smalltalk، about، repeat، forced، review1، review2، review_end | قرارداد پاسخ‌های آماده |
| ۲۴۹ | `LADDER` | `["greet","again","template","warn"]` | نردبان پیام بی‌محتوا |
| ۲۶۹–۲۷۵ | ثابت‌های intake | MAX_CLARIFY_ROUNDS=2، MAX_USELESS=5، MAX_REPEATS=3، READY_SCORE=55، _MODEL_PATIENCE=2 | از env قابل پیکربندی طبق سند |
| ۲۸۱ | ترتیب screen_message | empty→quit→force→greeting→about→smalltalk→filler→nonsense→signal→unclear | اولویت طبقه‌بندی |
| ۳۰۴–۳۰۹ | local_readiness | طول ≤34، سیگنال 14×min(n,3)، سیگنال جزئی 8×min(n,3)، فعل قصد 6 | فرمول امتیاز محلی |
| ۳۱۳ | خروجی assess_with_model | kind/language/goal/missing/readiness/reply؛ reply ≤400 کاراکتر، missing ≤4 آیتم | قرارداد خروجی مدل |
| ۳۵۵–۳۵۶ | مسیرهای حافظه | `~/.lazarus/memory/conversations.json` و `facts.json` | فایل‌های Memory |
| ۳۷۲ | سقف پیام | ۱۰۰ پیام در هر بخش حافظه | trim قدیمی‌ها |

## ۵) کلاس‌ها و توابع

مربوط به سند نیست؛ اما طبق دستور، فهرست کامل «اجزای توصیف‌شده» در سند + خلاصهٔ وفادار:

| خط | عنوان در سند | خلاصهٔ وفادار |
|---|---|---|
| ۱۵–۱۶ | `_debug_allowed(host, debug) -> bool` | گیت امنیتی دیباگر Werkzeug؛ فقط loopback؛ 0.0.0.0 دیباگر را نادیده می‌گیرد حتی با LAZARUS_DEBUG=1 — «مکانیزم امنیتی حیاتی» |
| ۱۸–۲۴ | `main()` | پارسر CLI (host/port/version)، ساخت `Config()` و تشخیص `is_first_run`، راه‌اندازی دو سرور: `create_app()` ادمین و `start_output_app()` محتوا (5200–5299)؛ جداسازی Origin (T1.2) تا صفحات ساختهٔ مدل نتوانند به API ادمین same-origin برسند |
| ۵۱–۵۴ | `Config.__init__` | ساخت `~/.lazarus/`، بارگذاری config.json، اجرای `_migrate()` |
| ۵۸–۶۱ | `Config._load()` | خواندن JSON؛ فایل خراب → بکاپ `.broken` + بازگشت داده‌های اولیه (جلوگیری از بستن دائمی چت) |
| ۶۳–۶۵ | `Config.save()` | نوشتن اتمیک به `.tmp` سپس rename؛ chmod 0o600 |
| ۶۷–۷۳ | `Config._migrate()` | ۵ ماده: password خام→hash، حذف setup_hash، تولید secret_key، مقداردهی پیش‌فرض‌های api/models/domain/trust_proxy/build_depth، رفع فریز is_first_run (اگر username دیگر `usr_...` نباشد) |
| ۷۷–۸۱ | `Config.login` | مقاومت timing: username نادرست → اجرای PBKDF2 کامل dummy (`_burn_password_timing`)؛ مقایسه با `hmac.compare_digest` |
| ۸۳–۸۷ | `hash_password` / `verify_password` | فرمت `sha256$200000$salt_hex$digest_hex`؛ verify با استخراج salt/iterations و PBKDF2 مجدد |
| ۸۹–۹۳ | `Config.public_data()` | حذف password_hash و secret_key و api.key و کلیدهای داخل models |
| ۱۴۹–۱۵۸ | `Session.handle(message)` | چک busy، تشخیص زبان با intake، مسیریابی به `_idle`/`_review_proposal`/`_review_blueprint`/`_review_program`/`_review_built`؛ archived → `_idle` برای پروژهٔ جدید |
| ۱۶۰–۱۶۵ | `Session._idle` | سلام/درباره/smalltalk از `canned()` صفر-کالی؛ quit؛ unclear محتوا‌دار → `_weigh()`؛ نردبان greet→again→template→warn؛ signal/force → ساخت |
| ۱۶۷–۱۷۱ | حالت‌های review | proposal: بله→blueprint، نه→راهنما، دیگر→`apply_change` (نه rebuild)؛ blueprint: بله→compile، back/نه→proposal؛ program: بله→build، نه→blueprint؛ built: نصب→install، نه→archived |
| ۱۷۳–۱۷۶ | Job/Thread | `_launch`: ذخیرهٔ دیسک قبل از شروع thread؛ `_settle`: بازخوانی از دیسک قبل از نوشتن؛ `_say`: هرگز به دیسک نمی‌نویسد |
| ۱۷۸–۱۸۰ | `_MESSAGES` | جداول Persian/English/Arabic؛ عربی از جدول English استفاده می‌کند (ترجمهٔ ماشینی بدتر از English خالص) |
| ۲۱۰–۲۲۰ | `gates_vocabulary.normalize` / `norm_set` | NFC، ی/ک عربی→فارسی، ارقام عربی/فارسی→لاتین، حذف نیم‌فاصله/علامت‌های جهت، حذف غیر حرف/عدد/فاصله (شامل emoji)، حذف underscore، lowercase |
| ۲۳۱–۲۴۲ | `lang_key` / `canned` / `review_nudge` | fa/فارسی→"Persian"، ar→"Arabic"، بقیه→"English"؛ بازیابی از CANNED؛ یادآور review |
| ۲۷۷–۲۹۵ | `intake.screen_message` | ۱۰ گام طبقه‌بندی رایگان-محلی به ترتیب empty/nonsense/quit/force/greeting/about/smalltalk/filler/nonsense(mash)/signal/unclear |
| ۲۹۷–۳۰۱ | `detect_language` | شمارش حروف عربی/لاتین؛ فارسی با پ،چ،ژ،گ؛ پیش‌فرض فارسی |
| ۳۰۳–۳۰۹ | `local_readiness` | امتیاز 0-100 بدون API با فرمول جدول بالای سند |
| ۳۱۰–۳۱۵ | `assess_with_model` | فقط برای پیام مبهم؛ خروجی ۶ فیلدی؛ AIError → fallback محلی |
| ۳۱۷–۳۳۹ | `IntakeSession.feed` | نگهداشت parts/exchanges/seen/useless_streak/clarify_rounds؛ ۹ گام تصمیم تا build/ask/abort (readiness ≥ 55 → build) |
| ۳۶۰–۳۶۲ | `Memory._LOCK` | قفل سراسری کلاسیک چون وب‌لایه per-request instance می‌سازد؛ قفل per-instance race می‌داد |
| ۳۶۴–۳۶۶ | `Memory._load_json` | الگوی quarantine `.broken` (از config.py گرفته شده) |
| ۳۶۸–۳۶۹ | `Memory._atomic_write` | `.tmp` + rename مشابه config |
| ۳۷۱–۳۷۷ | `save_message` / `get_history` | append + trim به ۱۰۰ پیام + timestamp؛ get_history(limit=20) فقط role/content |
| ۳۷۹–۳۸۴ | `save_fact`/`get_fact`/`get_all_facts`/`clear` | حقایق با value+timestamp؛ پاک‌سازی کامل |
| ۴۰۴–۴۰۷ | `_prune_empty` (toolchain) | فقط پوشه‌های خالی‌شده توسط publish manifest؛ root هرگز حذف نمی‌شود؛ پوشه‌های خالی کاربر دست‌نخورده |
| ۴۲۸–۴۳۷ | جدول تست‌های مهاجرت | ۷ تست test_migration.py (stale flag، genuine flag، حفظ تنظیمات API، persist شدن، اجرای یک‌باره، حذف setup_hash، پیش‌فرض‌های بلوک ناقص) |

## ۶) پوشش ترتیبی فایل (هیچ بازه‌ای جا نیفتد)

| خطوط | چه چیزی هست | چرا لازم است |
|---|---|---|
| ۱–۶ | سرصفحه: عنوان «تحلیل عمیق ماژول‌های هسته‌ای»، نسخه 5.10.3، مسیر پروژه، جداکننده | متادیتای سند؛ نسخهٔ مرجع را قفل می‌کند |
| ۸–۳۴ | §۱ `__main__.py` | نقطه ورود، `_debug_allowed`، `main()`، جریان داده، مدیریت خطا (پورت output اشغال، رمز فقط در حافظه) |
| ۳۷–۱۱۰ | §۲ `core/config.py` | ثابت‌های PBKDF2، کلاس Config (سازنده/_load/save/_migrate)، احراز هویت (login/hash/verify/public_data)، تولید usr/pass، جریان داده، مدیریت خطا (`.broken`، chmod non-fatal) |
| ۱۱۳–۲۰۰ | §۳ `modules/session.py` | هدف ماشین حالت، نمودار حالت‌ها، جدول ثابت‌های وضعیت، سازنده، `handle`، `_idle`، حالت‌های review، Job/Thread (`_launch`/`_settle`/`_say`)، `_MESSAGES` سه‌زبانه، جریان داده، مدیریت خطا (busy/API fallback/stop/resume)، محدودیت‌ها (`_MAX_NOTES=10`، `_MAX_DESCRIPTION_CHARS=4000`) |
| ۲۰۳–۲۵۸ | §۴ `engine/gates_vocabulary.py` | انگیزه (سه stack با فرهنگ لغت ناهمگون؛ «نعم» عربی در CLI بود و در وب نه)، `normalize`/`norm_set`، جدول verdict sets، `lang_key`/`canned`/`review_nudge`، جدول CANNED سه‌زبانه با ۱۵ کلید، LADDER، جریان داده |
| ۲۶۱–۳۴۶ | §۵ `engine/intake.py` | انگیزه («سلام» پروپوزال ۵۸ پاسخی می‌ساخت)، ثابت‌های env، `screen_message` ده‌حالته، `detect_language`، `local_readiness`، `assess_with_model`، کلاس `IntakeSession` با `feed()`، حفاظت‌ها (نردبان، تکرار، صرفه‌جویی API، سقف سؤال) |
| ۳۴۹–۳۹۶ | §۶ `core/memory.py` | فایل‌های conversations.json/facts.json، قفل سراسری `_LOCK` و دلیلش، `_load_json` quarantine، `_atomic_write`، `save_message`/`get_history`/facts/`clear`، جریان داده، مدیریت خطا |
| ۳۹۹–۴۱۳ | §۷ cleanup (غیرمستقل) | اعلام اینکه cleanup.py مستقل وجود ندارد؛ `_prune_empty` در toolchain؛ حذف dead code مرتبط با Issue #18 |
| ۴۱۶–۴۳۸ | §۸ migration (غیرمستقل) | اعلام ادغام مهاجرت در `Config._migrate()`؛ فهرست ۵ مادهٔ مهاجرت (شامل پیش‌فرض api با `mimo-v2.5-free`)؛ جدول ۷ تست test_migration.py |
| ۴۴۱–۴۵۷ | جمع‌بندی کلی | پایپ‌لاین Intake→Proposal→Blueprint→Compile→Build→Install→Live؛ ۷ الگوی طراحی مشترک: نوشتن اتمیک، quarantine فایل خراب، مقاومت timing، نرمال‌سازی یکپارچه، ذخیره فقط حالت‌های پایدار، قفل سراسری، جداسازی Origin |

پوشش: خط ۱ تا ۴۵۷ کامل — هیچ بخشی حذف نشده است.

## ۷) بازبینی سخت‌گیرانه

- **خط ۳ — نسخهٔ مرجع منقضی:** سند خودش را «نسخه: 5.10.3» می‌نامد؛ در 5.13.0–5.13.3 تغییرات بزرگی (quick mode، budget، runtime_agent، retry visibility) به همین ماژول‌ها آمده و در سند نیامده — مثلاً §۳ هیچ اشاره‌ای به dispatch مود quick یا `_settle`-style snapshotهای جدید دارد نه. سند بدون برچسب «از تاریخ» گمراه‌کننده است.
- **خط ۴ — مسیر پروژه قدیمی:** `~/lazarus/src/lazarus/` با مسیر واقعی فعلی (`src/lazarus/` در ریپوی github-latest) و مهاجرت به اکانت BitEngineX هم‌خوان نیست؛ ارجاع محیطی کهنه.
- **خط ۱۶ — ادعای رفتار LAZARUS_DEBUG:** گزارهٔ «اگر host=0.0.0.0 باشد دیباگر نادیده گرفته می‌شود حتی اگر LAZARUS_DEBUG=1 تنظیم شده باشد» رفتار کد را توصیف می‌کند؛ بازبینی این سند آن را به‌عنوان قرارداد امنیتی ثبت می‌کند اما خود سند تست/مرجع خطی نمی‌دهد — برای راستی‌آزمایی باید به `__main__.py` فعلی مراجعه شود.
- **خط ۲۲۶–۲۲۹ — اعداد «تقریبی» verdict sets:** سند خودش می‌گوید «تعداد تقریبی» (~77/~30/~12/~55)؛ هر تغییری در جدول‌ها این اعداد را بی‌اعتبار می‌کند. منبع دقیق: `gates_vocabulary.py` (فایل مستندشدهٔ همین بسته در project-map).
- **خط ۳۱۸ — عبارت لاتین ناتمام/غلط تایپی:** «mates everything the user has said until there is a project worth building.» — ظاهراً محوِ «memorates/remembers...» است؛ سند تعریف `IntakeSession` را با جملهٔ ناقص شروع می‌کند (غلط تایپی ویرایشی، خط ۳۱۸).
- **خط ۱۰۸ — غلط املایی انگلیسی:** «permssion» به‌جای «permission» در «خطای permssion در chmod → نادیده گرفته می‌شود» (خط ۱۰۸ سند).
- **خط ۴۲۵ — مدل پیش‌فرض قدیمی:** «مقداردهی اولیه با `mimo-v2.5-free`» پیش‌فرض api در دور 5.10.3 بود؛ با تنظیمات فعلی می‌تواند فرق کند — بازبینی این سند تغییرش را تأیید نمی‌کند (نامشخص بدون خواندن config فعلی در آن دور؛ در مستند config.py فعلی جداگانه پوشش داده می‌شود).
- **عدم ارجاع متقابل:** سند به CONTRIBUTING/REVIEW_PLAN یا فایل‌های zone review لینک ندارد و هیچ سندی هم به آن ارجاع نمی‌دهد — جزیرهٔ دانشی؛ ریسک: دو نسخهٔ حقیقت دربارهٔ config/session.
- **ریسک امنیتی/کارایی در سند:** سند خودش نکات امنیتی درست (debug loopback، timing، 0o600، Origin separation) را ثبت کرده — سند از نظر محتوای امنیتی ارزشمند است.

## ۸) اتصال‌ها

- **چه چیزی به آن ارجاع می‌دهد:** با Grep در `src/` و `tests/` هیچ ارجاعی یافت نشد؛ در ریشه، README ریشه هم به آن لینک نمی‌دهد. تنها «اتصال» آن مکمل‌بودن با `docs/reviews/zone-*.md` و `lazarus-deep-analysis.md` (مستندشده در همین بسته) است.
- **این فایل به چه چیزی ارجاع می‌دهد:** مسیرهای سورسی `src/lazarus/__main__.py`، `core/config.py`، `modules/session.py`، `engine/gates_vocabulary.py`، `engine/intake.py`، `core/memory.py`، `modules/toolchain.py`، `tests/test_migration.py` و env var فرضی `LAZARUS_DEBUG`؛ + ارجاع تاریخی به Issue #18.
