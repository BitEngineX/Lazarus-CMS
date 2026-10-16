# مستند کامل فایل `tests/test_runtime_repair.py`

> تولیدشده در بازبینی عمیق ۴-عاملی LAZARUS · commit 00c699e · tag v5.13.3 · 2026-10-16

## ۱) شناسنامه

| ویژگی | مقدار |
|---|---|
| مسیر | `tests/test_runtime_repair.py` |
| تعداد خطوط واقعی | ۱۱۴۱ (`wc -l`؛ آخرین خط بدون newline است و Read تا خط ۱۱۴۲ نمایش می‌دهد) |
| حجم | ۴۳٬۸۴۶ بایت |
| نوع فایل | تست pytest (ماژول py) |
| جایگاه در پکیج | بزرگ‌ترین تست ناحیهٔ «اجرا و ترمیم» (runtime + repair)؛ همسایه‌های ناحیه: `test_stop_signal.py`، `test_web.py`، `test_fastmode_fc.py` (که الگوی `FakeProject` را از همین فایل برمی‌دارد) |
| نقش یک‌خطی | سه ادعای لایهٔ اجرا را بدون شبکه اثبات می‌کند: (۱) درختِ backend که import نمی‌شود باید «خراب» گزارش شود نه «وب‌سایت منتشرشده»، (۲) خرابیِ نام‌برده از یک فایل باید بازنویسیِ همان فایل را از روی traceback رقم بزند نه از روی فهرست assertion، (۳) launcher باید API و frontend ساخته‌شده را از یک origin سرو کند |

## ۲) جایگاه در معماری

این فایل دژ تستیِ سه ماژول `src/lazarus/modules/` است: `runtime.py` (اجرای پروژهٔ تولیدشده: import_check، launcher، port، pidfile، start/stop)، `repair.py` (تبدیل خرابی واقعی به بازنویسی فایل) و `toolchain.py` (فقط تابع `build` — توالی pip/npm/import/tests/publish/serve). پایپ‌لاین اصلی LAZARUS بعد از executor به `toolchain.build` می‌رسد؛ این تست دقیقاً همان مرز «خروجی موتور → چیزی که واقعاً بالا می‌آید» را قفل می‌کند — جایی که باگ آخرین بیلد واقعی (NameError روی import اول) از آن عبور کرد. هیچ فایلی در `src/` این تست را import نمی‌کند؛ مصرف‌کنندهٔ آن فقط pytest است (CI: `pytest -q` در `.github/workflows/ci.yml:24`). مالکیت تست: قراردادهای `_blame`/`_rewrite`/`from_todo` در Repair، گیت‌های امنیتی `stop()` (اثبات هویت با argv+token پیش از سیگنال)، قفل‌های بودجهٔ ترمیم (`RESERVE_FOR_CONVERGENCE`، `MAX_ROUNDS`، پنجرهٔ `_MAX_VISIBLE_CHARS`) و ماندگاری state ترمیم در `.lazarus/repair_state.json`.

## ۳) وابستگی‌ها

| واردشده | از کجا | دقیقاً برای چه |
|---|---|---|
| `from __future__ import annotations` (خط ۱۷) | stdlib | سبک annotation معوق |
| `json` (۱۹) | stdlib | نوشتن pidfile فیک با `json.dumps` در `_write_pidfile:366` و `test_status_forgets_a_dead_pid:348` |
| `re` (۲۰) | stdlib | `cascade_ask:662` — استخراج نام فایل از داخل پرامپت ترمیم با `r"contents of \`([^\`]+)\`"` |
| `subprocess` (۲۱) | stdlib | `_spawn:358-362` و `test_stop_escalates...:436-441` — ساخت پروسه‌های واقعی killable |
| `sys` (۲۲) | stdlib | `sys.executable` (۳۶۱/۴۳۷)، `sys.path.insert/remove` (۳۰۸/۳۲۵)، `sys.modules.pop` (۳۲۶-۳۲۹) |
| `textwrap` (۲۳) | stdlib | `dedent` بدنهٔ همهٔ فایل‌های فیک (۶۴ و ۲۱۸/۵۰۴/۵۴۵-۵۸۸/۷۱۹/۸۸۵/۹۷۴/۹۸۵) |
| `pathlib.Path` (۲۴) | stdlib | تایپ‌ها و ساخت مسیر |
| `pytest` (۲۶) | pytest | `tmp_path`، `monkeypatch`، `pytest.importorskip("flask")` (۱۳ بار: ۱۲۱/۱۳۱/۲۱۴/۲۵۰/۲۶۸/۳۰۰/۴۷۲/۴۹۹/۶۵۴/۷۰۳/۹۲۲/۱۰۰۴/۱۰۵۲) |
| `Editor` (۲۸) | `lazarus.engine.editor` | ادیتور واقعی (journalدار) روی `src` پروژهٔ tmp؛ به `overwrite/exists/files/read_or_none` Repair وصل می‌شود |
| `repair as repair_module` (۲۹) | `lazarus.modules` | `Repair`، `MAX_ROUNDS`، `_open_findings`، `_MAX_VISIBLE_CHARS` (برای assert مرزی ۱۰۹۳) |
| `runtime, toolchain` (۳۰) | `lazarus.modules` | `runtime.import_check/write_launcher/status/stop/free_port/run_tests/start` و ثابت‌های `SERVE_FILE/PIDFILE/FIRST_PORT/LAST_PORT`؛ `toolchain.build/Step/RESERVE_FOR_CONVERGENCE` |
| `AIError` (۷۰۱، داخل تابع) | `lazarus.engine.lib` | استثنای فیکِ outage در `test_repair_survives_an_api_outage:707-708` |
| `lib as lazarus_lib` (۱۱۳۱، داخل تابع) | `lazarus.engine` | پچ `atomic_write` با `explode` در `test_repair_state_survives_a_crashed_write:1128-1132` |
| `importlib.util` (۳۱۰، داخل تابع) | stdlib | بارگذاری `serve.py` تولیدی به‌صورت ماژول مستقل (`generated_serve`) |
| `socket` (۳۳۳، داخل تابع) | stdlib | bind-probe در `test_free_port_returns_something_bindable:337-338` |

وابستگی‌های مفهومی (بدون import): `executor.check_file/extract_code/_target_of` (مسیر داخلی `_rewrite`)، `profiles.PROTECTED_FILES` (گیت ضد بازنویسی launcher)، `projects.read_json/write_json` (خواندن/نوشتن pidfile و program.json).

## ۴) ثابت‌ها و متغیرهای سطح ماژول

فایل هیچ ثابت اسکالر سطح ماژول ندارد؛ همهٔ نام‌های سطح ماژول عبارت‌اند از دو کلاس، هشت helper و چهار ثابت داده:

| نام | نوع | مقدار/پیش‌فرض | نقش و اثر |
|---|---|---|---|
| `FakeJob` (۳۳) | کلاس | — | جانشین `jobs.Job`؛ فقط `lines`/`steps` جمع می‌کند و `stopping=False` |
| `FakeProject` (۵۱) | کلاس | — | جانشین `projects.Project`؛ `root/src` و `root/engine` را می‌سازد و `program_path=engine/program.json` را (فقط مسیر، بدون فایل) می‌سازد |
| `_write` (۶۱) | تابع | — | نوشتن فایل نسبی داخل `src` با `dedent`؛ والد را می‌سازد |
| `_minimal_backend` (۶۸) | تابع | `broken=False` | کوچک‌ترین backend چهارفایلی (app/routes/__init__/admin)؛ حالت `broken` دقیقاً شکل باگِ بیلد گذشته است: دکوراتور روی blueprintِ هرگز-ساخته‌نشده |
| `_CASCADE_FIXES` (۵۴۴) | dict[str,str] | ۴ کلید | محتوای اصلاح‌شدهٔ چهار فایل آبشار، کلید = مسیری که پرامپت ترمیم نام می‌برد |
| `_cascade_backend` (۵۹۲) | تابع | — | درخت آبشار: چهار فایل که هر یک فقط بعد از import تمیزِ قبلی، NameError می‌دهد (service→admin→reports→app) |
| `_FIXED_APP` (۸۸۵) | str | کد app.py سالم | پاسخ استانداردِ ask برای ترمیم `backend/app.py` |
| `_patch_happy_install` (۹۰۰) | تابع | — | پچ پنج گام toolchain/runtime به Stepهای موفق (pip/npm-install/build/publish/start با URL `http://localhost:5123/`) |
| `_FIXED_ADMIN` (۹۷۴) | str | کد admin.py سالم | پاسخ ask فاز tests برای admin |
| `_FIXED_REPORTS` (۹۸۵) | str | کد reports.py سالم | پاسخ ask فاز tests برای reports |
| `_program_with_finding` (۷۶۱) | تابع | `severity="critical"` | سازندهٔ program.json فیک با یک todo باز و یک finding |
| `_spawn` (۳۵۸) | تابع | — | `python -c "import time; time.sleep(120)" + argv_tail` با `start_new_session=True` — پروسهٔ واقعیِ کند و killable با argv کنترل‌شده |
| `_write_pidfile` (۳۶۵) | تابع | — | نوشتن `.lazarus-serve.json` با `{pid, port, token, started:0}` |

