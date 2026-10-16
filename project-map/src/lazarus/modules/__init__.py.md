# مستند کامل فایل `src/lazarus/modules/__init__.py`

> تولیدشده در بازبینی عمیق ۴-عاملی LAZARUS · commit 00c699e · tag v5.13.3 · 2026-10-16

## ۱) شناسنامه

| ویژگی | مقدار |
|---|---|
| مسیر کامل | `src/lazarus/modules/__init__.py` |
| تعداد خطوط واقعی | ۲۰ (`wc -l` راستی‌آزمایی شد) |
| نوع فایل | Python — `__init__` پکیج؛ فقط docstring، بدون حتی یک خط کد اجرایی |
| جایگاه در پکیج | ریشهٔ `lazarus.modules` — والد ۱۰ ماژول: `projects`، `session`، `executor`، `jobs`، `toolchain`، `runtime`، `runtime_agent`، `repair`، `budget`، `quickbuild` (+ `live_edit`) |
| نقش یک‌خطی | بیانیهٔ هویت و قرارداد import پکیج: «لایهٔ CMS بین چت‌باکس و موتور» + تعهد صریح به **عدم re-export** برای سبک‌ماندن import |

## ۲) جایگاه در معماری

این فایل مرز مفهومی دو ناحیه را تعریف می‌کند: `lazarus.engine` «چگونه proposal/blueprint/program بنویسد» می‌داند اما هیچ چیز دربارهٔ پروژه، thread یا درخواست وب نمی‌داند؛ `lazarus.modules` همان لایهٔ CMS است که دور موتور اضافه می‌شود و `web/app.py` از طریق آن با موتور حرف می‌زند. عملکرد اجرایی‌اش عمداً صفر است: هیچ نمادی re-export نمی‌شود تا `import lazarus.modules.projects` (یا هر تستی که فقط یک slug می‌خواهد) مجبور نباشد زنجیرهٔ `session → executor → engine` را — که چند صد میلی‌ثانیه هزینهٔ import دارد — بپردازد (docstring ۱۶–۱۹). یعنی این فایل یک قرارداد منفی (anti-feature) را قفل می‌کند: «پکیجِ ماژول‌ها یک API نقطه‌ای (hub) نیست»؛ هر مصرف‌کننده باید زیرماژول مشخص را import کند. اجرای این فایل در هر importی از هر زیرماژول اتفاق می‌افتد (مثل `tests/test_session.py:24` و `src/lazarus/web/app.py:18`) و هزینه‌اش فقط parse یک docstring است.

## ۳) وابستگی‌ها

| واردشده | از کجا | دقیقاً برای چه |
|---|---|---|
| — (هیچ) | — | فایل هیچ importی ندارد — این خودش تصمیم معماری است: با از-پیش-import-نکردن چیزی، هزینهٔ زنجیرهٔ session/executor/engine فقط به‌ازای مصرف‌کنندهٔ واقعی پرداخت می‌شود |

ارجاع‌های مفهومی docstring (بدون import واقعی): `lazarus.engine` (خط ۴) و هفت زیرماژولِ فهرست‌شده (خطوط ۸–۱۴).

## ۴) ثابت‌ها و متغیرهای سطح ماژول

| نام | نوع | مقدار/پیش‌فرض | نقش و اثر |
|---|---|---|---|
| `__doc__` | `str` | متن خطوط ۲–۲۰ | تنها محتوای فایل؛ بیانیهٔ هویت لایه + فهرست نقش ماژول‌ها + توجیه عدم re-export |
| هر ثابت/متغیر دیگر | — | — | **وجود ندارد** — حتی `__all__` تعریف نشده (سازگار با سیاست «nothing is re-exported») |

## ۵) کلاس‌ها و توابع

هیچ کلاس، تابع، متد یا کد اجرایی در این فایل وجود ندارد (کل فایل = docstring). فهرست نقش‌های هفت‌گانهٔ docstring — سندِ راهنمای پکیج:

| ماژول (docstring خط) | نقش اعلام‌شده |
|---|---|
| `projects` (۸) | «where one site lives on disk» — محل سکونت هر سایت روی دیسک |
| `session` (۹) | «the conversation, as a state machine» — گفت‌وگو به‌عنوان ماشین حالت |
| `executor` (۱۰) | «running a compiled program, one instruction at a time» — اجرای برنامهٔ کامپایل‌شده، دستور‌به‌دستور |
| `jobs` (۱۱) | «a background thread and the progress a page can poll» — thread پس‌زمینه و پیشرفتِ قابل poll برای صفحه |
| `toolchain` (۱۲) | «venv, pip, npm, build, publish» |
| `runtime` (۱۳) | «serve.py, the import smoke test, start/stop of the built site» |
| `repair` (۱۴) | «turning a real failure back into a corrected file» |

