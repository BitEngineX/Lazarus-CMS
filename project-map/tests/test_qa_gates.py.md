# مستند کامل فایل `tests/test_qa_gates.py`

> افزوده‌شده در فیکس TDC-01 (تیم بیرونی ۴ — گیت QA) · مبنای: main @ b76f28e+ · 2026-10-16

## ۱) شناسنامه

| ویژگی | مقدار |
|---|---|
| مسیر | `tests/test_qa_gates.py` |
| تعداد خطوط | ۶۲ خط |
| نوع فایل | Python — ماژول تست pytest (نگهبان سیاست) |
| نقش یک‌خطی | نگهبان ممنوعیت جهانی xfail و سیاست XPASS=شکست (رفع یافتهٔ ممیزی TDC-01 / [S06]) |

## ۲) جایگاه در معماری

این فایل گیت فرآیندی است، نه تست رفتاری محصول: بازگشتِ حالت fail-open که ممیزی در `tests/test_web_security.py:102-106` یافت (مارکر منقضی `xfail(strict=False)` روی قفل خروج کلید، XPASS با exit صفر) را در دو لایه ناممکن می‌کند — (۱) سیاست `xfail_strict = true` در `pyproject.toml` را پین می‌کند تا هر XPASS سوت را قرمز کند؛ (۲) صفر بودن مصرف xfail در کل `tests/` و `src/` را قفل می‌کند تا «تست موقتاً خاموش» اصلاً زبانی که CI بتواند بگوید نباشد. حذف یا تضعیف این فایل بدون تأیید QA در بازبینی، نقض قرارداد گیت است.

## ۳) وابستگی‌ها

| واردشده | از کجا | برای چه |
|---|---|---|
| `re`, `pathlib.Path` | stdlib | الگوی مصرف xfail و پویش فایل |
| `_load_pyproject` | `tests/test_web.py:419` | parser مشترک pyproject (tomllib در 3.11+، tomli backport زیر آن — همان الگوی `test_web.py`؛ سازگار با ماتریس CI 3.10/3.12) |

## ۴) تست‌ها

| نام | روش | چه چیزی را قفل می‌کند |
|---|---|---|
| `test_pyproject_declares_xfail_strict` | خواندن TOML و assert `tool.pytest.ini_options.xfail_strict is True` | نیمهٔ CI پروب ممیزی TDC-01: `pytest -q` در ci.yml با همین ini کار می‌کند؛ حذف سیاست = قرمز با پیام روشن |
| `test_no_xfail_markers_remain_in_the_repo` | پویش regex `pytest.mark.xfail` / `pytest.xfail(` روی `tests/**/*.py` و `src/**/*.py`؛ فایل خودش مستثناست | نیمهٔ سوئیت: بازتولید «1 xpassed با exit 0» فقط با بازگشت مارکر ممکن است و اینجا به قرمزی collection تبدیل می‌شود |

## ۵) بازبینی سخت‌گیرانه

- استثنای خود-فایل: مارکرِ افزوده‌شده در `test_qa_gates.py` خودش دیده نمی‌شود؛ پوشش آن بازبینی دو-لایه است و اثرش با `xfail_strict` هم محدود می‌ماند.
- regex عمداً فقط دو شکل API رسمی را می‌گیرد؛ رشتهٔ متنی حاوی واژهٔ xfail در کامنت‌ها یافتهٔ مثبت کاذب نمی‌سازد.
- پویش fs سبک است (~۱۰۰ فایل، خواندن متنی) و به شبکه/کال بیرونی وابسته نیست — دروازهٔ آفلاین حفظ شده.

## ۶) اتصال‌ها

- `pyproject.toml` (خط `xfail_strict`) و `.github/workflows/ci.yml` (کامنت سیاست روی step pytest) — سه‌گانهٔ TDC-01: مارکر حذف + سیاست config + نگهبان.
- `docs/audit/findings-ledger.md` ردیف ۷ و `docs/audit/subreports/06-tests-packaging-ci.md` TDC-01 — مرجع شواهد.
- `tests/test_web_security.py` — قفل ۴ که این فایل از fail-open بودن نجات می‌دهد.