کلیدهای درونی `_CASCADE_FIXES`: `backend/service.py` (تعریف `DB` و `POSTS`)، `backend/routes/admin.py` (تعریف `admin_bp` + import سرویس)، `backend/routes/reports.py` (تعریف `reports_bp`)، `backend/app.py` (تعریف `MAX_PAGE_SIZE`).

## ۵) کلاس‌ها و توابع

### کلاس‌های جانشین (helper)

**`class FakeJob` (۳۳–۴۸)** — امضا: `__init__(self)`. صفات: `lines: list[str]`، `steps: list[str]`، `stopping=False`. متدها: `log(line)→append`، `step(line)→append`، `plan(total)→pass`. قرارداد: رابط duck-typed که `repair.Repair` و `runtime.import_check` رویش log/step می‌نویسند؛ `stopping=False` یعنی گیت توقف `toolchain.build` هرگز فعال نمی‌شود.

**`class FakeProject` (۵۱–۵۸)** — امضا: `__init__(self, root: Path)`. صفات: `root`، `src=root/src` (mkdir)، `program_path=root/engine/program.json` (فقط Path؛ فایل هرگز ساخته نمی‌شود → `projects.read_json(default={})` در `_instruction_for` و `build` خالی برمی‌گرداند). عمداً نه `activate` دارد نه `set_name` — همان دو متدی که `toolchain`/`session` از پروژهٔ واقعی می‌خواهند؛ اگر مسیر کد به متد تازه‌ای برسد، شکست `AttributeError` در میانهٔ تست است (ریسک مشترک با `test_fastmode_fc.py`).

### توابع کمکی

**`_write(src: Path, relative: str, text: str) -> Path` (۶۱–۶۵)** — ورودی: ریشه، مسیر نسبی، متن. خروجی: Path نوشته‌شده. گام‌ها: (۱) `parent.mkdir(parents=True, exist_ok=True)`؛ (۲) `write_text(textwrap.dedent(text), utf-8)`. عوارض: FS. قرارداد: indentation هرمسطحِ رشته‌های داخل تست را می‌زند.

**`_minimal_backend(src: Path, *, broken: bool = False) -> None` (۶۸–۱۱۲)** — چهار فایل می‌نویسد: `backend/__init__.py` خالی؛ `backend/app.py` با `create_app()` که `register_blueprints(app)` را صدا می‌زند؛ `backend/routes/__init__.py` با `from .admin import admin_bp` و ثبت آن؛ `backend/routes/admin.py` — در حالت سالم (۱۰۲-۱۱۱) `admin_bp = Blueprint("admin", __name__)` قبل از دکوراتور، در حالت `broken` (۹۶-۱۰۰) دکوراتور روی نام تعریف‌نشده — «دقیقاً شکلی که آخرین بیلد منتشر کرد» (docstring ۷۲-۷۴). قرارداد: دوتایی «parse می‌شود ولی import نمی‌شود» را بازتولید می‌کند.

**`_spawn(argv_tail: list[str]) -> subprocess.Popen` (۳۵۸–۳۶۲)** — پروسهٔ واقعی `sys.executable -c "import time; time.sleep(120)" + argv_tail` با `stdin=DEVNULL` و `start_new_session=True` (گروه پروسهٔ مستقل، مثل سرور واقعیِ `runtime.start`). صداکننده‌ها در `finally` می‌کشند.

**`_write_pidfile(src: Path, pid: int, port: int, token: str) -> None` (۳۶۵–۳۶۸)** — pidfile فیک با کلیدهای `{pid, port, token, started:0}` — همان طرح `_record` واقعی (runtime.py:256-259) با `started` صفر.

**`_program_with_finding(where: str, *, severity: str = "critical") -> dict` (۷۶۱–۷۶۹)** — برمی‌گرداند `{"todo": [{"check": "contract_conformance", "section": "backend", "status": "open", "findings": [{"severity", "where", "what": "the endpoint ignores its declared auth level", "fix": "apply the decorator"}]}]}`. رشتهٔ `what` بعداً در assert «کلام audit به مدل رسید» (۸۰۹) قفل می‌شود.

**`_cascade_backend(src) -> None` (۵۹۲–۶۴۱)** — آبشار واقعی: `app.py` خط `DEFAULT_PAGE_SIZE = MAX_PAGE_SIZE` (NameError)، `routes/__init__.py` دو blueprint را ثبت می‌کند، `admin.py` بدون import Blueprint و با import از `..service`، `reports.py` بدون import Blueprint، `service.py` خط `POSTS = list(DB)`. هر فایل فقط بعد از تمیزشدن قبلی‌ها در traceback ظاهر می‌شود (docstring ۵۹۳: «four files, each raising NameError on import, revealed one per pass»).

**`_patch_happy_install(monkeypatch) -> None` (۹۰۰–۹۱۱)** — پنج پچ: `toolchain.install_backend/install_frontend/build_frontend/publish` → Step موفق؛ `runtime.start` → `Step("serve", True, "http://localhost:5123/")`. اثر جانبی مهم: چون `runtime.start` واقعی اجرا نمی‌شود، `status(src)` برنمی‌گردد running → `smoke_probe` زودسته `Step("smoke", True, "server not running...")` می‌دهد (runtime.py:482-484) و `runtime_agent.run` با `_site_url` ثبت‌نشده زودسته `{ok: True}` برمی‌گردد (runtime_agent.py:108-110) — برای همین تست‌ها بی‌سروصدا no-op اند.

### ثابت‌های داده

**`_CASCADE_FIXES` (۵۴۴–۵۸۹)** — توضیح در بخش ۴. **`_FIXED_APP` (۸۸۵–۸۹۷)**، **`_FIXED_ADMIN` (۹۷۴–۹۸۳)**، **`_FIXED_REPORTS` (۹۸۵–۹۹۴)** — رشته‌های کد سالم که همیشه با `.strip() + "\n"` نرمال می‌شوند.

---

### گروه ۱: تست دود import (بنر خط ۱۱۴–۱۱۶)

**`test_import_check_passes_on_a_tree_that_imports` | خط ۱۱۸–۱۲۴ | سناریو:** درخت سالم باید از `runtime.import_check` سبز بیرون بیاید. **گام‌ها:** (۱) FakeProject + `_minimal_backend` سالم؛ (۲) `importorskip("flask")`؛ (۳) `step = runtime.import_check(project.src)` (زیرفرایند واقعی با `sys.executable` چون venv نیست). **assertهای کلیدی:** `step.ok` با پیام `step.detail`. **قرارداد قفل‌شده:** درخت سالم → `Step("import", True)`؛ import_check هیچ مثبت-کاذبی روی کد parseشوندهٔ سالم نمی‌سازد.

**`test_import_check_catches_the_undefined_blueprint` | خط ۱۲۷–۱۳۶ | سناریو:** «خرابی‌ای که منتشر شد» — پایتون معتبر، NameError روی import. **گام‌ها:** `_minimal_backend(broken=True)`؛ `import_check`. **assertهای کلیدی:** `not step.ok`؛ `"admin_bp" in step.detail`؛ `"NameError" in step.detail`. **قرارداد قفل‌شده:** traceback به‌صورت verbatim داخل `detail` برمی‌گردد (runtime.py:364، ۴۰۱) — همان ورودی‌ای که Repair مستقیم به مدل می‌دهد؛ سقف `_OUTPUT_TAIL=4000` کافی است.

