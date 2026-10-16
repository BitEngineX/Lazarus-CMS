# مستند کامل فایل `src/lazarus/modules/repair.py`

> تولیدشده در بازبینی عمیق ۴-عاملی LAZARUS · commit 00c699e · tag v5.13.3 · 2026-10-16

## ۱) شناسنامه

| ویژگی | مقدار |
|---|---|
| مسیر کامل | `src/lazarus/modules/repair.py` |
| تعداد خطوط واقعی | ۵۷۲ |
| نوع فایل | Python (ماژول کتابخانه‌ای؛ بدون اجرای مستقیم) |
| جایگاه در پکیج | `lazarus.modules` — کنار `executor.py`، `toolchain.py`، `runtime_agent.py`، `session.py` |
| نقش یک‌خطی | حلقهٔ ترمیم واقعی: خطای واقعی (traceback / خروجی pip / خطای Vite) → تشخیص فایل مقصر → بازنویسی کامل آن فایل توسط مدل → بازاجرای چک، با سقف دور و سقف بوجهٔ کال و حافظهٔ ماندگار بازنشستگی فایل‌های سرسخت |

ماژول دو مسیر ورود دارد:
1. `Repair.run(check)` — مسیر traceback: خطایی که واقعاً رخ داده را می‌خواند، فایل مقصرش را بازنویسی می‌کند و دوباره `check` را اجرا می‌کند.
2. `Repair.from_todo(program)` — مسیر یافته‌های ممیزی: یافته‌های `status="open"` در `program["todo"]` (خروجی ۸ دستور `VERIFY` کامپایلر) را به بازنویسی فایل تبدیل می‌کند، با سقف سخت‌گیرانه‌تر.

## ۲) جایگاه در معماری

این ماژول آخرین حلقهٔ «آزمون-و-اصلاح» در فاز build نصب است: همهٔ چک‌های قبل از آن (پارسر، assertionهای نام، checkpointهای section) فقط «حدس» دربارهٔ سالم بودن فایل‌ها هستند و هیچ‌کدام کد را اجرا نمی‌کنند؛ این ماژول همان‌جایی است که خطای واقعی مفسر/پکیج‌منیجر/باندلر به بازنویسی فایل تبدیل می‌شود. مصرف‌کنندهٔ اصلی `toolchain.build` و مسیر quick آن است (`toolchain.py:377` و `toolchain.py:662` هر دو با import موضعی `from .repair import Repair` — چون repair خودش موتور را import می‌کند و برای شکستن چرخهٔ import، toolchain آن را داخل تابع می‌آورد)؛ `runtime_agent.py:112` نیز برای ترمیم خطاهای runtime سایتِ دیپلوی‌شده از همین کلاس استفاده می‌کند. مالکیت این فایل: تنظیمات سقف‌های ترمیم (`MAX_ROUNDS`، `MAX_FIX_CALLS`، `MAX_FROM_TODO`)، منطق انتساب خطا به فایل (`_blame`)، پنجرهٔ دید کد در پرامپت (`_visible_code`) و حافظهٔ ماندگار ترمیم (`.lazarus/repair_state.json`). `session.py:951-958` فقط خروجی `repairs` را می‌خواند و برای کاربر پیام «فایل‌ها اصلاح شد» می‌سازد — پس این ماژول مرزِ بین «بیلد خراب» و «بیلد خودترمیم» را تعیین می‌کند و قرارداد خروجی‌اش (کلیدهای `ok/rounds/fixed/reason/step`) بخشی از قرارداد عمومی build است.

## ۳) وابستگی‌ها

| واردشده | از کجا | دقیقاً برای چه |
|---|---|---|
| `annotations` (from __future__) | stdlib | تعویق ارزیابی annotationها (خروجی‌هایی مثل `dict` بدون رشته) |
| `json` | stdlib | خواندن/نوشتن `repair_state.json` (خط ۱۵۷ و ۱۷۰) |
| `re` | stdlib | regexهای `_FRAME`، `_VITE_FROM`، `_VITE_HEAD` (خط ۸۲، ۸۵، ۸۷) و جست‌وجوی `cannot import name` / `No module named` در `_blame` و `No module named\|cannot import name` در `_context_for` و `_snake` |
| `Path` (از `pathlib`) | stdlib | `self.src`، `_state_path`، پیمایش دایرکتوری در `_siblings`/`_project_files`/`_locate` |
| `lib` | `..engine` (خط ۴۶) | `lib.ask_ai` (پیش‌فرض `self.ask`)، `lib.AIError` (except در `_rewrite`)، `lib.atomic_write` (نوشتن اتمی state در `_save_state`) |
| `EditorError` | `..engine.editor` (خط ۴۷) | گرفتن خطای `editor.overwrite` در `_rewrite` |
| `PROTECTED_FILES` | `..engine.profiles` (خط ۴۸) | گیتِ «این فایل‌ها هرگز ترمیم نمی‌شوند» در `_repairable` (خط ۳۶۵) — نمونهٔ مشترک با runtime (تست `test_shared_tools.py:60` هویتِ شیء را قفل می‌کند) |
| `Editor` | `..engine.editor` — import موضعی داخل `__init__` (خط ۱۴۰) | ساخت ادیتور پیش‌فرض روی `project.src` وقتی `editor` تزریق نشده؛ موضعی برای پرهیز از هزینهٔ import غیرلازم |
| `check_file`, `extract_code` | `.executor` — import موضعی داخل `_rewrite` (خط ۴۰۴) | استخراج کد از پاسخ مدل (`extract_code`) و اجرای assertionهای دستورالعمل اصلی فایل روی بازنویسی (`check_file` → `(fatal, soft)`) |
| `_target_of` | `.executor` — import موضعی داخل `_instruction_for` (خط ۴۷۶) | تطبیق «فایل هدفِ» هر instruction با مسیرِ فایلِ در حال ترمیم |
| `projects.read_json` | `.projects` — import موضعی داخل `_instruction_for` (خط ۴۷۷–۴۷۹) | خواندن `program.json` برای یافتن instruction اصلی هر فایل |
| `toolchain.Step` (قرارداد، بدون import) | فراخوان | `check` باید شیئی با `.ok` و `.detail` برگرداند (docstring خط ۱۹۱–۱۹۳)؛ تایپ مستقیم import نشده |

