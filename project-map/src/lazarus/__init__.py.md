# مستند کامل فایل `src/lazarus/__init__.py`
> تولیدشده در بازبینی عمیق ۴-عاملی LAZARUS · commit 00c699e · tag v5.13.3 · 2026-10-16

## ۱) شناسنامه

| ویژگی | مقدار |
|---|---|
| مسیر نسبی | `src/lazarus/__init__.py` |
| تعداد خطوط واقعی | ۳ خط (docstring، خط خالی، ثابت) |
| نوع فایل | Python — initializer پکیج |
| جایگاه در پکیج | ریشهٔ بستهٔ `lazarus` (نصب‌شده روی PyPI با نام `lazarus-cms`)؛ اولین فایلی که با هر `import lazarus` اجرا می‌شود |
| نقش یک‌خطی | اعلام هویت بسته (docstring) و تعریف `__version__ = "5.13.3"` به‌عنوان تک‌منبع حقیقت نسخه |

## ۲) جایگاه در معماری

این فایل کوچک‌ترین عضو پکیج و لنگرگاه هویت نسخهٔ آن است. هر import از `lazarus` — از `__main__.py` و `src/lazarus/web/app.py` گرفته تا هر تست — ابتدا این فایل را اجرا می‌کند و `__version__` را در namespace پکیج می‌گذارد. در پایپ‌لاین chat→Proposal→Blueprint→ISA→ASM→executor→website نقش اجرایی ندارد، اما خروجی آن دو ردپای کاربردی دارد: (۱) دستور `lazarus --version` و بنر startup در `__main__.py` از همین ثابت می‌خوانند؛ (۲) فرایند انتشار PyPI (بامپ‌های 5.13.0→5.13.1→5.13.2→5.13.3 در worklog) با ویرایش همین یک خط انجام می‌شود، چون `pyproject.toml` نسخه را dynamic از همین attr می‌خواند. مالکیت این فایل در عمل فرایند release است، نه هیچ ماژول runtime.

## ۳) وابستگی‌ها

| واردشده | از کجا | برای چه |
|---|---|---|
| — | — | این فایل هیچ importی ندارد (فقط stdlib-no، third-party-no) |

## ۴) ثابت‌ها و متغیرهای سطح ماژول

| نام | نوع | مقدار | نقش |
|---|---|---|---|
| docstring (خط ۱) | str | `"Lazarus - AI-Powered CMS"` | هویت بسته؛ به‌عنوان `__doc__` در دسترس |
| `__version__` (خط ۳) | str | `"5.13.3"` | **تک‌منبع حقیقت نسخه** — مصرف‌کنندگان با Grep راستی‌آزمایی شد: (۱) `pyproject.toml` خط ۷–۹ و ۲۶: `dynamic = ["version"]` + `[tool.setuptools.dynamic] version = { attr = "lazarus.__version__" }` (کامنت خط ۷–۸: «packaged version و version گزارش‌شدهٔ اپ هرگز ناهمخوان نمی‌شوند»)؛ (۲) `src/lazarus/__main__.py` خط ۵ (`from . import __version__`)، خط ۲۷ (`--version` → `lazarus-cms 5.13.3`)، خط ۴۹ (بنر `v{__version__:<15}`)؛ (۳) `src/lazarus/web/app.py` خط ۱۵ (`from .. import __version__`) و خط ~۶۶۴ (`return {"version": __version__}` در endpoint نسخه)؛ (۴) `tests/test_web.py` خطوط ۳۵۹–۳۷۱ و ۴۴۰–۴۴۱ |

## ۵) کلاس‌ها و توابع

- **کلاس‌ها:** ندارد.
- **توابع:** ندارد.
- **بلوک‌های اجرایی:** فقط دو انتساب/اعلان سطح بالا (خط ۱ و ۳). هیچ `if __name__`، هیچ side-effect دیگری.

## ۶) پوشش ترتیبی فایل

| خطوط | چی هست | چرا |
|---|---|---|
| ۱ | docstring بسته `"""Lazarus - AI-Powered CMS"""` | هویت بسته؛ `__doc__` پکیج |
| ۲ | خط خالی | تفکیک |
| ۳ | `__version__ = "5.13.3"` | تک‌منبع نسخه برای pyproject/CLI/وب/تست |

## ۷) بازبینی سخت‌گیرانه

- **دو منبع حقیقت برای نسخه — رد شد:** بازبینی pyproject.toml (خطوط ۷–۹ و ۲۶) نشان داد نسخهٔ بسته dynamic و attr-محور است؛ بامپ فقط یک فایل است. ریسک ناهمخوانی وجود ندارد.
- **نوع سادهٔ str:** `__version__` یک str خام است و `packaging.version.Version` نمی‌گیرد؛ مقایسهٔ نسخه در هیچ‌جای کد انجام نمی‌شود (Grep: فقط نمایش)، پس فعلاً مشکلی ندارد؛ اگر آینده جایی مقایسه/گسترهٔ نسخه لازم شد باید پارس اضافه شود.
- **docstring تک‌خطی بدون نسخه/میتادیتا:** تعمدی و بی‌خطر؛ خطر یافت نشد.
- **TODO / کد مرده / ریسک امنیتی / ناسازگاری:** یافت نشد.

## ۸) اتصال‌ها

**چه کسی این را می‌خواند (Grep در src/ و tests/):**
- `src/lazarus/__main__.py` خط ۵: `from . import __version__` → `--version` (خط ۲۷) و بنر (خط ۴۹).
- `src/lazarus/web/app.py` خط ۱۵: `from .. import __version__` → endpoint نسخه (خط ~۶۶۴: `return {"version": __version__}`).
- `pyproject.toml` خط ۲۶: `version = { attr = "lazarus.__version__" }` (build-time).
- `tests/test_web.py` خطوط ۳۵۹–۳۷۱ و ۴۴۰–۴۴۱: assert روی مقدار نسخه در پاسخ‌های HTTP.
- هر import واسطه‌ای (`import lazarus.web.app`، `import lazarus.core.config`، …) ناخودآگاه این فایل را اجرا می‌کند.

**این چه چیزی را می‌خواند:** هیچ — فایل ورودی صرف است.