**`test_import_check_reports_a_missing_module_by_name` | خط ۱۳۹–۱۵۲ | سناریو:** باگ `m_` — رجیستری نامی را import می‌کند که هیچ فایلی به آن نام نیست. **گام‌ها:** backend سالم؛ بازنویسی `backend/routes/__init__.py` به `from .m_admin import admin_bp`؛ `import_check`. **assertهای کلیدی:** `not step.ok`؛ `"m_admin" in step.detail`. **قرارداد قفل‌شده:** «No module named ...» با نام دقیق ماژول در detail می‌آید و blame بعداً می‌تواند رجیستری (`__init__.py`) را مقصر کند. ⚠️ نکتهٔ سخت‌گیرانه: این تست برخلاف دو همسایهٔ خود `importorskip("flask")` ندارد (بخش ۷-بند۲).

### گروه ۲: Blame — مقصر کدام فایل است؟ (بنر ۱۵۵–۱۵۷)

**`test_blame_picks_the_deepest_project_frame` | خط ۱۵۹–۱۷۱ | سناریو:** انتخاب عمیق‌ترین فریم داخل پروژه. **گام‌ها:** Repair با `ask=lambda: ""` و Editor واقعی؛ traceback دستی سه‌فریمی (app → routes/__init__ → admin) + NameError. **assertهای کلیدی:** `fixer._blame(traceback) == "backend/routes/admin.py"`. **قرارداد قفل‌شده:** پیمایش معکوس فریم‌های `_FRAME` و اولین repairable از انتها (repair.py:322-330) — «عمیق‌ترین فریم داخل پروژه، نه importکننده‌اش».

**`test_blame_ignores_site_packages` | خط ۱۷۴–۱۸۵ | سناریو:** فریم site-packages نباید مقصر شود. **گام‌ها:** traceback با فریم دوم `/usr/lib/python3/site-packages/flask/app.py`. **assertهای کلیدی:** blame == `backend/routes/admin.py`. **قرارداد قفل‌شده:** `_relative` رشتهٔ حاوی `site-packages` را می‌ریزد (repair.py:360-361) — «بازنویسی caller به‌خاطر خرابی callee همان است که حلقهٔ ترمیم را بدتر می‌کند».

**`test_blame_returns_nothing_for_a_failure_about_no_file` | خط ۱۸۸–۱۹۴ | سناریو:** خطای pip (`Could not find a version that satisfies the requirement flask==999`) هیچ فایلی را نام نمی‌برد. **گام‌ها:** `_blame` روی آن رشته. **assertهای کلیدی:** `== ""`. **قرارداد قفل‌شده:** خطای بی‌فایل = هیچ فراخوانی مدل (مسیر `run` قبل از `_rewrite` تمام می‌شود، repair.py:204-210) — پایهٔ صرفه‌جویی `run_with_repair`.

**`test_blame_never_targets_the_launcher` | خط ۱۹۷–۲۰۶ | سناریو:** «serve.py را لازاروس نوشته؛ traceback نباید باعث بازنویسی‌اش شود». **گام‌ها:** `runtime.write_launcher(src)`؛ traceback تک‌فریمی از `serve.py` + Boom. **assertهای کلیدی:** `== ""`. **قرارداد قفل‌شده:** `PROTECTED_FILES` (شامل LAUNCHER_FILE="serve.py") در `_repairable` (repair.py:364-365) — لانچر دست‌نیافتنی است.

### گروه ۳: حلقهٔ repair (بنر ۲۰۹–۲۱۱)

**`test_repair_fixes_the_undefined_blueprint_and_the_check_then_passes` | خط ۲۱۳–۲۴۷ | سناریو:** مسیر کامل موفق: خرابی → blame → rewrite → check سبز. **گام‌ها:** backend broken؛ `ask` فیک که `fixed_file` (تعریف admin_bp) برمی‌گرداند و پرامپت را در `calls` جمع می‌کند؛ `fixer.run(check)` با `check=import_check`. **assertهای کلیدی:** `outcome["ok"]`؛ `fixed == ["backend/routes/admin.py"]`؛ `rounds == 1`؛ `"NameError" in calls[0]`؛ `"Files that actually exist" in calls[0]`. **قرارداد قفل‌شده:** (۱) پرامپت حاوی خطای واقعی است نه فهرست assertion (فلسفهٔ repair.py:17-23)؛ (۲) context همسایه‌ها با سربرگ دقیق `## Files that actually exist in \`routes/\`` (repair.py:502) داخل پرامپت هست؛ (۳) `fixed` مسیر نسبی است و `rounds` تعداد راند مصرفی.

**`test_repair_gives_up_rather_than_looping` | خط ۲۴۹–۲۶۴ | سناریو:** مدلی که همیشه همان فایل خراب را برمی‌گرداند نباید loop بی‌نهایت بسازد. **گام‌ها:** `ask` ثابتِ پاسخ خراب (`@admin_bp.route(...)` بدون تعریف)؛ `fixer.run(check, rounds=MAX_ROUNDS)`. **assertهای کلیدی:** `not outcome["ok"]`؛ `outcome["rounds"] <= repair_module.MAX_ROUNDS`. **قرارداد قفل‌شده (اسمّی):** تسلیم پس از سقف راندها. ⚠️ یافتهٔ سخت‌گیرانهٔ اصلی (بخش ۷-بند۱): در عمل پاسخِ خراب قبل از هر overwrite توسط گیت fatalِ `_undefined_decorators` (executor.py:260-261) رد می‌شود؛ `_rewrite` دو تلاش داخلی‌اش (repair.py:421) را می‌سوزاند و False می‌دهد → `rounds=0` و `MAX_ROUNDS` هرگز تمام نمی‌شود؛ assert ضعیف `<=` این را تشخیص نمی‌دهد.

**`test_repair_does_not_write_an_unparseable_reply` | خط ۲۶۷–۲۷۹ | سناریو:** پاسخ unparseable هرگز روی دیسک نمی‌رود. **گام‌ها:** `ask=lambda: "def broken(:\n"`؛ `run(..., rounds=1)`؛ مقایسهٔ متن فایل قبل/بعد. **assertهای کلیدی:** `not outcome["ok"]`؛ محتوای `backend/routes/admin.py` دست‌نخورده. **قرارداد قفل‌شده:** `check_file` خطای parse را fatal می‌کند (executor.py:249-251) و `overwrite` فقط بعد از پاک‌بودن `missing` (repair.py:452-459) — «نوشتنِ خراب از نبودنِ فایل بدتر است».

### گروه ۴: launcher (بنر ۲۸۲–۲۸۴)

**`test_launcher_is_written_and_parses` | خط ۲۸۶–۲۹۰ | سناریو:** launcher تولیدیِ قطعی باید فایل شود و کامپایل شود. **گام‌ها:** `runtime.write_launcher(src)`؛ `compile(..., "exec")`. **assertهای کلیدی:** `path.is_file()`؛ compile بدون خطا. **قرارداد قفل‌شده:** `serve.py` همیشه syntactically-valid است — چون از قالب `_SERVE_TEMPLATE` می‌آید نه از مدل (runtime.py:83، ۱۸۹-۱۹۳).

**`test_launcher_serves_api_and_frontend_from_one_origin` | خط ۲۹۳–۳۲۹ | سناریو:** «یک پروسه، یک origin» — نقطهٔ وجودی launcher. **گام‌ها:** backend سالم؛ `frontend/dist/index.html` با `<h1>home</h1>`؛ `write_launcher`؛ بارگذاری serve.py با `importlib.util.spec_from_file_location("generated_serve", ...)`؛ `module._load_app()` → `module._mount_frontend(app)` → `app.test_client()`؛ در `finally`: حذف مسیر از `sys.path` و پاک‌کردن چهار کلید `backend*` از `sys.modules`. **assertهای کلیدی:** `GET /api/posts → 200`؛ بدنهٔ `/` حاوی `home`؛ مسیر client-side `/posts/hello-world` هم shell را برمی‌گرداند (`b"home"`). **قرارداد قفل‌شده:** `_load_app` هر دو سبک (`create_app` و app ماژول-سطحی) را می‌پذیرد؛ fallback مسیرِ فایل‌نشده به `index.html` (runtime.py:152-158) — SPA router کار می‌کند؛ API پیشوند خودش را نگه می‌دارد. ⚠️ نشتی ظریف sys.path — بخش ۷-بند۳.

