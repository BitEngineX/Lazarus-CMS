# ADR-0001 — مالکیت state، مرز مسیرها و مرز اعتماد

**وضعیت:** Proposed (فاز ۰) · **نویسنده:** تیم بیرونی ۴ — گیت (QA) · **بازبین‌های تصمیم:** تیم STATE، تیم RUN، یکپارچه‌ساز (عامل A)
**تاریخ:** 2026-10-16 · **مبنای شواهد:** `docs/audit/findings-ledger.md` — CORE-PERSIST-001/002/003/004، MRT-05، MRT-03، EDT-PATH-002، WEBCLI-06، C1-2

## زمینه

ممیزی نشان داد سه نوع مرز در پروژه یا وجود ندارد یا فقط به‌عادت رعایت می‌شود: (۱) چند مؤلفه بدون قفل و بدون مالک واحد روی همان state می‌نویسند (دو پردازه، فایل temp ثابت، update گم — CORE-PERSIST-002)؛ (۲) مسیرها در چند نقطه ساخته می‌شوند و confinement به preflight symlink تکیه دارد (EDT-PATH-002: race مسیر را دور می‌زند؛ WEBCLI-06: سروِ symlink بیرونی)؛ (۳) مرز بین «کد ادمین»، «کد تولیدشدهٔ مدل» و «میزبان» هیچ‌جا صریح نوشته نشده (MRT-03: کد تولیدی بدون sandbox با دسترسی کاربر اجرا می‌شود؛ C1-2: اسکریپت سایت تولیدی نباید به کوکی/تنظیمات ادمین برسد). بدون ADR، هر فیکس این مرزها را به شیوهٔ خودش حل می‌کند و ناسازگاری بین‌تیمی دوباره تولید می‌شود.

## تصمیم ۱ — مالکیت state: هر فایل state دقیقاً یک مالک دارد

| State | مالک یکتا | قاعدهٔ نوشتن |
|---|---|---|
| `~/.lazarus/memory/*` (conversations/facts) | `core/memory.py` | فقط از طریق helperهای خودش؛ atomic write با temp یکتا + قفل بین‌پردازه‌ای |
| `config.json` (+ backup) | `core/config.py` | read-modify-write همیشه داخل قفل؛ temp/backup با mode `0600` پیش از محتوا (CORE-PERSIST-003) |
| پروژه‌ها و `.current` | `modules/projects.py` | انتخاب/تغییر pointer داخل critical section؛ مسیر از `engine/paths.py` |
| session / brief / confirmation | `modules/session.py` | persist فقط روی نتیجهٔ معتبر (رفع الگوی PB-02: نتیجهٔ `ok:false` ذخیره نشود) |
| proposal/blueprint | `engine/blueprint_store.py` + `proposal_engine.py` | structural validation پیش از پذیرش؛ quarantine `.broken` به‌جای crash (PB-05) |

قاعدهٔ تبعی: هیچ مؤلفه‌ای فایل state مؤلفهٔ دیگر را مستقیم بازنویسی نمی‌کند — تغییر از API مالک می‌گذرد. هر استثنا باید در همین ADR سطر بگیرد، وگرنه یافتهٔ رگرسیون است.

## تصمیم ۲ — مرز مسیرها: `engine/paths.py` تنها مرجع ساخت مسیر

1. هر مسیر workspace/output/backup از توابع `paths.py` می‌آید؛ ساخت ad-hoc با `Path(...)` در ناحیه‌های دیگر ممنوع (سنیچه با grep در بازبینی).
2. confinement نوشتن بر descriptor است، نه preflight: `openat`/`dir_fd` با `O_NOFOLLOW` برای mutationهای Editor و سروِ output (رفع کلاس race در EDT-PATH-002 و WEBCLI-06)؛ preflight فقط هشدار زودهنگام است، نه دفاع.
3. canonicalization یکتا برای هر spelling مسیر (درس ISA-PATH-004): یک canonicalizer مشترک، پیش از هر validate/mutation.

## تصمیم ۳ — مرز اعتماد سه‌ناحیه‌ای

| ناحیه | نمونه | قدرت | ممنوعیت |
|---|---|---|---|
| A — ادمین | سرور `web/app.py`، قالب‌های ادمین | authenticated، دسترسی به state و کلید | — |
| B — سایت تولیدی | origin دوم output (الگوی `create_output_app`) | فقط فایل‌های استاتیک سرو‌شده | هیچ دسترسی به کوکی/CSRF/API ادمین؛ CSP `connect-src 'none'`؛ بدون شبکه به مقصد دلخواه |
| C — میزبان | processes که executor/runtime می‌سازند | فقط داخل sandbox | هیچ دسترسی پیش‌فرض به fs میزبان، credential و شبکهٔ باز (پاسخ P0 دفتر: MRT-03؛ اثبات: جریان ۱ و ۴ برنامهٔ E2E) |

قاعدهٔ عبور: انتقال anything بین ناحیه‌ها فقط از دروازهٔ صریح (مسیر validate‌شدهٔ `paths.py` بین B→A؛ sandbox برای C) انجام می‌شود. iframe ادمین فقط مبدأهای خود ادمین را مجاز می‌داند (الگوی `admin_frame_origins`).

## پیامدها

- **مثبت:** فیکس‌های CORE-PERSIST/MRT/EDT/WEBCLI به‌جای پچ‌های پراکنده، روی یک نقشهٔ مرز پیاده می‌شوند؛ E2E جریان ۳ می‌تواند همین جدول‌ها را رفتاری اثبات کند؛ بازبینی PRها یک چک‌لیست مرزی پیدا می‌کند.
- **هزینه/ریسک:** تغییرات مسیر-محور ممکن است کد موجود را مجبور به مهاجرت کند؛ descriptor-safe بودن در ویندوز محلی کارفرما رفتار متفاوت دارد (fallback مستند لازم).sandbox کامل ناحیهٔ C خارج از توان یک PR است و به برنامهٔ زیرساختی (container) وابسته است — تا آن زمان limitation صادقانه مستند می‌شود (الگوی WEBCLI-09).

## سازگاری و اثبات

| تصمیم | اثبات ایستا | اثبات پویا |
|---|---|---|
| ۱ | تست مالکیت: هر مسیر write در `src/` به helper مالک برسد | جریان ۳ (چند worker) |
| ۲ | grep صفر `Path(` ad-hoc در نواحی حساس؛ تست race descriptor | جریان ۴ + پروب symlink |
| ۳ | تست CSP/کوکی/origin موجود + تازه‌ها | جریان ۱، ۲ و ۴ |

هر تغییر نقض‌کنندهٔ این ADR باید یا ADR جدید با دلیل بیاورد یا رد می‌شود؛ رد به‌دلیل نقض مرز، نهایی است (هم‌تراز با اختیار گیت QA).
