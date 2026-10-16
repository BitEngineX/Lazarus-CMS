# مستند کامل فایل `src/lazarus/modules/runtime_agent.py`

> تولیدشده در بازبینی عمیق ۴-عاملی LAZARUS · commit 00c699e · tag v5.13.3 · 2026-10-16

## ۱) شناسنامه

| ویژگی | مقدار |
|---|---|
| مسیر کامل | `src/lazarus/modules/runtime_agent.py` |
| تعداد خطوط واقعی | ۲۱۶ (`wc -l` راستی‌آزمایی شد) |
| نوع فایل | Python (ماژول کتابخانه‌ای؛ کد مالک بیرونی که با کارت T0 ادغام شد) |
| جایگاه در پکیج | `lazarus.modules` — پس از `toolchain.build`/`quickbuild` در زنجیره؛ هم‌جوار `repair.py` و `runtime.py` |
| نقش یک‌خطی | عاملِ runtime: سایتِ دیپلوی‌شده را مثل کاربر تمرین می‌کند (GET روی هر route)، خطای 5xx/شبکه را می‌خواند، traceback را استخراج می‌کند، فایل مقصر را با مدل بازنویسی می‌کند و تا پاسخ پاک یا اتمام سقف‌ها حلقه می‌زند |

سابقهٔ منبع (برای شناسنامهٔ تاریخی): `docs/fast-mode-spec.md:54` کارت T0 — «merge کد مالک: `modules/runtime_agent.py` + wiring `toolchain.py`»؛ `prompts/agent-A-fastmode.md:20` — «مالک بیرون از تیم، `modules/runtime_agent.py` (۲۱۶ خط … MAX_ROUNDS=8، RESERVE=12)».

## ۲) جایگاه در معماری

این ماژول آخرین گامِ «اثبات» در build استاندارد است: بعد از publish، `runtime.start` و `runtime.smoke_probe`، اگر repair فعال و `ask` موجود باشد، `toolchain.build` آن را صدا می‌زند (`toolchain.py:798-832` پس از فیکس MRT-01) تا «the build succeeded» را به «the site actually works» تبدیل کند. در مود quick نیز با پوشش `_run_runtime_agent_quick` (`toolchain.py:303-354`) و سقف ۴ کال/۲۴۰ ثانیه (مطابق `engine/lib.py:657` با کلید `"runtime_agent": (4, 240)`) به‌صورت «هرگز بیلد را بلاک نمی‌کند» اجرا می‌شود. مالکیت این فایل: ثابت‌های حلقه (`MAX_ROUNDS=8`، `RESERVE=12`)، state global سایت تحت تست (`_site_url`/`_site_process`)، استخراج traceback از صفحهٔ خطا (`_extract_traceback`) و پرامپت و نوشتن مستقیم ترمیم runtime (`_repair_file`). برای بازنویسی، هم از `Repair` کلاسِ `repair.py` استفاده می‌کند (خط ۱۱۲) و هم یک مسیر موازیِ دست‌ساز دارد (`_repair_file` خط ۱۵۷) — دوگانگی‌ای که بخش ۷ به آن می‌پردازد. سقف واقعی کال‌ها در اجرای quick از طریق `budget.StageBudget.wrap_ask` تزریق می‌شود، نه از داخل این ماژول.

## ۳) وابستگی‌ها