**`test_free_port_returns_something_bindable` | خط ۳۳۲–۳۳۸ | سناریو:** پورت آزاد واقعاً bind‌شدنی است. **گام‌ها:** `port = runtime.free_port()`؛ bind-probe واقعی روی `127.0.0.1:port`. **assertهای کلیدی:** `FIRST_PORT <= port <= LAST_PORT` (۵۱۰۰..۵۱۹۹)؛ bind بدون استثنا. **قرارداد قفل‌شده:** بازهٔ ۵۱۰۰-۵۱۹۹ و bind-probe واقعی (runtime.py:224-234).

**`test_status_is_false_when_nothing_was_started` | خط ۳۴۱–۳۴۳ | سناریو:** بدون pidfile، status صادقانه منفی است. **assert:** `runtime.status(src)["running"] is False`. **قرارداد:** `status` روی مسیر خالی `{running: False, pid: 0, port: 0, url: ""}` می‌دهد (runtime.py:332-334).

**`test_status_forgets_a_dead_pid` | خط ۳۴۶–۳۵۱ | سناریو:** pid مرده = رکورد دروغ، باید فراموش شود. **گام‌ها:** pidfile با `pid=999_999_999`؛ `status`. **assertها:** `running is False`؛ فایل pidfile حذف شده. **قرارداد:** `_forget` بعد از `_alive(pid)==False` (runtime.py:338-340) — خودپاک‌سازی pidfile.

### گروه ۵: stop() باید قبل از سیگنال، هویت را ثابت کند (بنر ۳۵۴–۳۵۶)

**`test_stop_refuses_to_signal_a_recycled_pid` | خط ۳۷۱–۳۸۶ | سناریو:** «C1: سرور ثبت‌شده مرد، OS پورت PID را به یک بی‌گناه داد و stop() قبلاً فقط با عدد SIGTERM می‌زد» (docstring ۳۷۲-۳۷۶). **گام‌ها:** `innocent = _spawn([])` (argv بدون serve.py و token)؛ pidfile با pid بی‌گناه، پورت ۵۱۵۵، token `deadbeef`؛ `runtime.stop(src)`؛ در `finally` kill+wait. **assertهای کلیدی:** `stop(...) is False`؛ `innocent.poll() is None` (بی‌گناه زنده)؛ pidfile حذف شده («دروغ رفته»). **قرارداد قفل‌شده:** اثبات هویت با `_is_ours` (argv باید `serve.py` **و** token را داشته باشد — runtime.py:307-321) قبل از هر سیگنال؛ حذف رکورد حتی هنگام ردِ سیگنال (runtime.py:600).

**`test_status_refuses_a_recycled_pid` | خط ۳۸۹–۳۹۹ | سناریو:** PID بازیافت‌شده نباید «سایت زنده» گزارش شود. **گام‌ها:** همان سناریو با `status`. **assertها:** `running is False`؛ pidfile حذف. **قرارداد:** همان گیت در مسیر خواندن (runtime.py:341-343) — هر دو مصرف‌کنندهٔ pidfile محافظت می‌شوند.

**`test_stop_refuses_a_foreign_lazarus_server` | خط ۴۰۲–۴۱۳ | سناریو:** «شکل argv درست، token غلط: سرور پروژهٔ دیگر باید زنده بماند». **گام‌ها:** پروسه با `serve.py --port 5166 --serve-token their-token`؛ pidfile ما با `our-token`. **assertها:** `stop(...) is False`؛ پروسهٔ خارجی زنده. **قرارداد:** token = اثباتِ هویت بین پروژه‌ها؛ تطبیق پورت به‌تنهایی کافی نیست (runtime.py:319-320).

**`test_stop_kills_the_verified_server` | خط ۴۱۶–۴۲۹ | سناریو:** «مسیر خوشحال: argv و token هر دو می‌خوانند، پس سیگنال می‌رود». **گام‌ها:** پروسهٔ ما با همان token؛ stop؛ `finally` پاک‌سازی. **assertها:** `stop(...) is True`؛ `ours.wait(timeout=15) != 0` («terminated, not exited»)؛ pidfile حذف. **قرارداد:** زنجیرهٔ سیگنال `_terminate_pid` (SIGTERM→wait→SIGKILL، runtime.py:604-620) کار می‌کند و True فقط برای توقفِ واقعی است.

**`test_stop_escalates_to_sigkill_when_sigterm_is_ignored` | خط ۴۳۲–۴۵۰ | سناریو:** «سروری که SIGTERM را قورت می‌دهد بعد از مهلت، SIGKILL می‌گیرد». **گام‌ها:** `_STOP_GRACE` با monkeypatch به `0.5` ثانیه (تست‌پذیری — ثابت واقعی ۸.۰s، runtime.py:61)؛ پروسه با `signal.SIG_IGN` برای SIGTERM و argv فیکِ حاوی serve.py/token بعد از `-c` script؛ stop. **assertها:** `stop(...) is True`؛ `wait(timeout=15) != 0`. **قرارداد:** escalation SIGKILL بعد از grace (runtime.py:614-620) و پچ‌پذیری grace برای تست. نکتهٔ فنی: آرگومان‌های بعد از `-c` script تبدیل به `sys.argv` می‌شوند، پس `/proc/<pid>/cmdline` (یا fallback `ps`) آن‌ها را می‌بیند — هویت بدون سرور واقعی Flask ثابت می‌شود.

**`test_free_port_does_not_hand_out_the_same_port_twice` | خط ۴۵۳–۴۵۷ | سناریو:** «وگرنه دو فراخوان در یک پروسه برای یک bind مسابقه می‌گذارند (TOCTOU)». **گام‌ها:** دو `free_port()` پشت‌سرهم. **assert:** `first != second`. **قرارداد:** جدول رزرو in-process با TTL ۶۰s (runtime.py:205-206، ۲۲۱-۲۲۶) — مشاورهٔ ضد-مسابقهٔ درون‌پروسه‌ای.

### گروه ۶: توالی build (بنر ۴۶۰–۴۶۲)

**`test_build_refuses_to_publish_a_tree_that_does_not_import` | خط ۴۶۴–۴۹۵ | سناریو:** «ادعایی که مهم‌ترین است: درخت خراب = شکست، نه سایت» (docstring ۴۶۶-۴۷۱). **گام‌ها:** backend broken؛ `repair=False` (پس `fixer=None`)؛ پنج monkeypatch: install_backend/install_frontend/build_frontend/publish (publish داخلش `published.append("yes")`) و `runtime.start`. **assertهای کلیدی:** `not result["ok"]`؛ `result["failed"] == "import"`؛ `published == []`؛ `result["url"] == ""`. **قرارداد قفل‌شده:** (۱) حلقهٔ for/else در build: publish/serve فقط وقتی import سبز است اجرا می‌شود (toolchain.py:749-761)؛ (۲) صادقگی `url`: هیچ step serve موفقی = رشتهٔ خالی (toolchain.py:832)؛ (۳) `failed` نام اولین step قرمز.

**`test_build_repairs_then_publishes_and_serves` | خط ۴۹۸–۵۳۸ | سناریو:** build با ask فیک، خرابی import را ترمیم، منتشر و «سرو» می‌کند. **گام‌ها:** backend broken؛ همان پنج پچ خوشحال؛ `toolchain.build(project, output, ask=...)` (repair پیش‌فرض True). **assertهای کلیدی:** `result["ok"]`؛ `result["url"] == "http://localhost:5123/"`؛ `result["repairs"]["import"]["ok"] is True`؛ `["fixed"] == ["backend/routes/admin.py"]`. **قرارداد قفل‌شده:** (۱) `converge("import", ...)` + ثبت در `repairs` (toolchain.py:716-738، ۷۵۲-۷۵۴)؛ (۲) قرارداد `result["repairs"]` که session.py می‌خواند؛ (۳) `run_tests` واقعی با «no venv, nothing to run» سبز می‌گذرد (runtime.py:432-433)؛ (۴) `from_todo` با program.json غایب no-op است؛ (۵) `smoke_probe`/`runtime_agent` در نبود سایت واقعی زودسته ok می‌شوند. کامنت ۵۳۳-۵۳۵: «build() repair history per failing step ({"import": {...}}) می‌نویسد که session.py می‌خواند».

