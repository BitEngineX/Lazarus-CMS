# تحلیل عمیق ماژول‌های هسته‌ای لازاروس CMS

**نسخه:** 5.10.3  
**مسیر پروژه:** `~/lazarus/src/lazarus/`

---

## ۱. `__main__.py` — نقطه ورود برنامه

### هدف
نقطه ورود اصلی CLI لازاروس CMS. مسئول راه‌اندازی سرور وب، نمایش اطلاعات اولیه به کاربر، و مدیریت امنیت دیباگر.

### توابع کلیدی

#### `_debug_allowed(host, debug) -> bool`
بررسی می‌کند آیا دیباگر Werkzeug مجاز به اجراست. **این یک مکانیزم امنیتی حیاتی است:** دیباگر Werkzeug یک حفره RCE (Remote Code Execution) محسوب می‌شود و فقط روی loopback (`127.0.0.1`, `localhost`, `::1`) فعال می‌شود. اگر `host=0.0.0.0` باشد، دیباگر نادیده گرفته می‌شود حتی اگر `LAZARUS_DEBUG=1` تنظیم شده باشد.

#### `main()`
- **پارسر CLI:** `--host` (پیش‌فرض: `127.0.0.1`)، `--port` (پیش‌فرض: `5000`)، `--version`
- **بارگذاری Config:** ایجاد نمونه `Config()` و تشخیص اجرای اولیه (`is_first_run`)
- **راه‌اندازی دو سرور:** 
  - `create_app()` → سرور ادمین (پورت اصلی)
  - `start_output_app()` → سرور محتوای تولیدشده (پورت مجزا در بازه 5200-5299)
- **جداسازی امنیتی Origin (T1.2):** محتوای تولیدشده روی Origin مجزا سرو می‌شود تا صفحات نوشته‌شده توسط مدل نتوانند از طریق same-origin به API ادمین دسترسی داشته باشند.

### جریان داده
```
CLI args → Config() → create_app() + start_output_app() → app.run()
```

### مدیریت خطا
- اگر پورت output app در بازه 5200-5299 آزاد نباشد، پیام خطا نمایش داده می‌شود اما سرور اصلی متوقف نمی‌شود
- رمز عبور تولیدشده فقط در حافظه این پروسه نگه داشته می‌شود و هرگز به دیسک نوشته نمی‌شود

---

## ۲. `core/config.py` — مدیریت پیکربندی و احراز هویت

### هدف
مدیریت متمرکز پیکربندی در `~/.lazarus/config.json` با تمرکز ویژه بر امنیت رمز عبور (هش‌شده، هرگز خام).

### ثابت‌ها و پارامترها
| ثابت | مقدار | توضیح |
|------|-------|-------|
| `_HASH_NAME` | `sha256` | الگوریتم هش |
| `_ITERATIONS` | 200,000 | تعداد تکرار PBKDF2 |
| `_SALT_BYTES` | 16 | طول salt |

### کلاس `Config`

#### سازنده `__init__(self)`
- مسیر `~/.lazarus/` را ایجاد می‌کند
- فایل `config.json` را بارگذاری می‌کند
- مهاجرت خودکار (`_migrate()`) را اجرا می‌کند

#### بارگذاری و ذخیره

**`_load()`:**
- فایل JSON را می‌خواند
- اگر فایل خراب باشد: **بکاپ با پسوند `.broken` ذخیره می‌شود** و داده‌های اولیه برگردانده می‌شود
- این الگو از بسته شدن دائمی صفحه چت در اثر فایل خراب جلوگیری می‌کند

**`save()`:**
- **نوشتن اتمیک:** ابتدا به فایل `.tmp` نوشته، سپس `rename` انجام می‌شود تا کرش در حین نوشتن فایل خراب نشود
- مجوز فایل روی `0o600` تنظیم می‌شود (فقط مالک خواندن/نوشتن)