| واردشده | از کجا | دقیقاً برای چه |
|---|---|---|
| `annotations` (from __future__) | stdlib (خط ۱۳) | annotation دیرهنگام (`subprocess.Popen \| None` در خط ۳۳) |
| `re` | stdlib (خط ۱۵) | `_extract_traceback` (دو الگو) و `_find_file_in_traceback` (فریم‌ها) |
| `subprocess` | stdlib (خط ۱۶) | تایپ `subprocess.Popen` برای `_site_process` و `terminate/kill` در `_restart_site` |
| `time` | stdlib (خط ۱۷) | **import شده اما هرگز مصرف نمی‌شود** — کد مردهٔ import (بخش ۷) |
| `urllib.request` / `urllib.error` | stdlib (خط ۱۸–۱۹) | GET مسیرها با تایم‌اوت؛ تفکیک `HTTPError` در `_get` |
| `Path` (از `pathlib`) | stdlib (خط ۲۰) | `relative_to` در `_find_file_in_traceback`، مسیر فایل در `_repair_file` |
| `Repair` | `.repair` — import موضعی داخل `run` (خط ۱۱۲) | نمونه‌سازی fixer با بودجهٔ مستقل (۱۵ کال) برای شمارش/گیت‌ها |
| `extract_code` | `.executor` — import موضعی داخل `_repair_file` (خط ۱۸۸) | برش «فقط کد» از پاسخ مدل |
| `toolchain.Step`/`StageBudget` (قرارداد، بدون import) | فراخوان | quick wrapper امضای entry را تطبیق می‌دهد و `ask` را سقف‌دار می‌کند (`toolchain.py:325-343`) |

جریان وابستگی: repair/executor ← این ماژول ← toolchain. برای شکستن چرخه، importهای modules داخل توابع انجام می‌شوند (۱۱۲، ۱۸۸) و toolchain هم این ماژول را داخل توابع import می‌کند (`toolchain.py:320` و `:799`).

## ۴) ثابت‌ها و متغیرهای سطح ماژول

| نام | نوع | مقدار/پیش‌فرض | نقش و اثر |
|---|---|---|---|
| `MAX_ROUNDS` | `int` | `8` (خط ۲۴) | سقف دورهای (پروب همهٔ routeها → ترمیم → ری‌استارت)؛ در `run` (۱۱۷) و در مقدار `rounds` خروجی نهایی (۱۵۴) |
| `RESERVE` | `int` | `12` (خط ۲۹) | کامنت می‌گوید «این رزرو توسط خود Repair اعمال می‌شود» — اما **هیچ کدی در هیچ فایلی این ثابت را نمی‌خواند** (Grep: تنها وقوع در همین خط و اسناد)؛ کد مردهٔ نام‌دار. عملِ مشابه را بودجهٔ مستقلِ نمونهٔ Repair انجام می‌دهد |
| `_site_url` | `str` (global) | `""` (خط ۳۲) | سایت تحت تست؛ توسط `install_site` بعد از `toolchain.build` ست می‌شود؛ هرگز پاک نمی‌شود |
| `_site_process` | `subprocess.Popen \| None` (global) | `None` (خط ۳۳) | پروسهٔ سایت برای `terminate` در `_restart_site`؛ در wiring استانداردِ فعلی هرگز پاس داده نمی‌شود (`toolchain.py:803` فقط url می‌دهد) |

دو global آخر state پروسه-سراسری‌اند: در پروسهٔ وبِ طولانی‌عمر بین بیلدها باقی می‌مانند و thread-safe نیستند (بخش ۷).

## ۵) کلاس‌ها و توابع

*(این فایل کلاس ندارد؛ ۵ تابع سطح ماژول + دو global.)*

**`install_site(url: str, process: subprocess.Popen | None = None) -> None`** (خط ۳۶–۴۰)
ثبت سایت تحت تست. `global _site_url, _site_process`؛ `url.rstrip("/")` (تا الحاق path خطا ندهد) و ذخیرهٔ process. ورودی/خروجی ساده؛ raises ندارد. تنها فراخوان واقعی: `toolchain.py:803` — `runtime_agent.install_site(_state["url"])` یعنی در عمل `process=None` می‌ماند. هیچ «reset» یا «clear» ندارد.

**`_get(path: str, timeout: int = 10) -> tuple[int, str]`** (خط ۴۳–۵۳)
GET یک مسیر؛ خروجی `(status_code, body)`؛ **خطای شبکه = status صفر** (قرارداد خط ۴۴). ۱. URL = `_site_url + path`، و اگر `_site_url` خالی باشد همان path (حالت تست مستقیم)؛ ۲. `urllib.request.Request(url, method="GET")` + `urlopen(timeout)`؛ موفق: `(resp.status, body.decode("utf-8", errors="replace"))`؛ ۳. `HTTPError` → `(e.code, body)` — یعنی 4xx/5xx به‌عنوان «پاسخ» برمی‌گردند نه استثنا؛ ۴. هر Exception دیگر (اتصال ردشده، تایم‌اوت، URL خراب) → `(0, "")`. Side effect IO شبکه. هیچ بازپخش (retry) ندارد.