### گروه آبشار (۵۴۱–۶۸۹)

**`test_build_repairs_a_cascade_longer_than_one_pass` | خط ۶۴۴–۶۸۸ | سناریو:** «خرابی‌ای که آخرین بیلد زنده را کشت، در مقیاس کامل» — یک `Repair.run` سه راند است و آبشار NameError در هر راند یک فایل لو می‌دهد؛ چهار فایل خراب در یک pass همگرا نمی‌شود (docstring ۶۴۵-۶۵۳). **گام‌ها:** `_cascade_backend`؛ `cascade_ask` که با regex `contents of \`([^\`]+)\`` نام فایل را از پرامپت بیرون می‌کشد (۶۶۲-۶۶۵: با assert داخلی «پرامپت نام فایل ندارد») و محتوای اصلاح از `_CASCADE_FIXES` برمی‌گرداند؛ پنج پچ خوشحال؛ `build(project, output, ask=cascade_ask)`. **assertهای کلیدی:** `result["ok"]`؛ `repairs["import"]["ok"] is True`؛ `sorted(fixed) == sorted(_CASCADE_FIXES)`؛ `sorted(calls) == sorted(_CASCADE_FIXES)` (دقیقاً یک فراخوان به‌ازای هر فایل — کامنت ۶۸۶-۶۸۷: pass اول سه راند را روی service/admin/reports می‌گذارد و فقط pass دوم به app.py می‌رسد). **قرارداد قفل‌شده:** (۱) حلقهٔ converge progress-driven: ادامه تا وقتی هر pass چیزی می‌نویسد و بودجه هست (toolchain.py:716-738) — رفع مستقیم عدم‌تقارن import/tests؛ (۲) هر پاسخ سالم دقیقاً یک call می‌خورد (دو تلاش درون `_rewrite` صرف ردشدن می‌شود نه موفقیت)؛ (۳) بودجهٔ `MAX_FIX_CALLS=15` چهار call آبشار را جا می‌دهد.

### گروه خرابی‌ها و مصونیت‌ها (۶۹۱–۷۵۵)

**`test_repair_survives_an_api_outage` | خط ۶۹۱–۷۳۴ | سناریو:** «outage وسط ترمیم، مدرن بر unfixable بودن فایل نیست» — ask_ai زیرش با backoff retry کرده؛ وقتی باز هم AIError می‌دهد، بازنویسی باید با ظرافت شکست بخورد و شمارندهٔ بازنشستگیِ per-file صفر بماند «چون attempts persist می‌شود و outage که شاهد همگرایی حساب شود فایل را برای همهٔ installهای آینده بازنشسته می‌کند» (docstring ۶۹۲-۶۹۹). **گام‌ها:** `boom` که `AIError("quota exhausted after retries")` می‌دهد؛ Repair اول با `ask=boom` و job فیک → `run`؛ Repair دومِ «recovered» با پاسخ سالم روی همان پروژه → `run`. **assertهای کلیدی:** `outcome["ok"] is False`؛ `outcome["fixed"] == []`؛ `fixer.attempts.get("backend/routes/admin.py", 0) == 0`؛ run دوم: `ok is True` و `fixed == ["backend/routes/admin.py"]`. **قرارداد قفل‌شده:** AIError در `_rewrite` گرفته می‌شود و روی `attempts` نمی‌شمارد (repair.py:436-447 — «شمارنده replies را می‌شمارد نه dialها»)؛ state persisted بین دو نمونهٔ Repair خوانده می‌شود و شمارندهٔ صفر مانعِ ترمیم بعدی نیست.

**`test_build_still_stops_at_a_failed_install` | خط ۷۳۷–۷۵۴ | سناریو:** شکست pip بدون ask (بدون repair) باید build را همان‌جا متوقف کند. **گام‌ها:** `install_backend` → `Step("pip", False, "no such package")`؛ `install_frontend` داخلش `reached.append("npm")`. **assertها:** `not result["ok"]`؛ `failed == "pip"`؛ `reached == []`. **قرارداد:** توقف سخت بعد از اولین step قرمز وقتی repair فعال نیست (toolchain.py:740-748 — `break` حلقهٔ pip/npm).

### گروه ۷: دفتر todo که هیچ‌کس نمی‌خواند (بنر ۷۵۷–۷۵۹)

**`test_open_findings_are_sorted_worst_first` | خط ۷۷۲–۷۸۳ | سناریو:** یافته‌های باز به‌ترتیب شدت. **گام‌ها:** program با دو finding باز (warning a، critical b) و یک entry `clear` با critical نامربوط؛ `_open_findings(program)` مستقیم. **assertها:** `["critical", "warning"]` و `["b", "a"]`. **قرارداد:** فیلتر status=="open"، فیلتر شدت عضو `_SEVERITY_ORDER = (critical, blocker, high, error, warning)` (repair.py:68)، sort پایدار بر ایندکس شدت؛ entryهای clear نادیده.

**`test_a_finding_is_acted_on_and_marked_addressed` | خط ۷۸۶–۸۰۹ | سناریو:** «هشت فراخوانی VERIFY دیگر no-op نیستند». **گام‌ها:** finding با `where="backend/routes/admin.py"`؛ ask فیک که پاسخ سالم می‌دهد و پرامپت‌ها را جمع می‌کند؛ `fixer.from_todo(program)`. **assertهای کلیدی:** `outcome["fixed"] == ["backend/routes/admin.py"]`؛ `program["todo"][0]["status"] == "addressed"`؛ `"declared auth level" in prompts[0]`. **قرارداد قفل‌شده:** (۱) مسیر مستقیم `_locate` برای مسیرِ دارای `/`؛ (۲) متن audit عیناً به مدل می‌رسد (قالب خطای from_todo، repair.py:260-261)؛ (۳) entry فقط بعد از rewrite موفق به addressed تغییر می‌کند (repair.py:262-263) — «یافته‌ای که بازنویسی تولید کرد نباید دوباره پیشنهاد شود».

**`test_a_finding_naming_a_class_is_matched_to_its_file` | خط ۸۱۲–۸۲۷ | سناریو:** یافته‌ای که نام کلاس می‌دهد (`PostService`) باید به فایلش (`backend/services/post_service.py`) بخورد. **گام‌ها:** نوشتن فایل کلاس؛ `from_todo` با پاسخ ask `class PostService:\n    pass\n`. **assert:** `fixed == ["backend/services/post_service.py"]`. **قرارداد:** `_locate` بدون `/` → `_snake("PostService") == "post_service"` → تطبیق stem روی `editor.files()`؛ تطبیق یکتا فقط (repair.py:269-289).

**`test_a_finding_about_nothing_on_disk_is_left_alone` | خط ۸۳۰–۸۴۴ | سناریو:** یافته‌ای که هیچ چیز روی دیسک نیست رها می‌شود — «هزینهٔ رد کردن، رکورد کهنه است؛ هزینهٔ رد نکردن، پروسهٔ مرده» (مفهوم runtime؛ اینجا: حدس نزدن audit). **گام‌ها:** `where="SomethingThatWasNeverWritten"`؛ ask فیک که هر صدا را ثبت می‌کند. **assertها:** `fixed == []`؛ `skipped == 1`؛ `called == []` («برای فایل ناموجود call خرج نشد»)؛ `status` هنوز `"open"` («یافته گم نشد»). **قرارداد:** locate ناموفق = بدون هیچ فراخوانی مدل؛ ledger دست‌نخورده.

