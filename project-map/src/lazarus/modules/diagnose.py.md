# project-map — src/lazarus/modules/diagnose.py

ماژول خودتشخیصی پس از build («دکترِ بیلد»)، افزودهٔ ۵٫۱۶٫۰ (SELF-HEAL-FE-013، PR #75).

## نقشه

| بخش | محل | رفتار |
|---|---|---|
| ورودی واحد | `diagnose(project, *, job=None, backend=True)` | گزارش `{ok, backend, frontend, findings}`؛ pipeline با `backend=False` صدا می‌زند (گیت converge قبلا import را بسته) و caller مستقل امتحان کامل می‌گیرد. |
| بکاند | `runtime.import_check` | همان پروب واقعیِ بوت (`from backend.app import create_app`؛ traceback عیناً در detail). |
| فرانت‌اند | `toolchain.has_real_frontend` | سه حالت dist: نبود index / تک‌سند بدون bundle (عین باندل مالک) / واقعی (bundle یا صفحهٔ دوم). |
| بایگانی | `_file_finding` | هر یافتهٔ سخت یک ورودی open در `program["todo"]` با `check` یکتا (`backend-imports` / `frontend-pages`)، section=diagnosis؛ ورودی تکراری بسته است — اجرای دوباره انباشت نمی‌کند؛ program.json فقط در تغییر واقعی بازنویسی می‌شود. |
| مکان‌یابی برای repair | `_backend_findings` | آخرین فریم `File "..."` قبل از exception → مسیر نسبی به src تا `_locate` فایل را پیدا کند؛ یافته بدون فایل هم بایگانی می‌شود (repair صادقانه skip می‌کند). |
| سیم‌کشی | `toolchain.build` پیش از publish | مرحلهٔ `diagnosis` ثبت می‌شود؛ شکستش publish را می‌بندد. تست‌ها: `tests/test_post_build_diagnose.py` (۵ پروب). |