**`_extract_traceback(body: str) -> str | None`** (خط ۵۶–۶۷)
استخراج traceback پایتون از صفحهٔ خطا یا لاگ. ۱. صفحهٔ debug فلسک: `<pre[^>]*>(.*?)</pre>` با `re.DOTALL` → گروه ۱ strip؛ ۲. وگرنه traceback متنی: `(Traceback \(most recent call last\):.*?)(?:\n\n|\Z)` با DOTALL (تا اولین خط خالی یا پایان)؛ ۳. وگرنه `None`. نکته: متن داخل `<pre>` **HTML-unescape نمی‌شود** (`&quot;`/`&#39;` باقی می‌مانند) — اثرش روی `_FRAME`-مانندِ `_find_file_in_traceback` در بخش ۷.

**`_find_file_in_traceback(project_src: Path, traceback_text: str) -> str | None`** (خط ۷۰–۸۶)
فایل پروژه‌ای که traceback به آن اشاره می‌کند. منطق: ۱. همهٔ `File "([^"]+)", line \d+`؛ ۲. پیمایش **برعکس** (آخرین فریم = عمیق‌ترین)؛ ۳. فریم حاوی `site-packages` → رد («باگ در کد تولیدی است نه در Flask یا SQLAlchemy»، docstring ۷۳–۷۴)؛ ۴. `Path(frame).relative_to(project_src)` — موفق → مسیر نسبی برگردانده می‌شود؛ `ValueError` (بیرون از project_src) → فریم بعدی؛ ۵. هیچ‌کدام → `None`. این تابع نسخهٔ ضعیف‌تر `_blame` در repair.py است: «cannot import name»، «No module named»، الگوهای Vite و فیلتر `PROTECTED_FILES` را ندارد.

**`_collect_endpoints() -> list[str]`** (خط ۸۹–۹۹)
لیست ثابت شش مسیر: `/`، `/admin`، `/admin/login`، `/api/posts`، `/api/categories`، `/api/comments`. docstring می‌گوید «Grows with the blueprint» اما بدنه **هیچ رشدی از blueprint ندارد** — لیست هاردکد است (بخش ۷). ورودی ندارد؛ خروجی لیست تازه.