نکتهٔ دقت‌سنجی: این فهرست، نمای ۵.۱۰–۵.۱۲ پکیج است؛ در 5.13.3 ماژول‌های `runtime_agent`، `budget`، `quickbuild` و `live_edit` نیز موجودند اما در docstring نیامده‌اند (همان نقیصه‌ای که `project-map/README.md.md:69` برای README ثبت کرده — «فهرست ناقص»). نادرست نیست؛ نقشهٔ قدیمی است.

## ۶) پوشش ترتیبی فایل

| خطوط | چه چیزی هست | چرا لازم است |
|---|---|---|
| ۱ | باز کردن `"""` | آغاز docstring ماژول |
| ۲–۶ | «لایهٔ CMS بین چت‌باکس و موتور» + مرز با `lazarus.engine` + جملهٔ «these modules are what a CMS adds around it» | تعریف هویت لایه |
| ۷–۱۵ | جدول متنی هفت ماژول و نقش تک‌خطی هر یک | نقشهٔ راهنمای پکیج برای خواننده |
| ۱۶–۱۹ | قرارداد «Nothing is re-exported here» + استدلال هزینهٔ import زنجیرهٔ `session→executor→engine` و مثال «تستی که فقط slug می‌خواهد» | توجیه فنی سیاست import سبک؛ جلوگیری از اضافه‌شدن re-export در آینده |
| ۲۰ | بستن `"""` | پایان فایل |

پوشش: خط ۱ تا ۲۰، بدون شکاف.

## ۷) بازبینی سخت‌گیرانه

1. **__init__.py:۸–۱۴ — فهرست ماژول‌ها از تاریخ مانده:** چهار ماژول موجود در 5.13.3 (`runtime_agent`، `budget`، `quickbuild`، `live_edit`) در نقشهٔ docstring غایب‌اند؛ خوانندهٔ تازه از همین سند شناخت پکیج را شروع می‌کند و نیمی از محتوا را نمی‌بیند. بدهی مستنداتی، نه کد.
2. **__init__.py:۱۶–۱۹ — ادعای «چند صد میلی‌ثانیه» بدون سنجه:** هزینهٔ import زنجیره به‌عنوان انگیزهٔ سیاست ذکر شده اما عدد در ریپو سنجه ندارد؛ سیاست درست است (هر زیرماژول importهای خودش را دارد و رفتار با import تنبل درون‌تابعی تقویت می‌شود — مثلاً `repair.py:140/404/476`، `toolchain.py:235/377/662`)، فقط ادعای کمیِ آن «نامشخص» است.
3. **ریسک نقض قرارداد در آینده:** هیچ تستی «خالی‌بودن این پکیج» را قفل نکرده (Grep: تستی که `dir(lazarus.modules)` یا `__all__` را ببیند وجود ندارد)؛ یک re-export سادهٔ آینده می‌تواند بی‌هشدار هزینهٔ import همهٔ مصرف‌کنندگان سبک (`projects`-only) را برگرداند. قرارداد فقط در docstring زندگی می‌کند.
4. **غیر-کد بودن مطلق:** هر خطای syntax در سایر ماژول‌ها از این فایل عبور نمی‌کند (چیزی را import نمی‌کند) — یعنی این فایل خودش هیچ ریسکی ندارد؛ «یافت نشد» برای باگ/لبه/امنیت/کارایی.
5. **TODO/FIXME:** یافت نشد.

## ۸) اتصال‌ها

**چه کسانی این فایل را اجرا/مصرف می‌کنند** (Grep در `src/` و `tests/` — هر importی از زیرماژول، این `__init__` را هم اجرا می‌کند):
- `src/lazarus/web/app.py:18` — `from ..modules import jobs, session as chat_session` (درگاه وب به پکیج).
- تمام importهای درون‌پکیجی (`from .executor import ...`، `from .repair import Repair`، `from .budget import StageBudget`، …) هر یک بار اجرای این فایل را تحمیل می‌کنند — که صفر است.
- tests (نمونه‌های مستقیم پکیج): `test_session.py:24`، `test_executor.py:20`، `test_runtime_repair.py:29-30`، `test_stop_signal.py:25`، `test_retry_visibility.py:27/277`، `test_quick_stage_notes.py:24`، `test_fastmode_fc.py:26`، `test_gate_vocabulary.py:28`، `test_web.py:597/624/656/732/820/836/849-850/865`، `test_shared_tools.py:58`، `test_cleanup.py:12`، `test_fast_mode_ui.py:140`، `test_extract.py:14`، `test_executor_gates.py:21` — الگوی مشترک: import زیرماژولِ مشخص، نه نماد از پکیج (قرارداد docstring در عمل رعایت می‌شود).
- `src/lazarus/modules/__init__.py:18` — خودِ docstring مثال `import lazarus.modules.projects` را می‌زند.
- سند تحلیل: `project-map/README.md.md:69` ناقص‌بودن همین فهرست را مستقل ثبت کرده است.

**این فایل چه چیزهایی را مصرف می‌کند** (باز): هیچ — نه import، نه re-export، نه side effect.