**`test_a_todo_pass_is_bounded` | خط ۸۴۷–۸۶۳ | سناریو:** یک pass مسیر audit سقف دارد. **گام‌ها:** ۸ فایل `backend/utils/helper{i}.py`؛ program با ۸ finding `where=f"helper{i}"`؛ `from_todo(program, limit=3)`. **assertها:** `len(fixed) == 3`؛ `skipped == 5`. **قرارداد:** پارامتر `limit` (پیش‌فرض `MAX_FROM_TODO=6`) سخت است؛ باقی‌مانده‌ها skipped می‌شوند نه نادیده‌ی بی‌شمار. (تطبیق stem با نام بدون پسوند `helper0` هم به‌طور ضمنی قفل می‌شود.)

**`test_low_severity_notes_are_not_acted_on` | خط ۸۶۶–۸۷۸ | سناریو:** note و تذکر سبک برای انسان است نه مدل. **گام‌ها:** finding با `severity="note"`؛ ask ثبت‌کننده. **assertها:** `considered == 0`؛ `called == []`. **قرارداد:** شدت خارج از `_SEVERITY_ORDER` قبل از هر چیز فیلتر می‌شود (repair.py:560-562) و در `considered` هم نمی‌آید.

### گروه ۸: اقتصاد repair — T3.5 (بنر ۸۸۱–۸۸۳)

**`test_the_tests_phase_converges_like_the_import_phase` | خط ۹۱۴–۹۷۱ | سناریو:** «عدم‌تقارنی که بازبینی اندازه گرفت» — قبلاً حلقهٔ import چند-فایلی ترمیم می‌کرد ولی حلقهٔ tests یک run و یک re-check داشت (سه فایل در برابر پانزده)؛ الان هر دو فاز یک حلقهٔ progress-driven مشترک دارند و آبشارِ دو endpoint در یک install ترمیم می‌شود (docstring ۹۱۵-۹۲۱). **گام‌ها:** backend سالم + `reports.py` اضافه؛ `_patch_happy_install`؛ `fake_run_tests` که تا نبودن نشانگر `# REPAIRED-ADMIN`/`# REPAIRED-REPORTS`، Step قرمز با traceback دست‌سازِ نام‌برده از فایل مربوطه برمی‌گرداند (۹۳۸-۹۵۱)؛ پچ `runtime.run_tests`؛ `ask` که روی متن خطا dispatch می‌کند و نشانگر را «در END» پاسخ می‌گذارد چون `extract_code` پاسخ را تا کدِ شناخته‌شده می‌بُرد (کامنت ۹۵۵-۹۵۹)؛ `build(project, output, ask=ask)`. **assertهای کلیدی:** `result["ok"]`؛ `repairs["tests"]["ok"] is True`؛ `fixed == ["backend/routes/admin.py", "backend/routes/reports.py"]`. **قرارداد قفل‌شده:** فاز tests هم از `converge` می‌گذرد (toolchain.py:761-764) و هر دو فاز از یک بودجهٔ مشترک می‌خورند؛ ترتیب fix = ترتیب مواجهه. ⚠️ ضعف شمارشی: تعداد callها assert نمی‌شود (بخش ۷-بند۷).

**`test_install_repairs_stop_at_the_convergence_reserve` | خط ۹۹۷–۱۰۴۳ | سناریو:** «ترمیم‌های pip/npm راند خودشان را دارند و یک وابستگیِ سرکش می‌توانست کل بودجه را قبل از فازی که تصمیم می‌گیرد سایت کار می‌کند بسوزاند. زیر رزرو، ترمیمِ stepهای install رد می‌شود و این را می‌گوید» (docstring ۹۹۸-۱۰۰۲). **گام‌ها:** کلاس `BankruptRepair(repair_module.Repair)` که بعد از `super().__init__`، `calls_left = toolchain.RESERVE_FOR_CONVERGENCE` (۸) می‌گذارد؛ پچ `repair_module.Repair → BankruptRepair` (import محلی build در toolchain.py:662 پس پچ لحظهٔ فراخوانی اثر می‌کند)؛ `install_backend` → Step قرمز با traceback فیکِ نام‌برده از `backend/app.py`؛ بقیهٔ stepها خوشحال؛ ask شمارندهٔ `spent`. **assertهای کلیدی:** `spent == []` («زیر رزرو call خرج نشد»)؛ `"reserve" in repairs["pip"]["reason"]`؛ `not result["ok"]`؛ `failed == "pip"` («با ترمیمِ ردشده، step خراب build را صادقانه متوقف می‌کند — رزرو حافظٔ بودجهٔ convergence است نه نتیجه»). **قرارداد قفل‌شده:** گیت `fixer.calls_left <= RESERVE_FOR_CONVERGENCE` در `run_with_repair` (toolchain.py:694-703) با پیام دقیق «budget reserve kept for import/tests convergence».

**`test_the_check_runs_once_after_repair_not_twice` | خط ۱۰۴۶–۱۰۷۳ | سناریو:** «Repair.run بعد از آخرین بازنویسی خودش check را دوباره اجرا می‌کند؛ فراخوان قبلاً یک بار دیگر هم اجرایش می‌کرد — یک pass کامل pip/import اضافه برای شنیدن همان چیز. حالا خروجی step نهایی را حمل می‌کند» (docstring ۱۰۴۷-۱۰۵۰). **گام‌ها:** `fake_pip` که اولین صدای pip را قرمز و بقیه را سبز می‌کند (شمارندهٔ `pip_calls`)؛ `_patch_happy_install` + پچ install_backend با fake_pip؛ `build(..., ask=...)`. **assertها:** `result["ok"]`؛ `state["pip_calls"] == 2` («check بعد از repair که خودش دوباره اجرایش کرده، دوباره اجرا نشد»). **قرارداد:** `outcome.get("step") or step` در `run_with_repair` (toolchain.py:710) و در `converge` (۷۳۰/۷۳۴) — قرارداد کلید `"step"` در خروجی `Repair.run` (repair.py:200-224). دقیقاً: صدای اول checkِ داخل run_with_repair است، صدای دوم re-check داخل `Repair.run`؛ یک صدای سوم یعنی نقض.

**`test_a_large_file_is_windowed_around_the_frame_not_decapitated` | خط ۱۰۷۶–۱۰۹۵ | سناریو:** «قبلاً `current[:12000]` سرِ فایل بزرگ را نشان می‌داد و بازنویسیِ بدون نیمهٔ پایین را می‌پذیرفت — خودِ ترمیم کد را حذف می‌کرد. حالا پنجره دنبال فریم traceback می‌رود و خطایی که هیچ خطی از فایل را نام نبرد، رد می‌شود» (docstring ۱۰۷۷-۱۰۸۱). **گام‌ها:** فایل ۱۵۰۰ خطی `x_i = i`؛ خطای `File ".../backend/big.py", line 1400` + NameError؛ فراخوانی مستقیم `fixer._visible_code("backend/big.py", big, error)`. **assertهای کلیدی:** `len(view) <= repair_module._MAX_VISIBLE_CHARS` (۱۲٬۰۰۰)؛ `"x_1399 = 1399" in view` («پنجره خط خراب را از دست نداد»)؛ `"x_0 = 0" not in view` («سرِ فایل چیزی نیست که مدل اینجا لازم دارد»). **قرارداد قفل‌شده:** پنجرهٔ ۴۰۰-خطی حول خط فریم (`_VISIBLE_WINDOW_LINES=400`، repair.py:397-401) و سقف کاراکتر.

**`test_a_large_file_with_no_anchor_line_is_declined_without_a_call` | خط ۱۰۹۸–۱۱۰۹ | سناریو:** فایل بزرگ بدون خطِ لنگر = ردِ بدون هزینه. **گام‌ها:** همان فایل بزرگ؛ خطای `NameError: boom` بدون فریم؛ `fixer._rewrite("backend/big.py", "NameError: boom")` با ask ثبت‌کنندهٔ `spent`. **assertها:** `_rewrite(...) is False`؛ `spent == []`. **قرارداد:** `_visible_code` بدون خط → `""` + لاگ decline (repair.py:393-396) و `_rewrite` قبل از هر call بیرون می‌زند (۴۰۹-۴۱۱) — «یک نمای بریده اجازهٔ author کردن کل فایل را ندارد».