**`run(project, ask, *, job=None, max_rounds: int | None = None) -> dict`** — قرارداد typed پس از فیکس MRT-01؛ سقف دورِ اختیاری پس از فیکس MRT-09 (quick مقدار ۲ را پاس می‌دهد؛ پیش‌فرض MAX_ROUNDS؛ خروجی نهایی هم `rounds` واقعی را می‌دهد نه همیشه ۸) (قبلاً `run(project_src: Path, ...)` در خط ۱۰۲–۱۵۴ نسخهٔ v5.13.3)
حلقهٔ اصلی. ورودی: `project` = همان شیء پروژه‌ای که `toolchain.build` در دست دارد — هر چیزی با `.src` و `.program_path` (شکل `projects.Project`)؛ `ask` = کانال مدل (در quick: `capped_ask` سقف‌دار)؛ `job` برای `job.stopping`. خروجی (قرارداد خط ۱۰۶): `{"ok": bool, "rounds": int, "fixed": [str], "errors": [str]}` (و در حالت زودهنگام یک کلید `"reason"` اضافه). منطق گام‌به‌گام:
1. اعتبارسنجی مرزی (پیش از هر چیز، حتی پیش از گیت `_site_url`): `getattr(project, "src", None)` خالی یا نبودن `.program_path` → `TypeError` خوانا با توضیح قرارداد — ورودیِ غلط (مثل Path خامِ wiring قدیمی) دیگر به `AttributeError` سه-فریم-داخل-Repair تبدیل نمی‌شود.
2. `project_src = Path(project.src)`.
3. `_site_url` خالی → `{"ok": True, "rounds": 0, "fixed": [], "errors": [], "reason": "no site URL registered"}` — ناکاربُردی به‌جای خطا.
4. `fixer = Repair(project, ask=ask, job=job)` — شیء Project مستقیم؛ قدیمی‌تر `Repair(project_src.parent.parent, ...)` بود که هم `AttributeError` می‌داد و هم به ریشهٔ projects می‌رسید (MRT-01، بسته‌شده).
5. ادامهٔ حلقهٔ `round_num = 1..MAX_ROUNDS` (بدون تغییر نسبت به v5.13.3):
   - `job.stopping` → break (احترام به توقف).
   - `fixer.calls_left <= 0` → `"repair budget exhausted"` در errors و break (تنها مصرف‌کنندهٔ عملی بودجه — و همان که RESERVE را بی‌اثر می‌کند).
   - پروب: برای هر endpoint در `_collect_endpoints()`: `_get(path)`؛ شکست = `status >= 500 or status == 0` → `failures.append((path, status, _extract_traceback(body) or f"HTTP {status}"))`. یعنی 4xx شکست نیست.
   - بدون failure → موفق: `{"ok": True, "rounds": round_num, "fixed": fixed, "errors": errors}` — **حتی اگر errors قبلاً پر شده باشد**.
   - برای هر failure: سقف بودجه → break داخلی؛ `f"{path}: {traceback_text[:200]}"` به errors (پیش از دانستن نتیجه!)؛ `target = _find_file_in_traceback(...)`؛ بدون target → continue (نام‌نشان‌نکردن = عدم ترمیم)؛ `_repair_file(project_src, target, traceback_text, ask)` → موفق → `fixed.append(target)`.
   - `_restart_site()` — پایان هر دور (بخش ۷: پس از آن سایت مرده یا با کد کهنه است).
5. خروجی نهایی: `{"ok": len(fixed) > 0 or not errors, "rounds": MAX_ROUNDS, "fixed": fixed, "errors": errors}` — `rounds` همیشه ۸ گزارش می‌شود (واقعی نیست)؛ `ok=True` وقتی «چیزی فیکس کرد» حتی با خطاهای باقی‌مانده.