#### مهاجرت `_migrate()`
مهاجرت خودکار از نسخه‌های قدیمی:
1. **رمز خام → هش:** اگر کلید `password` (خام) وجود داشته باشد، به `password_hash` تبدیل می‌شود
2. **حذف `setup_hash`:** هش قدیمی username:password حذف می‌شود
3. **تولید `secret_key`:** اگر وجود نداشته باشد، تولید می‌شود
4. **پیش‌فرض‌ها:** `api`, `models`, `domain`, `trust_proxy`, `build_depth` مقداردهی اولیه می‌شوند
5. **رفع فریز `is_first_run`:** اگر username دیگر `usr_...` نباشد (یعنی setup انجام شده)، پرچم `is_first_run` غیرفعال می‌شود

### احراز هویت

#### `login(username, password) -> bool`
**مقاومت در برابر Timing Attack (T5.2):**
- اگر username نادرست باشد، به جای بازگشت فوری، یک PBKDF2 کامل روی رمز عبور اجرا می‌شود (`_burn_password_timing`)
- این کار هزینه زمانی ثابتی ایجاد می‌کند: تشخیص username صحیح از نادرست از طریق زمان پاسخ غیرممکن می‌شود
- مقایسه با `hmac.compare_digest` انجام می‌شود (مقاوم در برابر timing)

#### `hash_password(password) -> str`
فرمت خروجی: `sha256$200000$salt_hex$digest_hex`

#### `verify_password(password) -> bool`
بازیابی salt و iterations از رشته هش و اجرای PBKDF2 مجدد

#### `public_data() -> dict`
حذف تمام اطلاعات حساس از داده‌ها:
- `password_hash` و `secret_key` حذف می‌شوند
- `api.key` از بلوک API حذف می‌شود
- کلیدهای ذخیره‌شده در لیست `models` نیز حذف می‌شوند

#### تولید رمز و نام کاربری
- **نام کاربری:** `usr_` + 10 کاراکتر تصادفی (letters + digits)
- **رمز عبور:** 20 کاراکتر شامل حروف بزرگ، کوچک، اعداد و نمادها، با shuffle تصادفی

### جریان داده
```
config.json → _load() → _migrate() → self.data (dict)
login() → verify PBKDF2 → bool
save() → tmp file → rename → chmod 0o600
```

### مدیریت خطا
- فایل JSON خراب → بکاپ `.broken` + بازگشت به داده اولیه
- خطای permssion در chmod → نادیده گرفته می‌شود (non-fatal)
- خطای نوشتن بکاپ خراب → نادیده گرفته می‌شود

---

## ۳. `modules/session.py` — ماشین حالت مکالمه

### هدف
مدیریت یک مکالمه کاربر به عنوان یک **ماشین حالت** (State Machine). کلمه "بله" در هر مرحله معنای متفاوتی دارد: در حالت idle یک سلام است، در حالت proposal_review تأیید پروپوزال.

### حالت‌ها
```
idle ──(intake: signal)──> proposal_review ──(yes)──> blueprint_review
                                 │                          │ yes
                                 │ anything else            ▼
                                 └─> revised, rebuilt   program_review
                                                            │ yes
                                                            ▲
                                                    building ──> live
                                                 archived (پروژه بسته‌شده)
```

### ثابت‌های وضعیت
| ثابت | مقدار | توضیح |
|------|-------|-------|
| `IDLE` | `"idle"` | حالت اولیه |
| `PROPOSAL_REVIEW` | `"proposal_review"` | در انتظار تأیید پروپوزال |
| `BLUEPRINT_REVIEW` | `"blueprint_review"` | در انتظار تأیید نقشه فنی |
| `PROGRAM_REVIEW` | `"program_review"` | در انتظار تأیید برنامه ساخت |
| `BUILT` | `"built"` | فایل‌ها ساخته شده، منتظر نصب |
| `LIVE` | `"live"` | سایت فعال |
| `ARCHIVED` | `"archived"` | پروژه بسته شده |

### کلاس `Session`

#### سازنده
- `config`: پیکربندی سراسری
- `project`: پروژه فعلی (قابل تزریق برای تست)
- `registry`: رجیستری jobها (قابل تزریق برای تست)
- **فقط حالت‌های پایدار به دیسک نوشته می‌شوند** (نه حالت‌های موقت مثل proposing)

