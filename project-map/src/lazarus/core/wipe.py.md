# مستند کامل فایل `src/lazarus/core/wipe.py`
> افزودهٔ نگاشت — درخواست مالک «دستور حذف کامل» · PR #76 · کامیت e462484 · نسخه 5.17.0

## ۱) شناسنامه

| ویژگی | مقدار |
|---|---|
| مسیر نسبی | `src/lazarus/core/wipe.py` |
| تعداد خطوط | ۲۹۶ خط |
| نوع فایل | Python — منطق دستور factory-reset |
| جایگاه در پکیج | مقصد dispatch «wipe» در `lazarus.__main__` |
| نقش یک‌خطی | برنامه‌ریزی/رفض/تأیید/حذفِ همهٔ state لازاروس تا نصبِ بعدی بکر شروع شود |

## ۲) جایگاه در معماری

تنها ماژولی که شغلش «بی‌اثر کردن کار بقیهٔ ماژول‌ها» است. سرشماری state پیش از نوشتن حتی یک خط انجام شد و خروجی‌اش مستقیماً به امضای ماژول شده است: `~/.lazarus/config.json` (username، password_hash، `secret_key` امضای کوکی نشست، کلیدهای API، `credential_epoch` + هم‌خانواده‌های `.broken`/`.lock`/`.tmp`)، `memory/` (گفتگو/facts)، `guard.json` و `guard-global.json` (نرخ‌سنج web)، `engine/` و `projects/` (state ساخت) — و بیرون از home، چهار نام آرتیفکت داخل خودِ سایت‌های ساخته‌شده (`.lazarus/` ژورنال ادیتور و repair_state، `.lazarus-publish.json`، `.lazarus-serve.json`، `.lazarus-serve.log`). ابطال کوکی مرورگرهای قدیمی به‌صورت مشتق‌شده اتفاق می‌افتد: کوکی با `secret_key` داخل config امضا شده و حذف فایل یعنی کلید بعدیِ نصب، تازه است و امضای همهٔ کوکی‌های قبلی می‌شکند (سازوکار WEBCLI-05، یک سطح قوی‌تر — خود کلید دیگر وجود ندارد).

## ۳) ثابت‌ها

| نام | مقدار | نقش |
|---|---|---|
| `SITE_ARTIFACT_NAMES` | `(".lazarus", ".lazarus-publish.json", ".lazarus-serve.json", ".lazarus-serve.log")` | تنها نام‌هایی که `--deep` می‌شناسد — دقیق، نه الگوی باز |
| `_PRUNE_DIRS` | `node_modules`، `.git`، `__pycache__`، `venv`، `.venv`، `.tox`، کش‌ها، `dist`، `build` | جایی که آرتیفکت ما نیست؛ پیمایش داخل آن‌ها هدر می‌رود |
| `PACKAGE_NAME` | `"lazarus-cms"` | فرمان `--uninstall` |

## ۴) توابع کلیدی

### `lazarus_home()` / `override_workspace()`
محل state؛ اولی `Path.home()/.lazarus` (تحت `$HOME`)، دومی فقط وقتی `LAZARUS_WORKSPACE` ست شده باشد.

### `_is_unsafe(path) -> str | None`
نگهبان قراردادی: روی مسیر resolve‌شده، ریشهٔ فایل‌سیستم، خودِ home و هر بالادستِ home را رد می‌کند (پیام صریح) — fail-closed روی خطای resolve.

### `collect_targets(deep_roots) -> list[(Path, label)]`
پلن حذف: home (اگر هست) + workspace خارج از home + یافته‌های `--deep`؛ برچسب home با `_home_label` **محتویات واقعی** را نام می‌برد (تا ۱۰ مورد) تا dry-run صادقانه باشد؛ dedupe با مسیر رشته‌ای.

### `collect_deep(root)`
پیمایش `os.walk` بدون تعقیب symlink، هرس `_PRUNE_DIRS`، هر دایرکتوری/فایلی که نامش دقیقاً عضو `SITE_ARTIFACT_NAMES` است هدف است ولی داخلش پیمایش نمی‌شود؛ ریشه‌ای که خودش نام آرتیفکت باشد همان یک مسیر برمی‌گردد.

### `_remove(path, stats)` / `_tree_stats(path)`
حذف symlink/فایل/درخت با شمارش فایل/دایرکتوری/بایت (best-effort)؛ خطای هر هدف جدا گرفته می‌شود و در پایان گزارش + exit 1.

### `_pip_uninstall()`
`[sys.executable, -m, pip, uninstall, -y, lazarus-cms]` فقط پس از پاک شدن state؛ خطای OSError ← دستور دستی.

### `run(dry_run, assume_yes, deep_roots, uninstall) -> int`
قرارداد کامل: پلن ← رفض unsafe (exit 2) ← dry-run (exit 0 بدون حذف) ← تأیید تعاملی «تایپ WIPE» (abort ← exit 1، EOF/Ctrl+C هم abort) ← حذف ← گزارش فارسی‌چینِ «قرارداد نصب تازه» ← `--uninstall` اختیاری.

## ۵) تصمیم‌های امنیتی/اعتماد

- **فقط stdlib** — هیچ import از flask/web؛ پاک‌سازی باید حتی وقتی بسته نیمه‌حذف/خراب است کار کند.
- **رفض سخت مسیر خطرناک** پیش از هر حذف؛ نه prompt، نه استثنا — exit 2.
- **پیش‌فرض تعاملی** — بدون `--yes` هیچ حذفی بدون تایپ WIPE رخ نمی‌دهد؛ `--dry-run` همیشه بی‌خطر است.
- هشدار مستند در README: قبل از wipe سرور در حال اجرا بسته شود (نویسندهٔ زنده می‌تواند بعد از حذف فایل‌ها دوباره بنویسد).

## ۶) آزمون‌ها

`tests/test_wipe.py` (۱۲ پروب، همه با home جعلی): dry-run بدون حذف + نام‌بردن config.json در پلن؛ اجبار تأیید (پاسخ «no» ← exit 1 بدون حذف)؛ پذیرش «WIPE»؛ حذف کامل؛ **نصب بکر** — `Config()` بعد از wipe باید first-run با secret_key تازه و api.key خالی باشد؛ حذف workspace override؛ رفض `/` به‌عنوان هدف؛ `--deep` دقیقاً چهار نام را بردارد و کد سایت (`backend/app.py`، `keep.txt`، `node_modules`) را نگه دارد؛ `--uninstall` دقیقاً فرمان pip درست را صدا بزند؛ پارس CLI هم برای wipe و هم فلگ‌های legacy؛ `main()` واقعی با argv جعلی مسیر wipe را برود.