**`_repair_file(project_src: Path, relative: str, error_text: str, ask) -> bool`** (خط ۱۵۷–۲۰۰)
ترمیم یک فایل «علیه خطای واقعی»؛ True اگر فایل عوض شد. گام‌ها:
1. `file_path = project_src / relative`؛ `exists()` نبود → False.
2. `read_text(encoding="utf-8")`؛ هر Exception → False.
3. پرامپت f-string (۱۶۸–۱۸۰): نام فایل، متن خطا در فنس، محتوای فعلی در فنس ` ```python `، دستور «Reply with ONLY the corrected file content, no explanation» — **کل فایل بدون هیچ برش/پنجره‌ای** (برخلاف `_visible_code` در repair؛ فایل بزرگ = پرامپت بزرگ، سقف توکن ندارد).
4. `ask(prompt, system="You are a Python debugging expert. Fix the bug.", max_tokens=8000)`؛ هر Exception (از جمله AIError) → False.
5. `extract_code(reply, relative)` (import موضعی از `.executor`)؛ خالی یا برابر current → False (دیتکت «تغییری نکرد»).
6. گیت امنیتی فقط **سینتکسی**: `compile(new_code, str(file_path), "exec")`؛ `SyntaxError` → False.
7. `file_path.write_text(new_code, encoding="utf-8")` — **نوشتن مستقیم روی دیسک**: از `Editor` (و `_vet_relative` آن)، از `check_file` و assertionهای instruction، از شمارندهٔ `attempts` و state ماندگار repair و از `PROTECTED_FILES` عبور می‌کند (بخش ۷).
Side effects: نوشتن فایل؛ بدون ثبت لاگ/step؛ بدون ذخیرهٔ تاریخچه.

**`_restart_site() -> None`** (خط ۲۰۳–۲۱۶)
«ری‌استارت» سایت تا فیکس اثر کند. ۱. `_site_process is None` → هیچ (و در wiring استاندارد همیشه None است)؛ ۲. وگرنه `terminate()` + `wait(timeout=5)`؛ Exception → `kill()`؛ حتی kill هم Exception → pass. ۳. کامنت پایانی (۲۱۶): «The launcher will be restarted by the caller or toolchain» — اما **هیچ فراخوانی در `run` یا toolchain سایت را دوباره بالا نمی‌آورد** (بخش ۷، یافتهٔ ۳). raises نمی‌دهد؛ ممکن است پروسه را برای همیشه بکشد.

## ۶) پوشش ترتیبی فایل

| خطوط | چه چیزی هست | چرا لازم است |
|---|---|---|
| ۱–۱۱ | docstring ماژول: هدف («مثل کاربر تمرین بده؛ خطا → فایل → فیکس → ری‌استارت → تست دوباره») و ادعای ارزش («build succeeded → site actually works») | قرارداد نویسنده و معیار قضاوت طراحی |
| ۱۳–۲۰ | importها: re/subprocess/time/urllib/Path | ابزار شبکه، regex، پروسه، مسیر (time بلااستفاده) |
| ۲۳–۲۴ | `MAX_ROUNDS = 8` | سقف دورها |
| ۲۶–۲۹ | `RESERVE = 12` + کامنت | سقف کال «رزرو» — بلااستفاده (بخش ۷) |
| ۳۱–۳۳ | `_site_url` و `_site_process` | state global سایت تحت تست |
| ۳۶–۴۰ | `install_site` | ثبت url/process پس از build |
| ۴۳–۵۳ | `_get` | پروب HTTP با قرارداد status=0 برای خطای شبکه |
| ۵۶–۶۷ | `_extract_traceback` | دو الگو: `<pre>` صفحهٔ debug فلسک و traceback متنی |
| ۷۰–۸۶ | `_find_file_in_traceback` | انتساب فریم به فایل پروژه با فیلتر site-packages |
| ۸۹–۹۹ | `_collect_endpoints` | لیست شش route ثابت |
| ۱۰۲–۱۱۵ | `run` شروع: زودبرگشت بدون URL + ساخت Repair | گیت‌های ورود و fixer با بودجهٔ مستقل |
| ۱۱۷–۱۲۲ | گیت‌های هر دور: stop و بودجه | احترام به توقف کاربر و سقف |
| ۱۲۴–۱۳۵ | پروب همهٔ routeها و جمع failureها | تعریف شکست: 5xx یا 0 |
| ۱۳۷–۱۴۸ | حلقهٔ ترمیم failures: ثبت error، انتساب فایل، `_repair_file` | هستهٔ اصلاح |
| ۱۵۰–۱۵۴ | `_restart_site()` و خروجی نهایی | بستن هر دور و قرارداد خروجی |
| ۱۵۷–۱۶۶ | `_repair_file` نیمهٔ اول: مسیر، خواندن، گیت‌ها | پیش‌نیازهای پرامپت |
| ۱۶۸–۱۸۵ | پرامپت + `ask` | ترمیم علیه خطای واقعی |
| ۱۸۷–۱۹۱ | `extract_code` + ردِ پاسخ تکراری/خالی | اولین گیت محتوایی |
| ۱۹۳–۲۰۰ | گیت `compile` + `write_text` | گیت سینتکسی و نوشتن نهایی |
| ۲۰۳–۲۱۶ | `_restart_site` | terminate/kill با swallowed exceptionها |

پوشش: خط ۱ تا ۲۱۶، بدون شکاف.

## ۷) بازبینی سخت‌گیرانه

1. **runtime_agent.py:113 — `Repair(project_src.parent.parent)` دو خطا در یک خط — ✅ بسته‌شده با فیکس MRT-01 (PR `[RUN]`):** قرارداد typed یک‌دست شد؛ `run(project, ...)` شیء Project می‌گیرد، در مرز `TypeError` خوانا می‌دهد و `Repair(project)` مستقیم می‌سازد. wiring استاندارد در toolchain حالا `project` پاس می‌دهد و فاز agent داخل try/except است: هر کرش غیرمنتظره به‌صورت `repairs["runtime_agent"] = {"ok": False, "reason": "runtime agent crashed: ..."}` ثبت و در لاگ job می‌نشیند و مسیر نصب تا `LIVE` ادامه می‌یابد. تست‌های بازتولیدکننده: `tests/test_runtime_repair.py::test_runtime_agent_contract_takes_the_project_object`، `::test_runtime_agent_contract_rejects_a_bare_path_legibly`، `::test_standard_install_reaches_live_with_the_runtime_agent` (E2E با سرور Flask واقعی تا نشست LIVE).
2. **runtime_agent.py:216 + 151 — حلقه «ری‌استارت» ندارد و premise حلقه برقرار نیست:** با `_site_process=None` (وضعیت wiring استاندارد، چون `toolchain.py:803` فقط url می‌دهد) `_restart_site` no-op است و Flaskِ در حال اجرا کد بازنویسی‌شده را نمی‌بیند (بدون auto-reloader — رفتار اپ تولیدی: نامشخص)؛ با process ثبت‌شده، terminate/kill سایت را **برای همیشه** پایین می‌آورد و هیچ‌کس آن را بالا نمی‌آورد → همهٔ دورهای بعدی `_get` → `(0, "")` → failures ساختگی `HTTP 0` → `_find_file_in_traceback("HTTP 0")` → None → بدون فیکس تا اتمام ۸ دور. یعنی «فیکس → ری‌استارت → تست دوباره» ی docstring (خط ۵–۸) در هر دو شاخه تحقق ندارد.
3. **runtime_agent.py:328-349 ↔ 102 — wiringِ quick هرگز عامل را اجرا نمی‌کند:** `_run_runtime_agent_quick` فقط kwargs از فهرست `("max_rounds","rounds","ask","job","project","src")` می‌سازد (`toolchain.py:337-343`)، ولی امضای `run(project_src, ask, *, job=None)` آرگومان موضعیِ الزامی `project_src` دارد که در فهرست نیست → `entry(**kwargs)` همیشه `TypeError` → گرفته‌شده در `toolchain.py:350` → `degrade` با `Step(ok=True)`؛ در کنار آن `install_site` در مسیر quick اصلاً صدا زده نمی‌شود (تنها `toolchain.py:803`)، پس حتی بدون TypeError هم `_site_url` خالی و زودبرگشت «no site URL registered» بود. نتیجه: در quick این گام همیشه no-opِ سبز است.
4. **runtime_agent.py:29 — `RESERVE` کد مردهٔ نام‌دار:** هیچ مصرف‌کننده‌ای در `src/` و `tests/` ندارد (Grep)؛ کامنتش («رزرو توسط Repair اعمال می‌شود») نادرست است — Repair چیزی از این ثابت نمی‌داند؛ بودجهٔ نمونهٔ Repair ساخته‌شده در خط ۱۱۳ از پیش‌فرض `MAX_FIX_CALLS=15` می‌آید و **مستقل از بودجهٔ fixer خود build** است، پس مجموع کال‌های ترمیمِ build + عامل می‌تواند از سقف واحد عبور کند (دو حساب مستقل).
5. **runtime_agent.py:199 — نوشتن مستقیم فایل، عبور از همهٔ گیت‌های repair/editor:** `_repair_file` با `write_text` می‌نویسد: `PROTECTED_FILES` (مثلاً tokens.css) را می‌تواند بازنویسی کند — همان چیزی که `repair.Repair._repairable` صریحاً منع کرده؛ `check_file`/assertionهای instruction اجرا نمی‌شوند؛ `attempts`/`repair_state.json` به‌روز نمی‌شود (بازنشستگی فایل سرسخت در این مسیر معنا ندارد). دوگانگی مسیر ترمیم = ناسازگاری قراردادی با `repair.py`.
6. **runtime_agent.py:32–40 — global بدون reset و بدون thread-safety:** `_site_url` بین بیلدها در پروسهٔ وب باقی می‌ماند؛ بیلد بعدی که سایتش بالا نیامده (`_state["running"]` False → install_site صدا نمی‌شود) همچنان `run` را با URL بیلد قبلی ادامه می‌دهد و routeهای سایت قدیمی را پروب می‌کند. دو بیلد هم‌زمان هم روی همان دو global مسابقه می‌دهند.
7. **runtime_agent.py:59 — traceback استخراج‌شده HTML-encoded می‌ماند:** `<pre>` بدون `html.unescape`؛ `File &quot;/path&quot;` با regex `File "([^"]+)"` (۷۷) match نمی‌شود → انتساب فایل شکست می‌خورد دقیقاً در رایج‌ترین حالت (صفحهٔ debug فلسک) مگر فلسک خام بفرستد.
8. **runtime_agent.py:141 — ثبت error پیش از نتیجه:** `errors.append(f"{path}: {traceback_text[:200]}")` قبل از دانستن موفقیت ترمیم؛ حتی اگر فیکس همان دور جواب دهد، متن خطا در errors می‌ماند و خروجی نهایی `ok` (۱۵۳) را که `not errors` را می‌سنجد خراب می‌کند (با `fixed` نجات می‌یابد، ولی گزارش «errors» واقعی نیست).
9. **runtime_agent.py:153–154 — قرارداد `ok` و `rounds` ناپایدار:** `ok = len(fixed) > 0 or not errors` یعنی «فیکس کرد اما هنوز خطا دارد» = ok؛ `rounds` همیشه `MAX_ROUNDS` گزارش می‌شود حتی اگر در دور ۲ تمیز شد (مسیر موفق درون‌حلقه `round_num` درست می‌دهد). مصرف‌کننده (`toolchain.py:806-810`) `reason` را از `errors` می‌سازد و این ناپایداری را منتقل می‌کند.
10. **runtime_agent.py:90–99 — docstring دروغ‌گو:** «Grows with the blueprint» ولی بدنه کاملاً ثابت است؛ routeهای واقعی blueprint هرگز به پروب اضافه نمی‌شوند؛ پوشش تست = شش مسیر هاردکد.
11. **runtime_agent.py:128 — 4xx شکست نیست:** route ای که 404/403 می‌دهد «سالِم» فرض می‌شود؛ نیمه‌خرابِ قابل‌مشاهده از بیرون از گ役 ست می‌گذرد. (انتخاب شاید عمدی برای login-wallها، اما مستند نشده.)
12. **runtime_agent.py:17 — `import time` بلااستفاده** و **:۲۹ RESERVE بلااستفاده** — دو کد مردهٔ import/ثابت.
13. **runtime_agent.py:168–180 — پرامپت بدون پنجره و بدون سقف ورودی:** کل فایل + کل traceback در f-string؛ برخلاف `_MAX_VISIBLE_CHARS` در repair؛ فایل بزرگ → پرامپت بزرگ/بریده از سمت API؛ حاشیهٔ هزینه.
14. **TODO/FIXME در کد:** یافت نشد.