جریان وابستگی: repair ← engine (lib/editor/profiles) و ← هم‌سطح‌های modules (executor/projects) و ← توسط toolchain و runtime_agent مصرف می‌شود؛ برای پرهیز از چرخه، همهٔ importهای modules به‌صورت موضعیِ داخل تابع انجام می‌شوند (۴۰۴، ۴۷۶–۴۷۷) و `toolchain` هم `Repair` را داخل تابع می‌آورد (`toolchain.py:377`، `:662`).

## ۴) ثابت‌ها و متغیرهای سطح ماژول

| نام | نوع | مقدار/پیش‌فرض | نقش و اثر |
|---|---|---|---|
| `MAX_ROUNDS` | `int` | `3` (خط ۵۲) | سقف دورهای (بازنویسی، بازاجرای چک) در `run`. انتخاب ۳: برای آبشار (یک فایل خراب، فایل دوم را می‌پوشاند) کافی و برای اسپین‌کردن بیلد کم است. مقدار پیش‌فرض پارامتر `rounds` در `run` (خط ۱۸۷) |
| `MAX_FIX_CALLS` | `int` | `15` (خط ۵۹) | سقف کل کال‌های مدلِ ترمیم در یک بیلد، روی همهٔ گام‌ها (pip، npm، import، tests، audit). سقف‌های per-file/per-round حلقهٔ تک را می‌بندند و این جمع را؛ پیش‌فرض پارامتر `budget` در `__init__` (خط ۱۳۰) |
| `MAX_FROM_TODO` | `int` | `6` (خط ۶۴) | سقف تعداد فایل‌هایی که مسیر todo-محور در یک پاس می‌تواند بازنویسی کند؛ چون پشت این مسیر «فرمان شکستخورده» نیست بلکه «نظر ممیزی» است، سخت‌گیرانه‌تر بسته شده تا ممیزیِ بد نتواند پروژه را بازنویسی کند. پیش‌فرض پارامتر `limit` در `from_todo` (خط ۲۲۹) |
| `_SEVERITY_ORDER` | `tuple[str, ...]` | `("critical","blocker","high","error","warning")` (خط ۶۸) | الفبای شدت: اندیس = رتبهٔ بدبختی (۰ = وخیم‌ترین). در `_open_findings` هم فیلتر (شدت بیرون از این تاپل رد می‌شود) هم کلید sort (بدترین اول) |
| `_MAX_VISIBLE_CHARS` | `int` | `12_000` (خط ۷۸) | سقف نویسه‌های کدِ فایل داخل پرامپت ترمیم. باگ تاریخی را مستند می‌کند: برش قبلی از «انتهای» فایل بود و مدل فایلِ بی‌ته را کامل بازنویسی می‌کرد → ترمیم خودش نصف ماژول را حذف می‌کرد |
| `_VISIBLE_WINDOW_LINES` | `int` | `400` (خط ۷۹) | تعداد خطوط پنجرهٔ دید حول فریمِ traceback وقتی فایل در سقف نویسه جا نمی‌شود (نصف بالا + نصف پایینِ فریم) |
| `_FRAME` | `re.Pattern` | `r'File "([^"]+)", line (\d+)'` (خط ۸۲) | استخراج فریم‌های traceback پایتون: گروه ۱ = مسیر، گروه ۲ = شمارهٔ خط |
| `_VITE_FROM` | `re.Pattern` | `r"from\s+([\w./\\-]+\.(?:jsx?|tsx?|css))"` (خط ۸۵) | خطای Vite/Rollup: `Could not resolve './components/PostList' from src/App.jsx` → گرفتن مسیر ماژولِ حل‌نشده |
| `_VITE_HEAD` | `re.Pattern` | `r"^\s*([\w./\\-]+\.(?:jsx?|tsx?|css)):\d+:\d+"` با `re.M` (خط ۸۷) | فرمت esbuild/vite: `src/App.jsx:12:7: ERROR: ...` → گرفتن مسیر از سرِ خط |
| `_FIX_PROMPT` | `str` (قالب) | خط ۸۹–۱۱۷ | پرامپت ترمیم با ۴ جایگاه `{error}` (خطای عیناً)، `{path}`، `{code}`، `{context}`. قواعدش: فقط علتِ خطا را درست کن؛ هر نام سطح ماژول باید تعریف/import شود (اشاره به باگ Blueprintِ بدون سازنده)؛ نام‌ها و رفتار عمومی فعلی حفظ شود؛ وابستگی جدید اضافه نشود (از stdlib استفاده کن)؛ خروجی فقط خود فایل، بدون توضیح/فنس |
| متغیر سطح ماژول دیگر | — | — | وجود ندارد؛ ماژول هیچ state سراسری mutable ندارد (همهٔ state داخل نمونهٔ `Repair` + فایل state) |

نکتهٔ ساختاری: کامنت خط ۷۰–۷۲ («Files that must never be rewritten…») بازماندهٔ ثابتی است که به `profiles.PROTECTED_FILES` منتقل شده و دیگر ثابت محلی ندارد (تأیید: `test_shared_tools.py:63-64` نبودِ literal `"frontend/src/styles/tokens.css"` در سورس repair را قفل می‌کند) — یعنی «ثابت محلیِ فایل‌های محافظت‌شده» عمداً حذف شده اما کامنت سر جای خود مانده است.

## ۵) کلاس‌ها و توابع

### کلاس `Repair` (خط ۱۲۰–۵۳۵)

> One repair pass over one project. `ask` و `editor` تزریق می‌شوند تا کل حلقه بدون کال API و شبکه با stub آزمون شود (همان دلیل تزریق در `Executor`).

#### صفات نمونه (جدول)