**`test_repair_state_survives_a_crashed_write` | خط ۱۱۱۲–۱۱۴۱ | سناریو:** «state file قبلاً با `write_text` لخن نوشته می‌شد: crash وسط نوشتن JSON بریده می‌گذاشت، loader بی‌صدا می‌ریختش و همهٔ شمارنده‌های بازنشستگی ریست می‌شدند. الان atomic است؛ نوشتنِ ناموفق state قبلی را نگه می‌دارد نه نصف جدید را» (docstring ۱۱۱۳-۱۱۱۷). **گام‌ها:** `attempts["backend/app.py"]=1`؛ `_save_state` (نوشتن واقعی با `lib.atomic_write`)؛ ذخیرهٔ متن فایل در `before`؛ پچ `lazarus_lib.atomic_write` با `explode` (OSError)؛ `attempts=2`؛ `_save_state` دوباره («نه raise می‌کند نه فایل را لمس»)؛ `monkeypatch.undo()`؛ ساخت Repair تازه که state را از دیسک load می‌کند. **assertهای کلیدی:** متن statefile بعد از write ناموفق == `before`؛ `reloaded.attempts.get("backend/app.py") == 1` (state قبلی سالم، شمارندهٔ ۲ِ ازدست‌رفته نوشته نشد). **قرارداد قفل‌شده:** `_save_state` با `lib.atomic_write` (temp + os.replace — repair.py:170) و swallow OSError (۱۷۲-۱۷۳)؛ گردش کار persist/load بین نمونه‌های Repair — بستنِ شکافی که بازبینی zone-4 («persistence بدون تست») ثبت کرده بود.

## ۶) پوشش ترتیبی فایل

| خطوط | چه چیزی هست | چرا لازم است |
|---|---|---|
| ۱–۱۵ | docstring ماژول: سه ادعا + «`ask` استاب است؛ اینجا هیچ call خرج نمی‌شود» | مانیفست قراردادهای فایل؛ مبنای قضاوت صداقت بقیهٔ تست‌ها |
| ۱۷–۳۱ | imports (stdlib، pytest، Editor، repair/runtime/toolchain) | پنج وابستهٔ اصلی تست؛ دو import تابع-داخلی (AIError:۷۰۱، lib:۱۱۳۱) جداست |
| ۳۳–۴۹ | `FakeJob` | هدف امن برای log/step؛ `stopping=False` ثابت |
| ۵۱–۵۸ | `FakeProject` | پروژهٔ حداقلی با `src` و `program_path` فقط-مسیر |
| ۶۱–۶۵ | `_write` | نوشتن dedent‌شدهٔ فایل‌های فیک |
| ۶۸–۱۱۲ | `_minimal_backend` | درخت مرجع سالم/broken — بازتولید دقیق باگ منتشرشده |
| ۱۱۴–۱۵۲ | گروه import smoke: ۳ تست (سبز / NameError / ماژول مفقود) | ادعای ۱: import_check دروغ نمی‌گوید، در هر دو جهت |
| ۱۵۵–۲۰۷ | گروه blame: ۴ تست (عمیق‌ترین فریم / site-packages / بی‌فایل / launcher محافظت‌شده) | ادعای ۲ (پیش‌نیاز): مقصرِ درست، گاهی هیچ‌کس |
| ۲۰۹–۲۸۰ | گروه repair loop: ۳ تست (موفقیت با پرامپت واقعی / تسلیم / ردِ unparseable) | حلقهٔ اصلی Repair: پرامپت-از-واقعیت، سقف، پاکی دیسک |
| ۲۸۲–۳۵۲ | گروه launcher: write+compile، single-origin با test_client، free_port قابل bind، status خالی، فراموشی pid مرده | ادعای ۳ + بهداشت lifecycle پورت/pidfile |
| ۳۵۴–۴۵۸ | helperهای `_spawn`/`_write_pidfile` + ۶ تست هویت stop/status (PID بازیافت‌شده، سرور خارجی، kill تاییدشده، escalation SIGKILL، یکتایی پورت) | بستن C1 امنیتی: هیچ سیگنالی بدون اثبات argv+token |
| ۴۶۰–۵۳۹ | گروه sequence: refuse-to-publish و repair-then-publish-and-serve | قرارداد `toolchain.build`: توقف صادقانه، `failed`، `url`، `repairs` |
| ۵۴۱–۶۸۹ | `_CASCADE_FIXES`، `_cascade_backend`، تست آبشار چهارفایلی | ادعای ۲ در مقیاس کامل: حلقهٔ progress-driven چند-pass |
| ۶۹۱–۷۵۵ | تست outage-API (شمارندهٔ بازنشستگی سالم می‌ماند) و تست توقف بر pip قرمز | جداسازی خرابی زیرساخت از خرابی کد؛ صرفهٔ `run_with_repair` |
| ۷۵۷–۸۷۹ | `_program_with_finding` + ۶ تست مسیر from_todo (مرتب‌سازی شدت، اجرا و addressed، تطبیق کلاس، ردِ ناموجود، سقف limit، فیلتر note) | بستن «گران‌ترین no-op بیلد»: دفتر todo خوانده و عمل می‌شود، سخت مهارشده |
| ۸۸۱–۹۹۵ | `_FIXED_APP`، `_patch_happy_install`، تست همگرایی فاز tests، `_FIXED_ADMIN`/`_FIXED_REPORTS` | T3.5: تقارن import/tests روی حلقهٔ مشترک |
| ۹۹۷–۱۰۷۵ | تست رزرو convergence (BankruptRepair) و تست «check فقط یک‌بار» | بودجهٔ ترمیم بین stepهای install و فازهای converge تقسیم می‌شود؛ کلید `"step"` خروجی run |
| ۱۰۷۶–۱۱۱۰ | تست پنجرهٔ فریم فایل بزرگ و تست ردِ بدون لنگر | رفع حذف-کد-توسط-ترمیم (`current[:12000]` قدیمی) |
| ۱۱۱۲–۱۱۴۱ | تست بقاء state روی write منفجرشده + round-trip load | ماندگاری `.lazarus/repair_state.json` با atomic_write |

## ۷) بازبینی سخت‌گیرانه