## ۸) اتصال‌ها

**چه کسانی این فایل را مصرف می‌کنند** (Grep در `src/` و `tests/`) — به‌روزرسانی پس از فیکس MRT-01:
- `tests/test_runtime_repair.py` — بخش «The Runtime Agent contract»: سه تست جدید قرارداد agent (شیء Project، ردِ Path خام با TypeError، E2E start→LIVE با سرور Flask واقعی).
- `src/lazarus/modules/toolchain.py:303-354` — `_run_runtime_agent_quick`: import موضعی با try/ImportError (۳۱۹–۳۲۳)، کشف entry از `("run","verify_and_fix","ensure_site","main")` (۳۲۸–۳۳۰)، `StageBudget("runtime_agent", QUICK_AGENT_MAX_CALLS, QUICK_AGENT_MAX_SECONDS)` و `capped_ask = stage.wrap_ask(ask)` (۳۲۵–۳۲۷)، تطبیق امضا با `inspect.signature` (۳۳۴–۳۴۵)، اجرای هرگز-بلاک‌کننده (۳۴۸–۳۵۴).
- `src/lazarus/modules/toolchain.py:457` — فراخوانی quick پس از smoke: `record(_run_runtime_agent_quick(project, ask=ask, job=job))`.
- `src/lazarus/modules/toolchain.py:798-832` — wiring استاندارد (پس از فیکس MRT-01): شرط `repair and fixer is not None and ask is not None`؛ `_state = _rt.status(src)`؛ `install_site(_state["url"])` اگر running؛ `agent = runtime_agent.run(project, ask, job=job)` داخل try/except — کرش ← ثبت صادقانهٔ `repairs["runtime_agent"] = {"ok": False, "reason": "runtime agent crashed: ..."}` + لاگ، بدون شکستن مسیر تا LIVE؛ در موفقیت ثبت `{ok, fixed, reason: "; ".join(errors)[:500]}`؛ پس از فیکس: `runtime.smoke_probe` دوباره.
- `src/lazarus/engine/lib.py:657` — `"runtime_agent": (4, 240)` در QUICK_STAGE_LIMITS (سقف quick).
- `tests/test_quick_mode.py:102` — `assert limits["runtime_agent"] == (4, 240)` (تنها اشارهٔ تستی — سقف بودجه، نه رفتار ماژول).
- مستندات/پرامپت‌ها: `docs/fast-mode-spec.md:54,57` (کارت T0 و FC)، `prompts/agent-A-fastmode.md:20` ( provenance کد مالک: ۲۱۶ خط، MAX_ROUNDS=8، RESERVE=12)، `prompts/agent-C-fastmode.md:29` («runtime agent سقف‌دار در quick»).
- **پوشش تست پس از فیکس MRT-01:** سه تست در `tests/test_runtime_repair.py` (بخش «The Runtime Agent contract») رفتار `run` و wiring استاندارد را می‌پوشانند؛ سقف quick همچنان فقط در `test_quick_mode.py:102`.
- پروانهٔ منبع: سند T0 این فایل را «کد مالک بیرون از تیم» می‌نامد (`project-map/prompts/agent-A-fastmode.md.md:28`).

