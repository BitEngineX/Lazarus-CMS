# `src/lazarus/core/atomic.py`

> به‌روزرسانی STATE · CORE-PERSIST-002 · PR: agent/state/cp002-atomic-lock · 2026-10-16

## شناسنامه
| ویژگی | مقدار |
|---|---|
| نقش | دو primitive مشترک ماندگاری امن: نوشتن اتمی با temp یکتا + قفل فایلی بین‌پردازه‌ای re-entrant |
| مصرف‌کنندگان | `core/memory.py` (save_message/save_fact/clear)، `core/config.py` (__init__/save) — مهاجرت تدریجی بقیهٔ state writers (projects.write_json، paths tempها) در PRهای بعدی |

## API
- `atomic_write_text(path, text)` — `tempfile.mkstemp` در همان دایرکتوری (پسوند `.json.tmp` یکتا؛ تولید با 0600)، نوشتن، `os.replace`؛ در هر BaseException پاک‌سازی temp و re-raise. نیمهٔ مقاوم به خطای CORE-PERSIST-002 حتی برای writerهای بدون قفل.
- `FileLock(path)` — قفل re-entrant per-thread روی `<path>.lock` با `fcntl.flock(LOCK_EX)`؛ در نبود fcntl (ویندوز) فقط قفل پردازه‌ای (شکاف exception همچنان بسته می‌شود؛ lost-update فقط روی POSIX بسته می‌شود). ساختار: `_open_gate` فقط open/close را سری می‌کند و flock بیرون گیت می‌گیرد تا دو thread هم‌پردازه روی flock بلوک شوند بدون قفل‌شدگی گیت؛ شمارندهٔ depth در `threading.local` برای re-entrancy (الزام: `Config._migrate` درون `__init__` خودش `save` صدا می‌زند).

## قواعد مصرف
- هر read-modify-write باید کل خواندن/جهش/جایگزینی را زیر یک `FileLock` بپوشاند؛ قفل فقط برای نوشتن اتمیِ بدون خواندن الزامی نیست.
- fsync/durability برق عمداً خارج است (RISK-UNVERIFIED-002، تأییدنشده).
- فایل‌های `.lock` با 0600 ساخته می‌شوند؛ حذف آن‌ها جایی انجام نمی‌شود (دائمی و بی‌ضرر).