#### نقطه ورود اصلی `handle(message) -> dict`
1. **بررسی اشغال بودن:** اگر job دیگری در حال اجراست، پیام "busy" برمی‌گرداند
2. **تشخیص زبان:** با `intake.detect_language()`
3. **مسیریابی بر اساس وضعیت:**
   - `idle` → `_idle()`: تنها وضعیتی که پیام را طبقه‌بندی می‌کند
   - `proposal_review` → `_review_proposal()`
   - `blueprint_review` → `_review_blueprint()`
   - `program_review` → `_review_program()`
   - `built` → `_review_built()`
   - `archived` → `_idle()` (برای پروژه جدید)

#### حالت idle `_idle(message)`
- **خوشامدگویی/درباره/smalltalk:** پاسخ فوری از `canned()` بدون هیچ API call
- **quit:** بستن مکالمه
- **unclear با محتوا:** ارجاع به `_weigh()` برای ارزیابی
- **empty/filler/unclear:** نردبان صعودی (greet → again → template → warn)
- **signal/force:** شروع ساخت

#### حالت‌های بررسی (Review States)
- **`_review_proposal`:** بله → شروع blueprint، نه → راهنمایی، هر چیز دیگر → اعمال تغییر با `apply_change` (نه بازسازی کامل)
- **`_review_blueprint`:** بله → compile، back/نه → برگشت به proposal
- **`_review_program`:** بله → شروع build، نه → برگشت به blueprint
- **`_review_built`:** نصب یا کلمه نصب → شروع install، نه → archived

#### سیستم Job و Thread
- **`_launch(kind, work, opening)`:** ذخیره روی دیسک **قبل** از شروع thread (race condition)
- **`_settle(state, **fields)`:** بازخوانی از دیسک قبل از نوشتن (جلوگیری از overwrite داده‌های thread دیگر)
- **`_say(reply, status)`:** **هیچ‌وقت به دیسک نمی‌نویسد** — ذخیره فقط در نقاط مشخص رخ می‌دهد

#### سیستم پیام‌ها `_MESSAGES`
- جداول جداگانه برای Persian، English، Arabic
- Arabic از جدول English استفاده می‌کند (ترجمه machine بدتر از plain English است)

### جریان داده
```
message → handle() → state router → _idle/_review_* → work(job) → _settle() → save()
                                                        ↓
                                              Job Registry → Thread → Engine
```

### مدیریت خطا
- **Job اشغال:** پیام "busy" با نام job در حال اجرا
- **خطای API:** fallback به قضاوت محلی (`local_readiness`)
- **توقف (stop):** `job.stopping` در نقاط امن بررسی می‌شود
- **خطای build:** وضعیت به `PROPOSAL_REVIEW` برگردانده می‌شود (قابل resume)
- **Blueprint ناقص:** تشخیص بین "quota تمام شده" و "unit ها گیر کرده‌اند"
- **Build ناقص:** هر instruction وضعیت جداگانه دارد، resume از همانجا امکان‌پذیر

### محدودیت‌ها
- `_MAX_NOTES = 10`: حداکثر 10 یادداشت اصلاحی
- `_MAX_DESCRIPTION_CHARS = 4000`: حداکثر طول توضیحات

---

## ۴. `engine/gates_vocabulary.py` — فرهنگ لغت مشترک دروازه‌ها

### هدف
**یک جدول واحد، یک نرمال‌ساز، یک منبع prompt.** قبل از این ماژول، سه stack مجزا (web session، intake screen، CLI review loop) هرکدام فرهنگ لغت جداگانه‌ای داشتند. کلمه "نعم" که prompt عربی به کاربر آموزش می‌داد در جدول CLI بود و نه web — بنابراین همان دستور در یک stack تأیید رایگان و در stack دیگر یک `apply_change` پولی تولید می‌کرد.

### توابع کلیدی