**این فایل چه چیزهایی را مصرف می‌کند** (باز):
- `modules.repair.Repair` (پس از فیکس MRT-01: با شیء Project مستقیم و سازگار؛ قبلاً ناسازگار با امضای آن بود — بخش ۷، یافتهٔ ۱).
- `modules.executor.extract_code` (۱۸۸).
- قرارداد فراخوان: `ask(prompt, system=..., max_tokens=...)`؛ `job.stopping`؛ `subprocess.Popen` با `terminate/wait/kill`.

## بسته‌شدن MRT-10 (PR #57)

`_restart_site(project_src)` از lifecycle رسمی per-project عبور می‌کند: `runtime.stop` (قرارداد pidfile-token) + `runtime.start` و URL از `status()` دوباره ثبت می‌شود؛ مسیر قدیمی terminate-only برای فراخوان‌های legacy با handle ثبت‌شده باقی است. رأی نهایی agent با یک پروب آزاد پس از حلقه تصمیم می‌گیرد (restart ممکن است بعد از آخرین راند فرود بیاید) — سایتی که هنوز ۵۰۰ می‌دهد ok=False است مهم نیست چند فایل rewrite شده. در toolchain.build رأی agent یک Step واقعی است که `ok` بیلد را می‌بندد (crash همچنان غیرگیت‌کننده — قرارداد MRT-01)؛ URL زنده پس از فاز از status تازه می‌شود و ثبت URL هر بیلد در finally پاک می‌شود تا بیلد بعدیِ همان پردازه مسموم نشود. پروب‌ها: `tests/test_mrt10_agent_repair.py` (۴ پروب شامل دو اجرای کامل install-harness).
