# مستند کامل فایل `tests/test_packaging_gate.py`

> افزودهٔ تیم بیرونی ۴ — گیت · شاخهٔ `agent/qa/tdc-04-05-package-gate` · 2026-10-16 · یافته‌های TDC-04 (ردیف ۴۳) و TDC-05 (ردیف ۴۴)

## ۱) شناسنامه

| ویژگی | مقدار |
|---|---|
| مسیر | `tests/test_packaging_gate.py` |
| تعداد خطوط واقعی | ۱۳۰ (خط ۱ تا ۱۳۰) |
| نوع فایل | Python — ماژول تست pytest (گیت نگهبانی ساختاری CI/بسته‌بندی) |
| جایگاه در پکیج | لایهٔ تست؛ هم‌خانوادهٔ گیت‌های نگهبانی (`test_qa_gates.py`، `test_syntax_compat.py`) اما فایل جدا برای واحد بازبینی مستقل TDC-04/05 |
| نقش یک‌خطی | قفل ساختاری گیت آرتیفکت: job `package` در CI نباید حذف شود، اکشن‌ها باید SHA-pین بمانند، نصب‌ها باید با constraints قفل شوند، لایسنس باید SPDX بماند |

## ۲) چرایی وجود

pytest با `pythonpath=["src"]` درخت کاری را می‌بیند، پس omission بسته‌بندی (فایلی که به wheel نرسیده) برایش نامرئی است — همین شکاف TDC-05 بود. این فایل خودِ گیت را قفل می‌کند تا مثل `xfail_strict` یک‌روزه بی‌صدا حذف نشود: هفت تست، همه آفلاین و فقط خوانندهٔ فایل‌های tracked (ci.yml، constraints، pyproject، .gitignore).

## ۳) هفت تست

| تست | چه چیزی را قفل می‌کند |
|---|---|
| `test_ci_actions_are_pinned_to_commit_shas` | هر `uses:` باید `@<40-hex>` باشد (TDC-04) — تگ متغیر یعنی اکشن retag‌شده می‌تواند رفتار CI را عوض کند |
| `test_ci_runs_the_package_gate` | job `package` با build/twine --strict/venv تازه/wheel/lazarus --version/Resource smoke حضور دارد (TDC-05) |
| `test_ci_installs_are_locked_by_the_constraints_file` | هیچ `pip install` در ci.yml بدون `-c requirements/ci-constraints.txt` نیست |
| `test_constraints_pin_every_version_the_suite_depends_on` | هر مدخل constraints `name==version` دقیق است؛ flask/requests/pytest/build/twine/werkzeug/jinja2/urllib3 حضور دارند |
| `test_pyproject_license_is_spdx_expression_with_license_files` | `license == "MIT"` رشته‌ای + `license-files` حاوی LICENSE (باقی‌ماندن مهاجرت PEP 639، دِدلاین ۲۰۲۷) |
| `test_build_backend_supports_the_spdx_license_form` | کف `setuptools>=77` در build-system.requires |
| `test_build_artifacts_are_gitignored` | `dist/` و `build/` در .gitignore — آرتیفکت هرگز commit نمی‌شود |

## ۴) نکته‌های نگهداری

- import tomllib با گارد `try/except → tomli` (سازگار 3.10؛ dev extra آن را می‌آورد).
- اگر نام job یا مسیر constraints عوض شود، این فایل عمداً قرمز می‌شود — تغییرش باید در همان PR مستند شود؛ این «دردِ عمدی» خودِ گیت است.
- هیچ تستی آرتیفکت build نمی‌کند (سریع و آفلاین می‌ماند)؛ build واقعی وظیفهٔ job `package` در CI است.
