# مستند کامل فایل `requirements/ci-constraints.txt`

> افزودهٔ تیم بیرونی ۴ — گیت · شاخهٔ `agent/qa/tdc-04-05-package-gate` · 2026-10-16 · یافتهٔ TDC-04 (ردیف ۴۳ دفتر)

## ۱) شناسنامه

| ویژگی | مقدار |
|---|---|
| مسیر | `requirements/ci-constraints.txt` |
| نوع فایل | pip constraints file (مصرف با `pip install -c`) |
| مصرف‌کننده | هر `pip install` در `.github/workflows/ci.yml` (jobهای `test` و `package`) + گیت ساختاری `tests/test_packaging_gate.py` |
| نقش یک‌خطی | قفل دقیق نسخهٔ وابستگی‌های CI تا دو build از یک commit درختِ وابستگی یکسانی را تمرین کنند |

## ۲) قراردادها و تصمیم‌های ثبت‌شده

- **دامنهٔ قفل (عمدی، سند شده در سربرگ خود فایل):** وابستگی‌های runtime و ترانزتیوهایشان (flask/requests stack) چون رفتار runtime که suite به آن وابسته است را حمل می‌کنند؛ build/twine در سطح direct چون قرارداد `twine check --strict` خودِ گیت است.
- **hash-pinning عمداً به تعویق افتاد:** exact pins + SHA-pinned Actions امروز گیت تکرارپذیر و بازبینی‌پذیر می‌دهد؛ hashها هر bump وابستگی را سخت می‌کنند — تصمیم به مالک واگذار و در بدنهٔ PR ثبت شده است (شفاف‌سازی انحراف از «lock+hash» ledger).
- **قاعدهٔ بامپ:** نسخه در این فایل با bump رِنج در pyproject.toml همگام می‌شود؛ هرگز CI بالای نسخهٔ بازبینی‌شده شناور نمی‌ماند.
- گیت ساختاری `test_constraints_pin_every_version_the_suite_depends_on` هر مدخل را به فرم `name==version` الزام می‌کند و presence flask/requests/pytest/build/twine/werkzeug/jinja2/urllib3 را می‌سنجد.