#### `normalize(text) -> str`
نرمال‌سازی یکپارچه متن:
1. **NFC Unicode normalization**
2. **تبدیل حروف عربی به فارسی:** ی → ی (farsi yeh)، ک → ک (keheh)
3. **تبدیل ارقام عربی و فارسی** به لاتین
4. **حذف نیم‌فاصله و نشان‌های جهت**
5. **حذف تمام کاراکترهای غیر حرف/عدد/فاصله** (شامل emoji)
6. **حذف underscore، تبدیل به lowercase**

#### `norm_set(words) -> set[str]`
تبدیل لیست کلمات به set نرمال‌شده

### مجموعه‌های داوری (Verdict Sets)

| مجموعه | تعداد تقریبی | توضیح |
|--------|-------------|-------|
| `YES` | ~77 کلمه | تأیید (فارسی، انگلیسی، عربی) |
| `NO` | ~30 کلمه | رد/لغو/خروج |
| `BACK` | ~12 کلمه | بازگشت/ویرایش |
| `FILLER` | ~55 کلمه | کلمات بی‌اثر که با verdict ترکیب می‌شوند |

#### `lang_key(language) -> str`
تبدیل نام زبان به کلید جدول:
- فارسی/پارسی/fa → `"Persian"`
- عربی/ar → `"Arabic"`
- بقیه → `"English"`

#### `canned(language, key) -> str`
بازیابی یک پاسخ آماده از جدول `CANNED`

#### `review_nudge(language, level) -> str`
پیام یادآوری هنگامی که کاربر به جای بررسی، چت می‌کند

### جداول پاسخ آماده `CANNED`
سه زبان (Persian، English، Arabic) با کلیدهای:
`greet`, `again`, `template`, `warn`, `abort`, `bye`, `partial`, `nonsense`, `smalltalk`, `about`, `repeat`, `forced`, `review1`, `review2`, `review_end`

### نردبان صعودی `LADDER`
```
["greet", "again", "template", "warn"]
```
هر پیام بی‌محتوا یک پله بالاتر می‌رود تا در نهایت مکالمه بسته شود.

### جریان داده
```
متن خام → normalize() → مقایسه با YES/NO/BACK/FILLER → تصمیم
language string → lang_key() → جدول CANNED → پاسخ
```

---

## ۵. `engine/intake.py` — دروازه ورودی (Intake Gate)

### هدف
**دروازه‌ای که جلوی pipeline اصلی قرار دارد و به ازای هر پیام یک سؤال پاسخ می‌دهد: آیا هنوز پروژه‌ای در این مکالمه هست؟**

قبل از این ماژول، هر پیام اول کاربر مستقیماً به `build_proposal()` فرستاده می‌شد و "سلام" باعث تولید یک پروپوزال 58 پاسخی می‌شد.

### ثابت‌های قابل پیکربندی (از env vars)
| ثابت | پیش‌فرض | توضیح |
|------|---------|-------|
| `MAX_CLARIFY_ROUNDS` | 2 | حداکثر دور سؤال |
| `MAX_USELESS` | 5 | حداکثر پیام بی‌محتوا قبل از بستن |
| `MAX_REPEATS` | 3 | تعداد تکرار قبل از اسپم شدن |
| `READY_SCORE` | 55 | حد آمادگی برای ساخت (0-100) |
| `_MODEL_PATIENCE` | 2 | بعد از این تعداد پیام بی‌اثر، مدل متوقف می‌شود |

### طبقه‌بندی پیام `screen_message(text) -> str`
**رایگان و محلی** — بدون هیچ API call:

```
empty → quit → force → greeting → about → smalltalk → filler → nonsense → signal → unclear
```

الگوریتم:
1. خالی → `empty`
2. خالی بعد از نرمال‌سازی → `nonsense`
3. در `_QUIT` → `quit`
4. در `_FORCE` → `force`
5. در `_GREETINGS` → `greeting`
6. در `_ABOUT` → `about`
7. در `_SMALLTALK` → `smalltalk`
8. همه توکن‌ها در `_FILLER` → `filler`
9. شبیه keyboard mash → `nonsense`
10. شامل `_PROJECT_SIGNALS` → `signal`
11. بقیه → `unclear`