| صفت | نوع | مقدار اولیه | نقش |
|---|---|---|---|
| `project` | object پروژه | آرگومان | دارندهٔ `program_path` و `src` |
| `src` | `Path` | `Path(project.src)` (خط ۱۳۲) | ریشهٔ سورس پروژهٔ تولیدی؛ مبنای نسبی‌سازی مسیرها |
| `ask` | callable | `ask or lib.ask_ai` (خط ۱۳۳) | کانال مدل؛ در تست‌ها stub |
| `job` | object/None | آرگومان (پیش‌فرض None) | در صورت وجود، `job.log`/`job.step` برای گزارش پیشرفت |
| `budget` | `int` | `MAX_FIX_CALLS` | بودجهٔ اسمی کال‌های ترمیم (فقط برای ثبت؛ اجرا با `calls_left`) |
| `calls_left` | `int` | `= budget` (خط ۱۳۶) | شمارندهٔ معکوس کال‌ها؛ گیتِ `_rewrite` (خط ۴۲۳) |
| `editor` | `Editor` | تزریق‌شده یا `Editor(str(self.src))` (خط ۱۳۸–۱۴۱) | خواندن/موجودیت/بازنویسی فایل‌های پروژه |
| `fixed` | `list[str]` | `[]` سپس از state (خط ۱۴۲) | فایل‌هایی که این گذر (و گذرهای قبلیِ ذخیره‌شده) با موفقیت بازنویسی کرده |
| `attempts` | `dict[str, int]` | `{}` سپس از state (خط ۱۴۳) | شمارندهٔ «پاسخ دریافتی» به‌ازای هر فایل؛ ≥۲ → بازنشستگی (خط ۳۶۷) |
| `_state_path` | `Path` | `src/.lazarus/repair_state.json` (خط ۱۴۴) | محل حافظهٔ ماندگار |

#### متدها

**`__init__(self, project, *, ask=None, editor=None, job=None, budget: int = MAX_FIX_CALLS) -> None`** (خط ۱۲۹–۱۴۵)
۱. `project` و `src` را ذخیره می‌کند؛ ۲. `ask` پیش‌فرض `lib.ask_ai`؛ ۳. `job/budget/calls_left` را ست می‌کند؛ ۴. اگر `editor` داده نشده، `Editor` را **داخل تابع** import و روی `src` می‌سازد (پرهیز از هزینه/چرخهٔ import در زمان ساخت ماژول)؛ ۵. `fixed` و `attempts` خالی؛ ۶. `_state_path` را می‌سازد و `_load_state()` را صدا می‌زند — یعنی هر نمونهٔ تازهٔ `Repair` در هر install job، حافظهٔ ترمیم دیسک را به ارث می‌برد. Side effect: هیچ IO دیگری ندارد؛ هیچ raise نمی‌دهد.

**`_load_state(self) -> None`** (خط ۱۵۵–۱۶۱)
متن `_state_path` را می‌خواند، `json.loads`، و `attempts`/`fixed` را از کلیدهای `"attempts"`/`"fixed"` باز می‌گرداند (`or {}`/`or []` برای JSON خالی). خطاها: `OSError` و `ValueError` (شامل `JSONDecodeError`) بی‌صدا swallow می‌شوند → state خراب/ناموجود = «از صفر»، بر اساس قراردادِ «نیمه‌نوشته بدتر از ناموجود است».

**`_save_state(self) -> None`** (خط ۱۶۳–۱۷۳)
۱. ساخت `mkdir -p` والد (`parents=True, exist_ok=True`)؛ ۲. `lib.atomic_write` با `json.dumps({"attempts": self.attempts, "fixed": sorted(self.fixed)})` — همان قرارداد temp + replace بقیهٔ فایل‌های state تا crash وسط نوشتن، همهٔ شمارنده‌های بازنشستگی را پاک نکند؛ `fixed` سورت‌شده ذخیره می‌شود تا دیف تمیز باشد. `OSError` swallow می‌شود (state نوشته‌نشدن هرگز ترمیم را متوقف نمی‌کند).

**`_log(self, line: str) -> None`** / **`_step(self, line: str) -> None`** (خط ۱۷۷–۱۸۳)
اگر `job` موجود باشد `job.log(line)` / `job.step(line)`؛ وگرنه هیچ. ورودی فقط رشته؛ خروجی/raise ندارد.

**`run(self, check, *, rounds: int = MAX_ROUNDS) -> dict`** (خط ۱۸۷–۲۲۷)
ورودی: `check` = هر callableای که `toolchain.Step` می‌دهد (smoke import، pip install، build فرانت)؛ `rounds` = سقف دور. خروجی: `{"ok": bool, "rounds": int, "fixed": list[str], "reason": str, "step": Step}`. منطق گام‌به‌گام:
1. `step = check()` — اگر `step.ok`: برگردان `ok=True, rounds=0, fixed=[], reason="", step` (بدون هیچ کال مدل).
2. حلقهٔ `attempt = 1..rounds`:
   - `target = self._blame(step.detail)`؛ اگر خالی: log «خطا فایلی در این پروژه را نام نمی‌برد» و برگردان ناموفق با `rounds=attempt-1` و `reason=step.detail` و همان `step`.
   - `_step(f"repair {attempt}/{rounds}: {target}")`؛ سپس `self._rewrite(target, step.detail)`؛ اگر False → برگردان ناموفق (`rounds=attempt-1`، همان `step`).
   - `step = check()` — اجرای دوباره‌ی **واقعی**؛ اگر `ok`: log «fixed after N round(s)» و برگردان موفق با `rounds=attempt`.
3. پس از اتمام دورها: برگردان ناموفق با `rounds=rounds`، `reason=step.detail`.
قرارداد مهم: `step` نهایی داخل خروجی برمی‌گردد تا فراخوان یک چکِ اضافه نپردازد (تست `test_runtime_repair.py:1046-1073` «check فقط یک‌بار بعد از repair» را قفل می‌کند). `fixed` در خروجی کپی `self.fixed` است (نه مرجع زنده).

**`from_todo(self, program: dict, *, limit: int = MAX_FROM_TODO) -> dict`** (خط ۲۲۹–۲۶۷)
ورودی: `program` (دیکشنری برنامه؛ کلید `"todo"` = لیست entryهای ممیزی از ۸ دستور `VERIFY`)؛ `limit` = سقف فایل. خروجی: `{"ok": True, "fixed": [...], "considered": int, "skipped": int}` — همیشه `ok=True` (این مسیر هرگز بیلد را قرمز نمی‌کند). منطق:
1. `findings = _open_findings(program)`؛ اگر خالی → `considered=0` و پایان.
2. حلقه روی `(severity, where, what, entry)`:
   - اگر `len(todo_fixed) >= limit`: `skipped += 1` و ادامه (بقیهٔ یافته‌ها دست‌نخورده در دفتر می‌مانند).
   - `target = self._locate(where)`؛ اگر خالی → `skipped += 1` (یافته‌ای که پروژه چنین فایلی ندارد، حدس زده نمی‌شود و در دفتر می‌ماند).
   - `_step(f"todo: {target} ({severity})")`؛ ساخت متن خطای مصنوعی: `"A quality audit of this project reported:\n[severity] where: what"` و `self._rewrite(target, error)`.
   - اگر بازنویسی موفق: `entry["status"] = "addressed"` (جهت دیده‌نشدن مجدد در install بعدی) و افزودن به `todo_fixed`. اگر ناموفق: entry همان `"open"` می‌ماند.
