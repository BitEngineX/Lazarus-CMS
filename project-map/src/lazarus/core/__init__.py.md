# مستند کامل فایل `src/lazarus/core/__init__.py`

> تولیدشده در بازبینی عمیق ۴-عاملی LAZARUS · commit 00c699e · tag v5.13.3 · تاریخ 2026-10-16

## ۱) شناسنامه

| ویژگی | مقدار |
|---|---|
| مسیر کامل | `src/lazarus/core/__init__.py` |
| تعداد خطوط واقعی | ۵ خط |
| نوع فایل | پایتون — `__init__` پکیج `core` |
| جایگاه در پکیج | `src/lazarus/core/` — پکیج هستهٔ Config/Memory |
| خلاصهٔ یک‌خطی | docstring یک‌خطی «Core: Config, Memory» + re-export صریح دو کلاس `Config` و `Memory` با `__all__` |

## ۲) جایگاه در معماری

این فایل نقشهٔ ورود به لایهٔ هسته است: هر مصرف‌کننده‌ای که `from lazarus.core import Config` یا `from lazarus.core import Memory` بنویسد از همین re-export عبور می‌کند. برخلاف `modules/__init__.py` (که آگاهانه هیچ چیز re-export نمی‌کند)، این فایل صریحاً هر دو کلاس را بالا می‌کشد؛ یعنی import از `lazarus.core` بلافاصله `config.py` و `memory.py` را اجرا می‌کند (هر دو سبک‌اند و صرفاً stdlib + مسیرها می‌خوانند، پس هزینهٔ import ناچیز است). در پایپ‌لاین chat→…→website، Config/Memory وابستهٔ همهٔ لایه‌هاست: `__main__.py` و `web/app.py` و `session.py` همگی از core شروع می‌کنند. مالکیت این فایل فقط «سطح API عمومی پکیج core» است.

## ۳) وابستگی‌ها (import ها)

| واردشده | از کجا | دقیقاً برای چه |
|---|---|---|
| `Config` | `src/lazarus/core/config.py` (relative: `.config`) | re-export به‌عنوان API عمومی core (خط ۲) |
| `Memory` | `src/lazarus/core/memory.py` (relative: `.memory`) | re-export به‌عنوان API عمومی core (خط ۳) |

هیچ import دیگری (حتی stdlib) در فایل نیست.

## ۴) ثابت‌ها و متغیرهای سطح ماژول

| نام | نوع | مقدار/پیش‌فرض | نقش و اثر |
|---|---|---|---|
| `__doc__` | str | `"Core: Config, Memory"` (خط ۱) | توصیف پکیج؛ نقش مستنداتی |
| `__all__` | list[str] | `["Config", "Memory"]` (خط ۵) | تعریف سطح API عمومی؛ `from lazarus.core import *` فقط همین دو نام را می‌آورد؛ ابزار lint هم به آن اتکا می‌کنند |

هیچ ثابت دیگری وجود ندارد.

## ۵) کلاس‌ها و توابع

هیچ کلاس/تابعی در این فایل تعریف نشده است — فقط دو import و یک `__all__`. کلاس‌های `Config` و `Memory` در فایل‌های مادر مربوطه (config.py و memory.py) مستند شده‌اند.

## ۶) پوشش ترتیبی فایل

| خطوط | چه چیزی هست | چرا لازم است |
|---|---|---|
| ۱ | docstring `"Core: Config, Memory"` | معرفی محتوای پکیج |
| ۲ | `from .config import Config` | بالا کشیدن کلاس Config به سطح `lazarus.core` |
| ۳ | `from .memory import Memory` | بالا کشیدن کلاس Memory به سطح `lazarus.core` |
| ۴ | خط خالی | قالب‌بندی |
| ۵ | `__all__ = ["Config", "Memory"]` | تعریف API عمومی پکیج |

پوشش: خط ۱ تا ۵ کامل.

## ۷) بازبینی سخت‌گیرانه

- **تفاوت سبک با `modules/__init__.py`:** اینجا re-export انجام می‌شود و آنجا صریحاً ممنوع اعلام شده است («Nothing is re-exported here»). توجیهش هزینهٔ import است: config+memory سبک‌اند و re-exportشان بی‌هزینه، درحالی‌که chain modules→engine چند صد میلی‌ثانیه import می‌کشد. ناسازگاری نیست اما خوانندهٔ جدید را در برابر پرسش «چرا یکی export می‌کند دیگری نه؟» بدون راهنما رها می‌کند — پیام فقط در docstring فایل modules آمده.
- **اثر جانبی import:** `from lazarus.core import Config` پوشهٔ `~/.lazarus/` را نمی‌سازد (سازندهٔ Config است که می‌سازد)، پس import اینجا side-effect دار نیست — سالم.
- **کد مرده / TODO / FIXME / ریسک امنیتی/کارایی:** یافت نشد.

## ۸) اتصال‌ها

- **چه چیزی آن را import می‌کند:** با Grep تأیید شد `from lazarus.core import Config` در `src/lazarus/__main__.py` و `src/lazarus/web/app.py` و `src/lazarus/engine/lib.py` (جایی که قفل Memory لازم است) استفاده می‌شود؛ همچنین `from lazarus.core import Memory` در همین فایل‌ها و `src/lazarus/modules/session.py`. برخی فایل‌ها مستقیم `from lazarus.core.config import Config` می‌نویسند و از این `__init__` عبور نمی‌کنند.
- **این فایل چه چیزی را import می‌کند:** فقط `core/config.py` و `core/memory.py` (دو همسایهٔ مستقیم).