### تشخیص زبان `detect_language(text) -> str`
- شمارش کاراکترهای عربی در مقابل لاتین
- تشخیص فارسی با حروف خاص: پ، چ، ژ، گ
- تشخیص عربی با حروف/کلمات خاص
- **پیش‌فرض: فارسی** (رایج‌ترین حالت در این پروژه)

### ارزیابی محلی `local_readiness(text) -> int`
امتیاز 0-100 بدون API:
- طول متن: حداکثر 34 امتیاز
- سیگنال‌های پروژه: 14 × min(count, 3)
- سیگنال‌های جزئی: 8 × min(count, 3)
- فعل قصد: 6 امتیاز

### ارزیابی با مدل `assess_with_model(message, history, known) -> dict`
فقط برای پیام‌های واقعاً مبهم:
- **پرامپت:** طبقه‌بندی پیام + امتیاز آمادگی + پاسخ به کاربر
- **خروجی:** `kind`, `language`, `goal`, `missing`, `readiness`, `reply`
- **محدودیت‌ها:** reply حداکثر 400 کاراکتر، readiness 0-100، missing حداکثر 4 آیتم
- **خطا:** `AIError` → fallback به قضاوت محلی

### کلاس `IntakeSession`
mates everything the user has said until there is a project worth building.

#### متغیرها
- `parts`: جملات مفید کاربر
- `exchanges`: تاریخچه مکالمه
- `seen`: شمارش تکرار پیام‌ها
- `useless_streak`: تعداد پیام‌های متوالی بی‌اثر
- `clarify_rounds`: تعداد دورهای سؤال

#### `feed(message) -> dict`
خروجی: `{action, reply, description, language, kind, readiness}`

جریان:
1. ثبت پیام و تشخیص زبان
2. بررسی تکرار
3. اجرای `screen_message`
4. اگر `quit` → خروج
5. اگر اسپم → `abort`
6. اگر `force` و قبلاً محتوا داریم → `build`
7. اگر بی‌اثر → نردبان صعودی
8. **ارزیابی با مدل** (فقط اگر `useless_streak < _MODEL_PATIENCE`)
9. تصمیم نهایی: `build` (readiness ≥ 55) | `ask` (ادامه سؤال) | `abort` (بیش از حد بی‌اثر)

### حفاظت‌ها
- **نردبان صعودی:** greet → again → template → warn → abort
- **تکرار عمدی:** `useless_streak` دو برابر می‌شود
- **صرفه‌جویی در API:** بعد از `_MODEL_PATIENCE` پیام بی‌اثر، مدل متوقف می‌شود
- **سقف سؤال:** بعد از `MAX_CLARIFY_ROUNDS` با فرض حرفه‌ای ساخته می‌شود

---

## ۶. `core/memory.py` — حافظه پایدار مکالمات

### هدف
ذخیره‌سازی پایدار مکالمات و حقایق (مانند هارد دیسک یک کامپیوتر).

### فایل‌های ذخیره‌سازی
- `~/.lazarus/memory/conversations.json` → لیست پیام‌ها
- `~/.lazarus/memory/facts.json` → دیکشنری حقایق

### کلاس `Memory`

#### قفل سراسری `_LOCK`
- **یک قفل برای تمام نمونه‌ها:** وب‌لایه در هر درخواست `Memory()` جدید می‌سازد، بنابراین قفل per-instance باعث race condition می‌شود
- تمام خواندن/نوشتن‌ها در یک پروسه serialization می‌شوند

#### بارگذاری `_load_json(path, default)`
- الگوی **quarantine:** فایل خراب → بکاپ `.broken` + بازگشت به default
- **این الگو از config.py گرفته شده** و جلوی شکستن صفحه چت را می‌گیرد

#### نوشتن اتمیک `_atomic_write(path, data)`
- نوشتن به `.tmp` + rename (الگوی یکسان با config.py)

#### `save_message(role, content)`
- در یک بخش حداکثر **100 پیام** نگه داشته می‌شود (older ones حذف)
- شامل timestamp

#### `get_history(limit=20)`
- بازگشت آخر N پیام
- فقط فیلدهای `role` و `content`