Side effect: جهش در خودِ `program` ورودی (status) — ماندگاری‌اش به فراخوان بستگی دارد (toolchain پس از repairs، `program["repairs"]` را ثبت می‌کند: `toolchain.py:821-829`)؛ در این فایل هیچ ذخیره‌سازی مستقلی برای status انجام نمی‌شود (نامشخص).

**`_locate(self, where: str) -> str`** (خط ۲۶۹–۲۸۹)
موضوعِ یافتهٔ ممیزی را به فایل پروژه تبدیل می‌کند. ۱. متن = `str(where or "").strip()` با `\`→`/`؛ خالی → `""`. ۲. اگر `/` در متن باشد و `_repairable(text)`: همان‌طور که هست برگردانده می‌شود (مسیر معتبر). ۳. وگرنه `stem = _snake(text.rsplit(".", 1)[-1])` — «آخرین عضو پس از نقطه» (نام کلاس/ماژول) به snake_case؛ اگر خالی → `""`. ۴. تطبیق روی فایل‌های روی دیسک: `Path(p).stem == stem and _repairable(p)`؛ **فقط تطبیق یکتا** برگردانده می‌شود (`matches[0] if len(matches) == 1 else ""`) — تطبیق مبهم رد می‌شود نه اینکه «اولی» انتخاب شود. raises ندارد.

**`_blame(self, error: str) -> str`** (خط ۲۹۳–۳۴۹)
مسیر نسبیِ فایل مقصر، یا `""`. ترتیب اولویت (گام‌به‌گام):
1. `error` خالی → `""`.
2. **«cannot import name 'X' from 'module'»** (خط ۳۱۲–۳۲۰): regex `cannot import name ['\"]([\w.]+)['\"] from ['\"]([\w.]+)['\"]`. مهم‌ترین تصمیم: مقصر، **مالکِ نامِ گمشده** است نه فایلِ importer — چون repairِ importer یعنی حذف import یعنی حذف عملکرد. برای `module`، دو حدس به ترتیب: `"/".join(parts) + ".py"` سپس `"/".join(parts) + "/__init__.py"`؛ اولینِ `_repairable` برگردانده می‌شود (assertionهای دستورالعمل مالک هم بازنویسی را پاسخگو نگه می‌دارند).
3. **فریم‌های traceback** (خط ۳۲۲–۳۳۰): همهٔ تطبیق‌های `_FRAME` → `_relative()`؛ لیست candidates **از پایین به بالا** (`reversed`) پیمایش می‌شود — عمیق‌ترین فریمِ داخل پروژه مقصر واقعی است؛ فریم‌های بالاتر فقط importerهای اویند؛ فریم site-packages قبلاً در `_relative` فیلتر شده. اولینِ `_repairable` برمی‌گردد.
4. **«No module named 'pkg.sub.mod'»** بدون فریم (خط ۳۳۶–۳۴۲): فایلِ importer در traceback بوده ولی اگر فقط پیام مانده باشد، تنها فایلی که این‌طور قابل اشتباه است registry است؛ دو حدس: `"/".join(parts[:-1]) + "/__init__.py"` (ترجیح: `__init__`ِ والد) سپس `"/".join(parts) + ".py"`؛ اولینِ `_repairable`.
5. **خطاهای فرانت** (خط ۳۴۴–۳۴۸): به ترتیب `_VITE_FROM` سپس `_VITE_HEAD`؛ اولین `_relative` + `_repairable`.
6. هیچ‌کدام → `""` (یعنی `run` می‌گوید «هیچ‌چیز برای ترمیم خودکار نیست»).

**`_relative(self, path: str) -> str`** (خط ۳۵۱–۳۶۲)
مسیر خطا → مسیر نسبی نسبت به `src`. ۱. `\`→`/`، strip؛ خالی → `""`. ۲. اگر با `root + "/"` شروع شود، پیشوند حذف. ۳. `lstrip("./")` (حذف همهٔ `.` و `/` پیشرو). ۴. اگر `"site-packages"` در متن بماند یا هنوز مطلق باشد → `""` (فایل این پروژه نیست — بازنویسی caller به‌خاطر کال‌کننده‌ی خراب، ترمیم را بدتر می‌کند). ۵. وگرنه متن برگردانده می‌شود.

**`_repairable(self, relative: str) -> bool`** (خط ۳۶۴–۳۷۱)
سه گیت: ۱. خالی یا عضو `PROTECTED_FILES` → False؛ ۲. `self.attempts.get(relative, 0) >= 2` → False (دو بار پاسخِ ردشده = عدم همگرایی؛ دور سوم فقط پول می‌سوزاند — و چون state ماندگار است، بازنشستگی بین jobها هم برقرار است)؛ ۳. وگرنه `self.editor.exists(relative)`.

**`_visible_code(self, relative: str, current: str, error: str) -> str`** (خط ۳۷۵–۴۰۱)
آنچه مدل از فایل می‌بیند. ۱. `len(current) <= 12000` → کل فایل. ۲. وگرنه خطِ فریمِ همان فایل از `_FRAME` در `error` پیدا می‌شود (`frame.group(1)` بعد از `\`→`/` با `endswith(relative)`). ۳. اگر فریمی نبود: log «فایل روی سقف پرامپت است و خطا خطی در آن نام نمی‌برد؛ رد می‌شود» و `""` — یعنی **ترجیح رد کردن بر authoring یک دید بریده‌شده**. ۴. پنجره: `lines = current.splitlines(keepends=True)`؛ `half = 200`؛ `start = max(0, line_no-1-half)`؛ `"".join(lines[start:start+400])`؛ سپس برش نهایی به `_MAX_VISIBLE_CHARS`.

**`_rewrite(self, relative: str, error: str) -> bool`** (خط ۴۰۳–۴۷۱)
هستهٔ بازنویسی یک فایل. ورودی: مسیر نسبی + متن خطا. خروجی: موفقیت بازنویسی. منطق:
1. import موضعی `check_file, extract_code` از `.executor` (خط ۴۰۴).
2. `current = self.editor.read_or_none(relative)`؛ None → False.
3. `visible = self._visible_code(...)`؛ خالی → False.
4. `instruction = self._instruction_for(relative)` — **بازنویسی باید همان قرارداد نوشتار اول را پاس کند**؛ چک‌کردن با instruction خالی باگ قبلی بود: محصولی که «parse می‌شد» ولی هیچ محتوای الزامی نداشت (auth_service بدون هیچ، جدول route بدون import blueprint).
5. حلقهٔ `budget = 2` (دو تلاش با فیدبک؛ خط ۴۲۱):
   - `self.calls_left <= 0` → log و False.
   - `self.calls_left -= 1`؛ پرامپت = `_FIX_PROMPT.format(error=error[-3000:], path=relative, code=visible, context=self._context_for(error, relative))`.
   - `reply = self.ask(prompt, system="You repair one file in an existing project. You reply with the complete file and nothing else.", max_tokens=min(8000, max(1500, len(current)//2 + 1200)))`.
   - **except `lib.AIError`** (خط ۴۳۶–۴۴۴): log و `return False` — قطعی API (کوتا/شبکه/rate limit) مدرکِ «فایل ترمیم‌ناپذیر» نیست؛ شمارندهٔ بازنشستگی **نباید** جلو برود وگرنه یک outage، همهٔ فایل‌هایی را که لمس کرده برای همیشه بازمی‌نشاند (چون state ماندگار است).
   - `self.attempts[relative] += 1` و `_save_state()` — شمارنده فقط «پاسخ» را می‌شمارد نه «دستگاه» (خطای API به‌عنوان شواهد همگرایی حساب نمی‌شود).
   - `fixed = extract_code(reply, relative)`؛ `fatal, soft = check_file(instruction, fixed, relative)`؛ `missing = fatal + soft`.
   - اگر `missing` خالی: `self.editor.overwrite(relative, fixed)` (except `EditorError` → log، False)؛ افزودن یکتا به `self.fixed`؛ `_save_state()`؛ log بایت‌شمار؛ `return True`.
   - وگرنه فیدبک به مدل: `error = error[-2500:] + "\n\nThe rewrite was rejected because it is still missing: " + "; ".join(missing[:6])`؛ log ۴ مورد اول؛ دور بعد.
6. اتمام دو تلاش → `False`.

**`_instruction_for(self, relative: str) -> dict`** (خط ۴۷۳–۴۸۳)
دستورالعمل اصلیِ نویسندهٔ این فایل، برای assertionهایش. import موضعی `_target_of` از `.executor` و `projects`؛ `program = projects.read_json(self.project.program_path, default={}) or {}`؛ حلقه روی `program["instructions"]`؛ اولین instructionای که `_target_of(instruction) == relative` برگردانده می‌شود؛ هیچ‌کدام → `{}`. یعنی هر بار ترمیم یک فایل، `program.json` یک‌بار از دیسک خوانده می‌شود.

**`_siblings(self, relative: str) -> str`** (خط ۴۸۵–۵۰۴)
فهرست نام فایل‌های همسایه در همان پوشه (`self.src / parent`).iterdir فایل‌ها، sort، سقف ۴۰ مورد؛ `OSError` → `""`؛ خالی → `""`. خروجی بلاک `## Files that actually exist in \`parent/\`` با راهنمای «از همین نام‌ها import کن». انگیزه: شایع‌ترین خرابی تولید، import ماژولی است که با نام دیگری نوشته شده؛ لیست پوشه، حدس را به lookup تبدیل می‌کند.

**`_project_files(self) -> str`** (خط ۵۰۶–۵۲۹)
کل درخت پروژه برای خطاهای import: `self.src.rglob("*")` فایل‌ها با حذف مسیرهای حاوی `.lazarus` / `__pycache__` / `.venv`، `relative_to(self.src)`، sort، سقف ۱۲۰ مورد؛ `OSError` → `""`. خروجی بلاک `## The complete project tree` با «فقط از این مسیرها import کن». انگیزه: «No module named 'backend.service.blog_query_service'» بدون دیدن درخت قابل ترمیم نیست — ماژول درست جای دیگری است.

**`_context_for(self, error: str, relative: str) -> str`** (خط ۵۳۱–۵۳۵)
اگر خطا شامل `No module named` یا `cannot import name` باشد: `siblings + project_files` (هر دو)؛ وگرنه فقط `siblings`.

### توابع سطح ماژول

**`_snake(text: str) -> str`** (خط ۵۳۸–۵۴۲)
`PostService` → `post_service`. ۱. `re.sub(r"(?<=[a-z0-9])(?=[A-Z])", "_", text)` — مرز camel را زیرخط می‌کند؛ ۲. هر رشتهٔ غیر `[A-Za-z0-9]` به `_`؛ ۳. `strip("_").lower()`. مصرف: `_locate` برای تطبیق stem فایل‌ها.

**`_open_findings(program: dict) -> list[tuple[str, str, str, dict]]`** (خط ۵۴۵–۵۷۲)
ورودی: `program`. خروجی: تاپل‌های `(severity, where, what, entry)` — بدترین اول. منطق:
1. حلقه روی `program.get("todo") or []`؛ entry فقط اگر dict و `status == "open"`.
2. حلقه روی `entry.get("findings") or []`؛ finding فقط اگر dict.
3. `severity = str(finding.get("severity") or "").strip().lower()`؛ خارج از `_SEVERITY_ORDER` → رد (یادداشت/سلیقه برای انسان می‌ماند).
4. ردیف `(index, severity, str(finding.get("where") or entry.get("check") or ""), str(finding.get("what") or ""), entry)` جمع می‌شود — `where` با فالبک به `check`ِ entry.
5. `sort` بر اساس index (پایدار)؛ خروجی بدون ستون index.
طراحی: خودِ `entry` همراه یافته برمی‌گردد تا فراخوان بتواند `status="addressed"` بگذارد و یافتهٔ ترمیم‌شده در install بعدی دوباره هزینه نسازد.

## ۶) پوشش ترتیبی فایل

| خطوط | چه چیزی هست | چرا لازم است |
|---|---|---|
| ۱–۳۸ | docstring ماژول: فلسفهٔ بستن حلقه («چک‌های قبلی حدس‌اند، این خطای واقعی است»)، چرا متن خطا مهم است (تعمیر علیه نظر مفسر نه نظر خود لازاروس؛ مثال NameErrorِ Blueprint)، دامنهٔ عمداً باریک (فایل موجودِ نام‌برده، بدون مسیر از خودساخته، بدون فایل محافظت‌شده، سقف MAX_ROUNDS) و معرفی مسیر دوم `from_todo` | قرارداد نویسنده؛ هر عدد سقف بعدی اینجا روایت می‌شود |
| ۴۰ | `from __future__ import annotations` | ارزیابی دیرهنگام annotationها |
| ۴۲–۴۴ | importهای stdlib: `json`, `re`, `Path` | state JSON، regexهای خطا، مسیرها |
| ۴۶–۴۸ | importهای داخلی: `lib`, `EditorError`, `PROTECTED_FILES` | مدل/نوشتن اتمی، خطای ادیتور، لیست محافظت‌شدهٔ مشترک |
| ۵۰–۵۹ | `MAX_ROUNDS = 3` + کامنت؛ `MAX_FIX_CALLS = 15` + کامنت طولانی | سقف دور و سقف جمعِ کال‌ها؛ جلوگیری از اسپین و هزینهٔ باز |
| ۶۱–۶۴ | `MAX_FROM_TODO = 6` + کامنت | سقف سخت‌ترِ مسیر audit-محور |
| ۶۶–۶۸ | `_SEVERITY_ORDER` + کامنت | فیلتر و رتبه‌بندی شدت یافته‌ها |
| ۷۰–۷۲ | کامنت یتیم دربارهٔ فایل‌های محافظت‌شده | بازماندهٔ انتقال ثابت به `profiles.PROTECTED_FILES` (نگاه بخش ۴ و ۷) |
| ۷۴–۷۹ | `_MAX_VISIBLE_CHARS = 12_000` و `_VISIBLE_WINDOW_LINES = 400` + کامنت باگ تاریخی برش انتهای فایل | پنجرهٔ دید مدل؛ جلوگیری از «ترمیمِ حذف‌کنندهٔ نیمهٔ ماژول» |
| ۸۱–۸۲ | `_FRAME` | استخراج فریم‌های traceback پایتون |
| ۸۴–۸۷ | `_VITE_FROM` و `_VITE_HEAD` + کامنت esbuild | تشخیص فایل مقصر در خطاهای Vite/Rollup/esbuild |
| ۸۹–۱۱۷ | `_FIX_PROMPT` | پرامپت کامل ترمیم با ۴ جایگاه و ۴ قاعده؛ الزامِ «فقط فایل، بدون فنس/توضیح» |
| ۱۱۹–۱۲۷ | docstring کلاس `Repair` | توجیه تزریق `ask`/`editor` برای تست بی‌شبکه |
| ۱۲۹–۱۴۵ | `__init__` | ساخت نمونه با تزریق وابستگی، بودجه، state اولیه و بارگذاری حافظه |
| ۱۴۷–۱۵۳ | کامنت بلوک persistence | چرا state باید بین install jobها بماند (بازنشستگی یک‌بارهٔ فایل سرسخت، ادامهٔ آبشار) |
| ۱۵۵–۱۶۱ | `_load_state` | خواندن بی‌صدا-متحملِ state |
| ۱۶۳–۱۷۳ | `_save_state` | نوشتن اتمی state با `fixed` سورت‌شده؛ «نیمه‌نوشته بدتر از ناموجود» |
| ۱۷۵–۱۸۳ | `_log` و `_step` | گزارش پیشرفت اختیاری به job |
| ۱۸۵–۲۲۷ | `run` | حلقهٔ اصلی: چک اول، تا `rounds` دورِ (blame → rewrite → check)، خروجی با step نهایی |
| ۲۲۹–۲۴۴ | docstring `from_todo` | روایت: ۸ کال `VERIFY` گران‌ترین no-op بیلد بودند؛ این متد آن‌ها را عملی می‌کند با سقف سخت |
| ۲۴۵–۲۶۷ | بدنهٔ `from_todo` | فیلتر یافته‌ها، محدودیت، ترجمهٔ یافته به خطای مصنوعی، بازنویسی، نشان‌گذاری `addressed` |
| ۲۶۹–۲۸۹ | `_locate` | تبدیل موضوع ممیزی به فایل؛ مسیر معتبر = همان؛ وگرنه stem یکتا |
| ۲۹۱–۳۰۲ | docstring `_blame` (نیمهٔ اول) | چرا از پایین به بالا و چرا فریم site-packages بی‌اهمیت |
| ۳۰۳–۳۲۱ | `_blame` شاخهٔ cannot-import | ترجیح مالک نام بر importer |
| ۳۲۲–۳۳۰ | `_blame` شاخهٔ فریم‌ها | reversed candidates + گیت repairable |
| ۳۳۲–۳۴۲ | `_blame` شاخهٔ No module named | ترجیح `__init__` والد (registry) |
| ۳۴۴–۳۴۹ | `_blame` شاخهٔ Vite و بازگشت نهایی | پوشش فرانت‌اند؛ `""` یعنی ردِ ترمیم خودکار |
| ۳۵۱–۳۶۲ | `_relative` | نسبی‌سازی مسیر + فیلتر site-packages/مطلق |
| ۳۶۴–۳۷۱ | `_repairable` | سه گیت: محافظت‌شده، سابقهٔ ۲ رد، وجود روی دیسک |
| ۳۷۳–۳۸۵ | docstring `_visible_code` | روایت باگ «برش انتهای فایل» و سیاست رد به‌جای دید بریده |
| ۳۸۶–۴۰۱ | بدنهٔ `_visible_code` | کل فایل، یا پنجرهٔ ۴۰۰ خطی حول فریم با سقف ۱۲هزار نویسه |
| ۴۰۳–۴۱۹ | `_rewrite` نیمهٔ اول: import موضعی، خواندن فایل، دید، docstring-کامنت instruction | قرارداد: بازنویسی باید همان assertionهای نوشتار اول را پاس کند |
| ۴۲۱–۴۳۵ | حلقهٔ دو-تلاش `_rewrite`: گیت بودجه، کسر `calls_left`، format پرامپت، `self.ask` با max_tokens پویا | مدیریت بودجهٔ کال و اندازهٔ پاسخ |
| ۴۳۶–۴۴۹ | except AIError + شمارش attempts + save | افتراق «قطعی API» از «عدم همگرایی»؛ شمارنده فقط پاسخ را می‌شمارد |
| ۴۵۱–۴۶۴ | extract → check_file → overwrite → ثبت fixed | گیت محتوایی؛ نوشتن اتمی از طریق editor؛ ثبت و گزارش |
| ۴۶۵–۴۷۱ | فیدبک missing به مدل و پایان حلقه | دو تلاش با فهرست گم‌شده‌ها سپس رد |
| ۴۷۳–۴۸۳ | `_instruction_for` | یافتن instruction اصلی فایل از program.json |
| ۴۸۵–۵۰۴ | `_siblings` | لیست پوشهٔ فایل → تبدیل حدس import به lookup |
| ۵۰۶–۵۲۹ | `_project_files` | درخت کامل پروژه (بدون .lazarus/__pycache__/.venv) برای خطاهای import |
| ۵۳۱–۵۳۵ | `_context_for` | انتخاب context بر اساس نوع خطا |
| ۵۳۷–۵۴۲ | `_snake` | تبدیل نام کلاس/ماژول به stem فایل تولیدی |
| ۵۴۴–۵۵۲ | docstring `_open_findings` | چرا entry همراه یافته برمی‌گردد (جلوگیری از دوباره‌کاری و دوباره‌پرداخت) |
| ۵۵۳–۵۷۲ | بدنهٔ `_open_findings` | فیلتر status/severity، فالبک `where` به `check`، sort بدترین-اول، فرم خروجی |

پوشش: خط ۱ تا ۵۷۲، بدون شکاف.

## ۷) بازبینی سخت‌گیرانه

1. **repair.py:70–72 — کامنت یتیم (کد مردهٔ مستنداتی):** بلوک کامنت «Files that must never be rewritten by a repair…» دیگر هیچ ثابتی زیرش تعریف نشده؛ فهرست واقعی از `profiles.PROTECTED_FILES` می‌آید (خط ۴۸). تست `test_shared_tools.py:63-64` نبودِ literal را قفل کرده، پس حذف عمدی بوده — اما این کامنت الان گمراه‌کننده است و باید به خط ۴۸ چسبانده یا حذف شود.
2. **repair.py:284–285 — stem-matching نام فایل با پسوند را می‌شکند:** در `_locate`، برای `where` بدون `/` (مثل `"auth.py"`)، `text.rsplit(".", 1)[-1]` مقدار `"py"` می‌دهد → `_snake("py")="py"` → تطبیق stem با `"py"` عملاً هیچ‌وقت فایلی پیدا نمی‌کند و یافته رد می‌شود. یافتهٔ ممیزی که فایل را «بدون پوشه اما با پسوند» نامیده باشد قابل ترمیم نیست. لبهٔ خطا؛ مسیر `/`-دار و `Class`/`module` سالم‌اند.
3. **repair.py:359 — `lstrip("./")` بیش از حد حذف می‌کند:** هر توالی نقطه و اسلش پیشرو را می‌خورد؛ مسیر `"../x.py"` یا `".../x.py"` به `"x.py"` تبدیل و ممکن است فایل اشتباهی مقصر اعلام شود (لبهٔ خطای نادر اما واقعی). فیلتر ضد-مطلق بعدش (خط ۳۶۰) فقط مسیرهای ریشه-دار را می‌گیرد، نه این مورد را.
4. **repair.py:142/158/224 + بخش ۵ — معنای `fixed` در خروجی `run`/`from_todo` تاریخی است:** `self.fixed` از state دیسک بار می‌شود (خط ۱۵۹) و هرگز بین jobها خالی نمی‌شود؛ پس `outcome["fixed"]` که `session.py:951-958` برای پیام «N فایل اصلاح شد» می‌خواند می‌تواند شامل فایل‌های ترمیم‌شدهٔ jobهای قبلی هم باشد (شمارش بیش‌ازواقع برای کاربر). عمدی بودنش در این فایل مستند نشده — نامشخص.
5. **repair.py:263 — `entry["status"] = "addressed"` فقط در حافظه:** `from_todo` ورودی `program` را جهش می‌دهد؛ ماندگاری این نشان‌گذاری به ذخیرهٔ `program` توسط فراخوان وابسته است. اگر فراخوان program را ذخیره نکند، install بعدی همان یافته را دوباره (و دوباره با هزینهٔ کال) ترمیم می‌کند. `toolchain` پس از repairs فقط `program["repairs"]` را می‌نویسد (`toolchain.py:821-829`)؛ ذخیرهٔ status از این فایل قابل تضمین نیست — ریسک دوباره‌کاری.
6. **repair.py:187–227 — معنای ناهموار `rounds` در خروجی:** شکستِ «بدون target» یا «rewrite ناموفق» با `rounds=attempt-1` گزارش می‌شود (دوری که شروع شد اما بازنویسی نکرد شمرده نمی‌شود)، در حالی که شکستِ عادی با `rounds=rounds`. مصرف‌کننده‌ای که `rounds` را «تعداد دور اجراشده» بفهمد در حالت‌های مرزی کم‌شمارش می‌گیرد. جزئی.
7. **repair.py:421 — `budget = 2` (متغیر محلی) هم‌نام پارامتر `budget` سازنده و صفت `self.budget`:** خوانش را گمراه می‌کند؛ بودجهٔ per-file واقعاً ثابت ۲ است و ربطی به `self.budget/calls_left` ندارد — فقط نام‌گذاری بد، نه باگ.
8. **repair.py:435 — max_tokens پویا سقفِ خیلی کوتاه ممکن نمی‌سازد:** `min(8000, max(1500, len(current)//2 + 1200))`؛ برای فایل ۳۰۰۰ نویسه‌ای → ~۲۷۰۰ توکن؛ اگر مدل خروجی را با توکن‌های بیشتری (مثلاً ساختار متورم‌شده) برگرداند بریده می‌شود و `extract_code` ناقص می‌گیرد؛ البته `check_file` چنین بازنویسیِ ناقصی را معمولاً رد می‌کند، پس اثرش اتلاف دو تلاش است نه فساد فایل. جزئی/کارایی-هزینه.
9. **repair.py:400–401 — پنجرهٔ دید ممکن است وسط خط بریده شود:** `window[:_MAX_VISIBLE_CHARS]` پس از join، می‌تواند خط آخر را نصفه ببرد؛ مدل در حالت بد، نیم‌خطِ خراب را در بازنویسی کامل می‌آورد. `check_file` گیت است اما توکن هدر می‌رود. جزئی.
10. **repair.py:478–481 — IO تکراری:** `_instruction_for` در هر بازنویسیِ هر فایل `program.json` را کامل از دیسک می‌خواند؛ در آبشار چندفایلی خواندن‌های تکراری؛ کش ساده کفایت می‌کرد. کارایی جزئی.
11. **repair.py:339–342 — حدس‌های `No module named` برای ماژول‌های تودرتو:** برای `a.b.c.d` اول `a/b/c/__init__.py` آزموده می‌شود؛ اگر پروژه از `__init__` خالی استفاده کند و واقعاً `a/b/c/d.py` غایب باشد، ترمیمِ `__init__`ِ والد (مثلاً افزودن re-export) ممکن است مسیر غلطی باشد — اما گیت `_repairable` + assertionها خسارت را محدود می‌کنند. لبهٔ خطای کم‌عمق.
12. **ریسک امنیتی-پرامپت (ساختاری):** متن خطا (خط ۹۵) و محتوای فایل (خط ۱۰۰) verbatim در پرامپت می‌روند؛ خطای تولیدی می‌تواند شامل متن کنترل‌شده از قبل باشد (مثلاً محتوای فایلی که خود مدل نوشته). دامنهٔ خروجی به «بازنویسی همان فایل» + `check_file` + `PROTECTED_FILES` محدود است؛ سطح ریسک: پذیرفته‌شده در طراحی، اما مستند نشده. (ملاحظاتی)
13. **همزمانی (ساختاری):** `_save_state` قفل ندارد؛ دو install job هم‌زمان روی یک `src` می‌توانند state یکدیگر را رونویسی کنند (آخرین‌نویس برنده). با فرض تک-نخ بودن build در session، بی‌اثر؛ مستند نشده. (ملاحظاتی)
14. **TODO/FIXME در کد:** یافت نشد (بدون `# TODO`/`FIXME`).

## ۸) اتصال‌ها

**چه کسانی این فایل را مصرف می‌کنند** (Grep در `src/` و `tests/`):
- `src/lazarus/modules/toolchain.py:377` — `from .repair import Repair` در مسیر quick (`_quick_build`)؛ دور ترمیم capped با `rounds_left` و `repairs["import"]`/`repairs["todo"]` (خط ۴۱۴–۴۴۴).
- `src/lazarus/modules/toolchain.py:662` — همان import در `build` استاندارد؛ `run_with_repair` (۶۸۵–۷۱۴) و `_repair_loop` (۷۱۷–۷۳۷) خروجی `run()` را در `repairs[name]` می‌ریزند؛ رزرو بودجهٔ import/tests (۶۹۲–۷۰۳)؛ `repairs["runtime_agent"]` (۸۰۶)؛ ثبت تاریخچه در `program["repairs"]` (۸۲۱–۸۲۹) و در خروجی build (۸۴۰).
- `src/lazarus/modules/runtime_agent.py:112` — `from .repair import Repair` در درون `run_agent`؛ خطای `repair budget exhausted` (خط ۱۲۱).
- `src/lazarus/modules/session.py:951–958` — خواندن `result["repairs"]` و پیام `"repaired"` فارسی/انگلیسی (`session.py:188` و `:260`)؛ `session.py:934–938` توضیح گذراندن `ask` به build برای ترمیم.
- `src/lazarus/modules/__init__.py:14` — توضیح ماژول در docstring پکیج: «turning a real failure back into a corrected file».
- `src/lazarus/modules/budget.py:22,106,129` — هم‌پوشانی مفهومی: خطای «بدون مدرک دربارهٔ فایل» و ردِ سقف به‌صورت `lib.AIError` که repair می‌گیرد.
- `src/lazarus/modules/executor.py:66` — کامنت اشتراک `_CORRECTION` با repair.
- `src/lazarus/engine/profiles/flask_react_sqlite.py:83` — «single copy of the fact, imported by the repair budget and the runtime…» (PROTECTED_FILES مشترک).
- `tests/test_runtime_repair.py` — تست اصلی لایه: `:29` import ماژول؛ `:162–:202` سازنده/گیت‌ها؛ `:213–:265` موفقیت و تسلیم حلقه؛ `:267–` ردِ پاسخ unparseable؛ `:644–689` آبشار چندگذری؛ `:691–747` بقا روی outage API؛ `:781/:802/:822/:836/:858/:872` از `_open_findings` و `from_todo`؛ `:882–1043` اقتصاد ترمیم (رزرو import/tests، `BankruptRepair`)؛ `:1046–1073` چک فقط یک‌بار؛ `:1079–1093` `_MAX_VISIBLE_CHARS`؛ `:1112–1139` بقای state روی نوشتن نیمه‌کاره.
- `tests/test_shared_tools.py:58–64` — هویتِ `repair.PROTECTED_FILES is profiles.PROTECTED_FILES` + نبودِ literal فایل محافظت‌شده در سورس repair.
- `tests/test_fastmode_fc.py:10,289,301,318,530` — سقف دو-دورهٔ ترمیم quick و قرارداد build ≤8 calls/720s.
- `tests/test_fast_mode_ui.py:179,186` و `tests/test_stop_signal.py:223,264` و `tests/test_runner_hygiene.py:5` — پیام UI «سقف repair پر شد»، مرز توقف، و رفع باگ StopIteration در مسیر ترمیم (متن تست).

**این فایل چه چیزهایی را مصرف می‌کند** (باز):
- `engine.lib`: `ask_ai`، `AIError`، `atomic_write`.
- `engine.editor`: `Editor`، `EditorError` (+ متدهای `read_or_none`، `overwrite`، `exists`، `files`).
- `engine.profiles`: `PROTECTED_FILES`.
- `modules.executor`: `check_file`، `extract_code`، `_target_of` (هر سه import موضعی).
- `modules.projects`: `read_json` (import موضعی).
- قرارداد فراخوان: `check` → شیء با `.ok/.detail` (`toolchain.Step`) و `job` با `.log/.step`.

## بسته‌شدن MRT-08 (PR #59)

حلقهٔ repair در بالای هر راند (پیش از هر rewrite) و داخل `_rewrite` بین پاسخ و نوشتن `job.stopping` را پول می‌کند — پاسخی که در راه است با پرچم توقف drop می‌شود؛ درخت سازگار و ازسرگیری‌پذیر می‌ماند. پروب‌ها: `tests/test_mrt08_stop_contract.py`.