1. **:۲۴۹–۲۶۴ — `test_repair_gives_up_rather_than_looping` سازوکار متفاوتی را تست می‌کند از نامش.** پاسخ ثابتِ خراب (`@admin_bp.route(...)` بدون تعریف) قبل از هر overwrite توسط گیت fatalِ `_undefined_decorators` رد می‌شود (executor.py:260-261)؛ `_rewrite` دو تلاش درونی‌اش را می‌سوزاند (repair.py:421-۴۷۱) و False می‌دهد → `run` در همان attempt اول با `rounds = attempt-1 = 0` برمی‌گردد. یعنی `MAX_ROUNDS=3` هرگز تمام نمی‌شود و شمارندهٔ `attempts` (۲ پاسخ ردشده) عاملِ توقف است. assert ضعیف `outcome["rounds"] <= MAX_ROUNDS` هر عدد ۰ تا ۳ را می‌پذیرد، تعداد call هم شمرده نمی‌شود — قرارداد «تسلیم پس از N راند» واقعاً قفل نشده؛ تغییر کامل منطق راندها این تست را سبز نگه می‌دارد.
2. **:۱۳۹–۱۵۲ — `test_import_check_reports_a_missing_module_by_name` بدون `importorskip("flask")`.** اگر flask نصب نباشد، `from flask import Flask` در app.py فیک (۷۸) قبل از رسیدن به import `m_admin` می‌ترکد، `detail` حاوی `m_admin` نیست و تست **FAIL** می‌شود نه SKIP — ناهمگون با دو همسایه (۱۲۱/۱۳۱) و شکننده روی محیط‌های بدون flask.
3. **:۳۰۸–۳۲۹ — نشتی sys.path در تست single-origin.** قالب serve.py هنگام exec خودش `sys.path.insert(0, str(ROOT))` می‌کند (runtime.py:104-105؛ ROOT با `.resolve()`)؛ `finally` فقط یک `sys.path.remove(str(project.src))` دارد که اولین تطبیق را حذف می‌کند — در macOS (`/private/var/...` در برابر `/var/...`) دو رشتهٔ متفاوت می‌مانند و در لینوکس هم نسخهٔ دوم (insert تست در ۳۰۸) باقی می‌ماند؛ ورودی به tmp_path حذف‌شده تا پایان session روی sys.path می‌ماند. `sys.modules` هم فقط ۴ کلید (`backend`، `backend.app`، `backend.routes`، `backend.routes.admin`) را پاک می‌کند.
4. **:۳۵۸–۳۶۲، ۴۳۶–۴۵۰ — پروسه‌های واقعی `sleep(120)`.** اگر runner pytest بین `try` و `finally` با SIGKILE کشته شود، sleeperها تا ۱۲۰ ثانیه یتیم می‌مانند (فقط در finally کشته می‌شوند)؛ تست escalation عمداً پروسه‌ای می‌سازد که SIGTERM را نادیده می‌گیرد — پایان غیرعادی تست یعنی پروسهٔ سرکشِ باقی‌مانده. روی پلتفرم بدون `/proc` هویت‌سنجی به `ps -p ... -o command=` (runtime.py:295-304) افت می‌کند و رفتار تست پلتفرم-وابسته می‌شود.
5. **:۹۹۷–۱۰۴۳ — پوشش یک‌طرفهٔ مرز رزرو.** فقط مسیر «تساوی با رزرو → decline» قفل شده (`calls_left = RESERVE_FOR_CONVERGENCE` و شرط `<=` در toolchain.py:694)؛ مسیر `calls_left = RESERVE+1 → ترمیم اجرا شود` و کلیدهای دیگر خروجی `repairs["pip"]` (`rounds: 0`، `fixed: []`) assert نمی‌شوند — فقط زیررشتهٔ `"reserve"` در reason. اگر پیام عوض شود یا شرط به `<` تغییر کند، نیمهٔ تست خاموش می‌ماند.
6. **:۹۱۴–۹۷۱ — ادعای docstring عدداً قفل نمی‌شود.** تست «همگرایی فاز tests مثل فاز import» فقط لیست نهایی `fixed` را assert می‌کند؛ تعداد call یا pass را نه. نسخهٔ قدیمیِ تک‌pass (سقف ۳ فایل — C2 بازبینی zone-4) هم روی این آبشارِ ۲فایلی سبز می‌شد؛ متمایزکنندهٔ واقعی رفتار تازه، assert نبودن `len(calls)==2` یا حداقل سه‌رقمی‌نبودن سقف است.
7. **:۵۳۶–۵۳۸ — دو لایهٔ متفاوت از `repairs`.** تست خروجی خام `build()["repairs"]` را می‌خواند (شامل `"ok"` و حتی `"step": Step`) ولی `build` در program.json فقط `{fixed, reason}` را persist می‌کند (toolchain.py:826-830) — قراردادی که session.py واقعاً می‌خواند فقط غیرمستقیم و از مجرای کامنت ۵۳۳-۵۳۵ پوشش دارد؛ تستی روی محتوای program.json نوشته‌شده نیست (مقایسه با یافتهٔ مشابه `test_executor.py:115-126` در سند همسایه).
8. **:۲۴۴–۲۴۶ — کوپلینگ متنی ظریف.** `"Files that actually exist" in calls[0]` به سربرگ دقیق `_siblings` (repair.py:502) بسته است؛ هر بازنویسیِ متن context (حتی معنادار) تست را می‌شکند — قرارداد را قفل می‌کند ولی شکنندگی متن هم می‌خرد.
9. **:۲۶۷–۲۷۹ — عارضهٔ جانبی نامرئی.** ردِ دو-تلاشیِ پاسخ unparseable یعنی `attempts["backend/routes/admin.py"]=2` در `.lazarus/repair_state.json` داخل tmp پروژه persist می‌شود؛ assertی روی آن نیست (هیچ اشکالی هم در sandbox ندارد، ولی اگر تستی بعدی روی همان پروژه ادامه می‌داد، فایل «بازنشستهٔ ابدی» می‌شد — دقیقاً سناریویی که :۶۹۱ برای outage می‌خواهد نپذیرد).
10. **:۴۲۴ — assert «terminated, not exited» دقیق نیست.** `wait(...) != 0` هر کد غیرصفر (از جمله exit(1) یک crash) را می‌پذیرد؛ تمایز سیگنال/خروج (`returncode < 0`) چک نمی‌شود. اثر عملی صفر، ولی نام assert بیشتر از محتواست.
11. **:۱۱۲۴–۱۱۳۸ — `monkeypatch.undo()` کلیدانوار.** همهٔ پچ‌های آن تست را برمی‌گرداند؛ الان فقط یک پچ وجود دارد، اما افزودن پچ دوم (مثلاً روی `lib.atomic_write` در مسیر دیگری) ترتیب را شکننده می‌کند. همچنین `_save_state` هر OSError را بی‌لاگ قورت می‌دهد (repair.py:172-173) — تست فقط «فایل دست‌نخورده» را ثابت می‌کند، بی‌صدا بودن خطا را نه.
12. **پوشش مثبت (برای انصاف):** دو حفرهٔ ثبت‌شدهٔ بازبینی zone-4 اکنون بسته‌اند: PID بازیافت‌شده (:۳۷۱–۴۵۰) و ماندگاری state (:۱۱۱۲–۱۱۴۱). کد مرده/TODO در فایل یافت نشد. مسیر `attempts>=2 → بازنشستگی ابدی` (repair.py:367) هنوز مستقیم تست ندارد (فقط به‌طور ضمنی در :۲۴۹ وارد می‌شود).

## ۸) اتصال‌ها

**این فایل چه می‌خواند/صدا می‌زند (به src):**
- `lazarus.modules.runtime` — `import_check` (subprocess واقعی)، `write_launcher`، `free_port`، `status`، `stop`، ثابت‌های `SERVE_FILE/PIDFILE/FIRST_PORT/LAST_PORT`، پچ `start/run_tests`؛ به‌طور غیرمستقیم `serve.py`-قالب (`_SERVE_TEMPLATE`)، `_is_ours/_process_identity/_terminate_pid/_forget` و `smoke_probe`.
- `lazarus.modules.repair` — `Repair` (با `_blame/_rewrite/_visible_code/_locate/_save_state/_load_state`)، `MAX_ROUNDS`، `_open_findings`، `_MAX_VISIBLE_CHARS`، و از مسیر داخلی: `executor.check_file/extract_code`، `editor.Editor/EditorError`، `profiles.PROTECTED_FILES`، `lib.AIError/atomic_write/ask_ai`.
- `lazarus.modules.toolchain` — فقط `build` + `Step` + `RESERVE_FOR_CONVERGENCE`؛ مسیر داخلی build: `install_backend/install_frontend/build_frontend/publish/_is_quick_build` و `projects.read_json/write_json`.
- `lazarus.engine.editor.Editor` — نمونهٔ واقعی با journal (`.lazarus/` داخل src پروژهٔ tmp ساخته می‌شود).

**چه کسی این فایل را می‌خواند (Grep در src/ و tests/ و کل ریپو):**
- هیچ import مستقیمی از `test_runtime_repair` در `src/` یا `tests/` وجود ندارد — مصرف‌کنندهٔ آن فقط pytest است (CI: `pytest -q` در `.github/workflows/ci.yml:24`).
- ارجاع‌های متنی: `tests/test_fastmode_fc.py:60` (docstring: «همان جانشینی که test_runtime_repair استفاده می‌کند، به‌علاوهٔ engine»)؛ `prompts/agent-D.md:3` (الزام تست PID بازیافت‌شده)؛ `docs/TASKS.md` (T1.4)؛ `docs/reviews/zone-4.md` و `zone-4-crosscheck.md` (داوری تست: ۲۶ تست «واقعی-رفتاری»، حفرهٔ PID/بازنشستگی که از آن زمان در همین فایل بسته شده)؛ اسناد project-map مرتبط: `repair.py.md`، `runtime.py.md`، `toolchain.py.md`، `session.py.md`، `editor.py.md`، `modules/__init__.py.md`.
- خروجی‌هایش به runtime می‌ریزند: pidfile فیک و پروسه‌های `_spawn` مستقیماً قرارداد `runtime.stop/status` را می‌سنجند؛ فایل‌های tmp آن پس از پایان تست دور ریخته می‌شوند و هیچ state سرریزی به بقیهٔ suite ندارند (بجز نشتی بند ۷-۳).