#### `save_fact(key, value)` / `get_fact(key)` / `get_all_facts()`
- ذخیره اطلاعات کاربر (ترجیحات و...)
- هر fact شامل value و timestamp

#### `clear()`
- پاک‌سازی کامل مکالمات و حقایق

### جریان داده
```
save_message() → _LOCK → load → append → trim(100) → atomic_write
get_history() → load → slice[-limit:]
```

### مدیریت خطا
- فایل خراب → بکاپ `.broken` + بازگشت به default
- خواندن از فایل ناموجود → بازگشت به default
- اعتبارسنجی نوع داده: لیست باید list باشد، حقایق باید dict باشد

---

## ۷. `core/cleanup.py` — پاک‌سازی (غیرمستقل)

### هدف
ماژول `cleanup.py` به صورت مستقل وجود ندارد. عملیات پاک‌سازی در ماژول `toolchain` پیاده‌سازی شده است.

### `_prune_empty(dirs, root)` در `toolchain.py`
- فقط دایرکتوری‌هایی که توسط publish manifest خالی شده‌اند را حذف می‌کند
- **هرگز root را حذف نمی‌کند**
- دایرکتوری‌های خالی ایجادشده توسط کاربر را دست‌نخورده باقی می‌گذارد

### حذف Dead Code (Issue #18)
تست‌ها تأیید می‌کنند که:
1. پاک‌سازی فقط دایرکتوری‌های خالی مرتبط با manifest را حذف می‌کند
2. صفحه اصلی بدون متغیر مرده `sites` رندر می‌شود

---

## ۸. `core/migration.py` — مهاجرت (غیرمستقل)

### هدف
مهاجرت به صورت مستقل وجود ندارد. تمام مهاجرت‌ها در `_migrate()` کلاس `Config` ادغام شده‌اند.

### موارد مهاجرت
1. **`password` خام → `password_hash`:** رمز خام قدیمی به PBKDF2 هش تبدیل می‌شود
2. **حذف `setup_hash`:** فرمت قدیمی احراز هویت حذف می‌شود
3. **تولید `secret_key`:** اگر وجود نداشته باشد
4. **پیش‌فرض‌های `api`:** مقداردهی اولیه با `mimo-v2.5-free`
5. **رفع `is_first_run` فریز:** اگر username دیگر تولیدشده نیست، پرچم غیرفعال می‌شود

### تست‌ها (test_migration.py)
| تست | توضیح |
|-----|-------|
| `test_stale_first_run_flag_is_cleared` | رفع فریز `is_first_run` بعد از setup |
| `test_genuine_first_run_flag_survives` | حفظ `is_first_run` برای کاربر واقعاً جدید |
| `test_api_settings_survive_migration` | حفظ تنظیمات API در مهاجرت |
| `test_migration_is_persisted_not_just_in_memory` | مهاجرت به دیسک نوشته می‌شود |
| `test_migration_runs_only_once` | مهاجرت تکراری اجرا نمی‌شود |
| `test_old_setup_hash_is_dropped` | حذف `setup_hash` قدیمی |
| `test_missing_api_block_gets_defaults` | پیش‌فرض‌ها برای بلوک API ناقص |

---

## جمع‌بندی کلی

### معماری
لازاروس یک CMS مبتنی بر مکالمه (Conversational CMS) است که فرآیند ساخت سایت را به مراحل زیر تقسیم می‌کند:

```
Intake (ارزیابی) → Proposal → Blueprint → Compile → Build → Install → Live
```

### الگوهای طراحی مشترک
1. **نوشتن اتمیک:** tmp file + rename (config, memory, session)
2. ** Quarantine فایل خراب:** بکاپ `.broken` + بازگشت به default
3. **مقاومت در برابر Timing Attack:** PBKDF2 dummy در login
4. **نرمال‌سازی یکپارچه:** یک فرهنگ لغت برای همه stackها
5. **فقط حالت‌های پایدار:** ذخیره به دیسک فقط در نقاط امن
6. **قفل سراسری:** جلوگیری از race condition در multi-thread
7. **جداسازی Origin:** محتوای تولیدشده روی Origin مجزا
