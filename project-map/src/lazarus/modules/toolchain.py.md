# مستند کامل فایل `src/lazarus/modules/toolchain.py`
> تولیدشده در بازبینی عمیق ۴-عاملی LAZARUS · commit 00c699e · tag v5.13.3 · 2026-10-16

## ۱) شناسنامه

| ویژگی | مقدار |
|---|---|
| مسیر نسبی | `src/lazarus/modules/toolchain.py` |
| تعداد خطوط واقعی | ۸۴۲ خط + سطر پایانی (لیست مرجع: ۸۴۱) |
| نوع فایل | Python — ابزار-زنجیرهٔ اجرا (install/build/publish/serve) |
| جایگاه در پکیج | زیر `modules/`؛ پس از executor (درخت تولیدشده) و پیش از runtime؛ صاحب تصمیم مسیر quick در برابر standard برای build |
| نقش یک‌خطی | تبدیل درخت تولیدشده به «چیزی که می‌رود»: چهار فرمان venv/pip/npm-install/npm-build یا مسیر quick بدون venv و npm با SSR؛ repairهای خط‌کشی‌شده؛ publish امن با manifest؛ سرویس از یک پروسه و smoke |

## ۲) جایگاه در معماری

docstring (خط ۱–۳۲) فلسفه را صریح می‌گوید: خروجی کال‌های مدل «a repository» است نه «a website» — «`backend/requirements.txt` بسته‌هایی فهرست می‌کند که کسی نصب نکرده، `frontend/` JSX‌ای نگه می‌دارد که هیچ مرورگری نمی‌خواند»؛ این ماژول چهار فرمان فاصله را می‌بندد و نتیجه را جایی که preview سرو کند کپی می‌کند. دو اعلان صریح دارد: **«این فرمان‌ها کد ثالث اجرا می‌کنند»** — «`pip install` و `npm install` بسته‌هایی را که فایلِ نوشته‌شده توسط مدل نام می‌برد می‌گیرند و هوک‌های نصبشان را اجرا می‌کنند؛ ذات ساخت پروژهٔ واقعی است نه جزئیات این پیاده‌سازی، پس هر گام قبل از اجرا در job log اعلام می‌شود: چه قرار است اجرا شود و در کدام دایرکتوری» (۱۷–۲۱) — و **«پیش‌نمایش فقط فرانت‌اند است»** که با کامنت ۲۸–۳۱ منسوخ‌شده است: «*That last paragraph is now historical.* `build()` calls `runtime.start()`, which serves the built frontend and the Flask API from one process on one origin, and `runtime.import_check()` before it — درختی که import نمی‌شود failure گزارش می‌شود نه سایت منتشرشده». صداکننده‌ها: `session.py` (مسیر build هر دو مود) و `live_edit.py` (`hot_publish` خط ۳۸۲ آنجا) و `runtime.py` (که برعکس از این‌جا import می‌کند — دور شکسته با import محلی). مالکیت فنی این فایل: تعریف `_is_quick_build` با دو سیگنال ثبت‌شده در program.json (فیکس ادغامی 8486d8c عامل A) و خط‌کشی `RESERVE_FOR_CONVERGENCE` در بودجهٔ repair.

## ۳) وابستگی‌ها

| واردشده | از کجا | برای چه |
|---|---|---|
| `os` | stdlib (خط ۳۶) | `os.name == "nt"` در `venv_python` |
| `shutil` | stdlib (۳۷) | `which("npm")` و `copy2` |
| `subprocess` | stdlib (۳۸) | اجرای فرمان‌ها بدون shell |
| `sys` | stdlib (۳۹) | `sys.executable` برای ساخت venv |
| `Path` | `pathlib` (۴۰) | همهٔ مسیرها |
| `projects` | `.` (خط ۲۳۵/۵۰۱/۵۵۶/۶۶۱ — همهٔ importهای محلی داخل توابع) | `read_json`/`write_json` برای program.json و manifest |
| `runtime` | `.` (خط ۶۶۰ داخل `build`) | `import_check/run_tests/start/smoke_probe/status` |
| `Repair` | `.repair` (۳۷۷/۶۶۲ داخل توابع) | موتور repair (خطا→فایل→بازنویسی) |
| `Editor` | `..engine.editor` (۳۷۴ داخل `_build_quick`) | overwrite صفحه‌های SSR |
| `quickbuild` | `.` (۳۷۵) | `render_site` — رندر قاعده‌محور از بستهٔ قالب |
| `StageBudget` | `.budget` (۳۷۶، ۳۲۵) | بودجهٔ مرحلهٔ build و runtime_agent |
| `budget` (ماژول) | `.` (۳۱۷ داخل `_run_runtime_agent_quick`) | همان StageBudget |
| `runtime_agent` | `.` (۳۲۰ داخل `_run_runtime_agent_quick` با try/ImportError؛ ۷۹۹ داخل `build`) | عامل runtime مالک (T0) — در quick اختیاری، در standard بخش پایانی |
| `inspect` | stdlib (خط ۳۱۵ داخل `_run_runtime_agent_quick`) | امضای entry point برای kwargs تطبیقی |

## ۴) ثابت‌ها و متغیرهای سطح ماژول

| نام | نوع | مقدار | نقش |
|---|---|---|---|
| `TIMEOUT_VENV` (۴۴) | int | 180 | «به‌اندازهٔ کافی برای npm cache سرد روی لینک کند، کوتاه به‌قدری که فرمان آویزان به‌جای نگه‌داشتن همیشگی slot ساختن شکست بخورد» |
| `TIMEOUT_PIP` (۴۵) | int | 900 | سقف pip install |
| `TIMEOUT_NPM_INSTALL` (۴۶) | int | 1200 | سقف npm install |
| `TIMEOUT_NPM_BUILD` (۴۷) | int | 900 | سقف npm run build |
| `RESERVE_FOR_CONVERGENCE` (۵۴) | int | 8 | «از بودجهٔ repair که حلقه‌های import/tests برای خودشان نگه می‌دارند (از repair.MAX_FIX_CALLS)؛ repairهای نصب هرکدام رند کران‌دار می‌گیرند و buildی با یک وابستگی شکسته نباید کل بودجه را همین‌جا بسوزاند و فازی که واقعاً تصمیم می‌گیرد سایت کار می‌کند بی‌بودجه بماند» |
| `PUBLISH_MANIFEST` (۵۷) | str | `".lazarus-publish.json"` | «چیزی که build انتشار می‌دهد و مسیر preview حاضر به سرو کردنش است» |
| `_OUTPUT_TAIL` (۶۱) | int | 4000 | «چقدر از خروجی فرمانِ شکست نگه داریم؛ کافی برای دیدن خطا، کران‌دار تا stack trace دور npm لگ را پُر نکند» |
| `QUICK_MAX_CALLS` (۷۰) | int | 8 | سقف کال مرحلهٔ build در quick (شامل repair و auditها) — spec §2؛ «هرکدام زودتر تمام شد مرحله به fallback قاعده‌محور می‌رود نه شکست» |
| `QUICK_MAX_SECONDS` (۷۱) | float | 720.0 | سقف ثانیهٔ build quick |
| `QUICK_REPAIR_ROUNDS` (۷۶) | int | 2 | «دو دور، کل، برای هرگامی که اینجا می‌آید؛ شکستی که از دو تلاش واقعی جان سالم به‌در برد به UI گزارش می‌شود و هرگز publishِ بعدی را قفل نمی‌کند» |
| `QUICK_AGENT_ROUNDS / QUICK_AGENT_MAX_CALLS / QUICK_AGENT_MAX_SECONDS` (۸۰–۸۲) | int/float | 2 / 4 / 240.0 | کپِ عامل runtime در مود quick — «spec §2 ردیف ۶» |

## ۵) کلاس‌ها و توابع

### `class Step` — خطوط ۸۵–۹۴
«خروجی یک فرمان، نگه‌داشته‌شده تا caller گزارش کند نه حدس بزند.» صفت‌ها: `name` (str)، `ok` (bool)، `detail` (str پیش‌فرض ""). `__repr__` ← `Step('name', ok|failed)`.

### `_log(job, line)` / `_step(job, line)` — ۹۷–۱۰۴
وزن‌های اختیاری: اگر job نیست هیچ؛ وگرنه `job.log` / `job.step`.

### `run_command(argv, cwd, *, timeout, job=None) -> tuple[int, str]` — خطوط ۱۰۷–۱۳۳
- **خروجی:** (کد خروج، خروجی متنی tail-شده).
- **منطق:** لاگ `$ cmd (in cwd)`؛ `subprocess.run(..., capture_output=True, text=True, encoding="utf-8", errors="replace", timeout, shell=False, stdin=subprocess.DEVNULL)`. docstring: **«بدون `shell=True`: آرگومان‌ها مسیرهای روی دیسک‌اند و دایرکتوری پروژه‌ای که quote یا ampersand دارد باید اسم عجیب باشد نه نقطهٔ تزریق»**؛ DEVNULL چون «برخی زیرفرمان‌های npm/pip با دیدن ترمینال روی stdin منتظر می‌مانند؛ اینجا کسی جواب نمی‌دهد، پس EOF». خطاها: FileNotFoundError ← `(127, "{argv[0]} is not installed or not on PATH")`؛ TimeoutExpired ← `(124, "timed out after Ns")`؛ OSError ← `(1, str(exc))`. خروجی موفق: stdout+stderr بریده به ۴۰۰۰ کاراکتر آخر.

### `venv_python(root: Path) -> Path` — ۱۴۰–۱۴۴
پاس‌روی `python.exe` ویندوزی یا `bin/python` — «درون venv پروژه، روی هر دو پلتفرم».

### `find_npm() -> str | None` — ۱۴۷–۱۵۵
`shutil.which("npm") or which("npm.cmd")` — docstring: «روی ویندوز npm یک shim‌.cmd است که subprocess بدون پسوند پیدا نمی‌کند — و افزودن shell=True برای حلش یعنی معاملهٔ مشکل lookup با مشکل تزریق».

### `install_backend(src, *, job=None) -> Step` — ۱۶۲–۱۸۷
نبود `backend/requirements.txt` ← Step("pip", True, "no backend/requirements.txt, nothing to install"). نبود venv ← `sys.executable -m venv .venv` (TIMEOUT_VENV) با لاگ «a virtual environment keeps the generated project's packages out of the one running Lazarus»؛ شکست ← Step("venv", False). سپس pip: `python -m pip install --disable-pip-version-check -r backend/requirements.txt` (TIMEOUT_PIP) با اعلان «pip install runs setup code from the packages backend/requirements.txt names»؛ شکست ← Step("pip", False, output).

### `install_frontend(src, *, job=None) -> Step` — ۱۹۰–۲۰۶
نبود package.json ← موفق no-op؛ نبود npm ← شکست؛ وگرنه `npm install --no-fund --no-audit` در frontend (TIMEOUT_NPM_INSTALL) با اعلان «npm install downloads and runs install scripts from the packages frontend/package.json names».

### `build_frontend(src, *, job=None) -> Step` — ۲۰۹–۲۲۶
نبود package.json ← موفق no-op؛ نبود npm ← شکست؛ `npm run build` (TIMEOUT_NPM_BUILD)؛ موفق اما نبود `frontend/dist` ← شکست «the build reported success but produced no dist/».

### `_program_record(project) -> dict` / `_program_source(project) -> dict` — ۲۳۳–۲۴۱
خواندن program.json (read_json با default={}) و بلاک `source` آن. (هیچ‌کدام در `build` فعلی استفاده نمی‌شوند — استفاده‌شان در `_is_quick_build` است؛ `_program_source` این‌جا وارد می‌شود، مصرف مستقیم دیگرش نامشخص — نگاه به Grep: این helper در همین فایل فقط تعریف شده و مصرف‌کنندهٔ بیرونی ندارد → کد مردهٔ احتمالی با سطح سند T0.)

### `_is_quick_build(project) -> bool` — خطوط ۲۴۴–۲۷۱ (قلب فیکس ادغام)
- **دو سیگنال مستقل، هر دو از «برنامهٔ ثبت‌شدهٔ همین پروژه»** (docstring: «a module being importable says nothing about the program at hand — تست‌های repair مسیر standard ثابتش کردند، با `failed == "ssr"` در لحظه‌ای که FA و FC یک درخت داشتند»):
  1. کامپایلر `depth: "quick"` را در program ثبت کرده (پیش‌فرض صفحهٔ settings؛ «برنامهٔ quick اصلاً فایل frontend/ نمی‌نویسد») ← True.
  2. کامپایلر `target` پروفایل quick را ثبت کرده (`program["target"] = profile.describe()`) و describe می‌گوید `no_venv: True` — «پروفایلی که برای این برنامه *انتخاب* شده قراردادی است که prompts/agent-A-fastmode.md نام می‌برد؛ پروفایلی که صرفاً *موجود* است نه».
- **گارد دیسک:** فلگ فقط وقتی honored است که درخت واقعاً frontend برای build ندارد («run بدون venv روی درخت React چیزی منتشر نمی‌کرد؛ دیسک داور است، نه فلگ») — `return not (src/"frontend"/"package.json").is_file()`.

### `_quick_converge(name, check, fixer, *, rounds_left, budget, job=None) -> tuple[Step, int, dict]` — ۲۷۴–۳۰۰
حلقهٔ repair quick: «همان قرارداد converge استاندارد — ادامه تا هر pass هنوز فایلی بازنویسی کند و بودجه هست — اما شمارندهٔ دور مالِ مسیر quick است و در تمام گام‌های سپرده‌شده به این‌جا خرج می‌شود و هر کال fixer از ask پیچیده‌شدهٔ بودجهٔ مرحله می‌رود که بعد از هشت کال صریحاً رد می‌کند». گام‌ها: `check()`؛ اگر ok یا fixer None یا rounds ۰ ← همان؛ `job.step("{name} failed -- repairing (quick cap: N)")`؛ حلقه تا `rounds_left>0 and fixer.calls_left>0 and not budget.expired`: `fixer.run(check, rounds)`؛ `budget.retry(used)`؛ `rounds_left -= max(1, used)`؛ توقف اگر ok یا هیچ فایلی فیکس نشد. بازگشت (step، rounds_left، outcome).

### `_run_runtime_agent_quick(project, *, ask, job, site_url: str = "") -> Step` — پس از فیکس MRT-09 (پایهٔ خطی v5.13.3: ۳۰۳–۳۵۴)
- **منطق پس از فیکس MRT-09 (فراخوانی مستقیم typed، حذف کامل adapter درون‌بین):**
  1. `StageBudget("runtime_agent", 4, 240)` + `capped_ask = stage.wrap_ask(ask)`؛ اگر `ask=None` ← `_no_channel` (پاسخ‌دهنده‌ای که RuntimeError می‌دهد) تا `Repair` هرگز به `lib.ask_ai` واقعی سقوط نکند و کال پنهانی خرج نشود.
  2. `site_url` خالی (serve اصلاً URL http نداشت) ← `Step("runtime_agent", False, "no site URL: the agent never ran (unverified)")` + `stage.degrade` — صادقانه، نه سبز.
  3. `runtime_agent.install_site(site_url)` **پیش از run** و پاک‌سازی آن در `finally` — سایت تحت تست ثبت می‌شود و بین بیلدها نشت نمی‌کند.
  4. `runtime_agent.run(project, capped_ask, job=job, max_rounds=QUICK_AGENT_ROUNDS)` داخل try/except: کرش ← `Step(False, "crashed under the cap: …")` + degrade.
  5. `agent["ok"] == False` ← `Step(False, "reported after N round(s): …")` + degrade؛ فقط پاسِ پاک ← `Step(True, "clean pass in N round(s), M file(s) fixed")`.
  6. هرگز بیلد quick را بلاک نمی‌کند: خروجی فقط یک Step ثبت‌شده است.
  - **تست‌ها:** `tests/test_fastmode_fc.py` بخش «The quick runtime agent is honest» — پروب واقعی سایت سالم (شمارش درخواست‌های HTTP)، سایت مرده ← قرمز با «after 2 round»، بدون URL ← «never ran»، سقف ۲ دور در خودِ `run`. جهش‌آزمایی ۶/۶ (scripts/run_mutants_mrt09.py بیرون repo).
### `_build_quick(project, output_dir, *, job=None, ask=None, repair=True) -> dict` — ۳۵۷–۴۶۵ (مسیر quick کامل)
- docstring: «ترتیب را چیزهایی انتخاب می‌کند که باید از بقیه جان سالم به‌در ببرند»: صفحه‌ها اول (قاعده‌محور، بی‌کال، تقریباً نمی‌شکند)؛ بعد import بک‌اند با کپ دو-دور؛ و publish در هر دو حالت import رخ می‌دهد. «بک‌اندی که هنوز import نمی‌شود هیچ‌چیز را block نمی‌کند: صفحه‌های استاتیک منتشر و نتیجه `degraded` با دلیل برمی‌گردد — quick "شکست کامل" ندارد، per spec §3.3».
- **گام‌ها:** (۱) `quickbuild.render_site(project)` → `editor.overwrite` هر صفحه در `frontend/dist`؛ Step("ssr", True, "N page(s) rendered")؛ هر Exception ← `budget.degrade` و Step ssr False («rendering degrades, never fails»). (۲) `runtime.import_check`؛ شکست ← `_quick_converge("import", ...)` با QUICK_REPAIR_ROUNDS؛ ثبت repairs["import"]؛ شکست نهایی ← degrade «the backend does not import; the static pages are published without the API: {آخرین خط خطا}». (۳) اگر import شد: `runtime.run_tests` — پس از فیکس TDC-02 گامِ «suite never ran» قرمزِ برچسب‌دار ثبت می‌شود (بدون venv در quick، توسط طراحی) و quick به مسیر خودش ادامه می‌دهد؛ ok نتیجهٔ quick روی publish/serve است. (۴) اگر بودجه هست و job stop نشده و program["todo"] هست: `fixer.from_todo(program)`؛ اگر فیکس شد program ذخیره و import دوباره. (۵) **publish و serve — بخشی که باید از همهٔ بالا جان سالم ببرد:** اگر `pages` یا `dist/` هست ← `publish`؛ اگر import شد ← `runtime.start` (Step نام "serve" در runtime.py:519–569) و در موفقیت `smoke_probe` (شکست ← degrade) و `_run_runtime_agent_quick`؛ عدم استارت سرور ← degrade؛ elif فقط publish شد ← لاگ «serving the static pages only -- the API is not up in this degraded preview». (۶) `ok = published or any(s.ok and s.name == "serve")`؛ بازگشت `_quick_result`.
- توقف: `job.stopping` در آغاز ← `_quick_result(..., False, ["stopped before anything ran"])`.

### `_quick_result(budget, steps, repairs, ok, extra_degradations=None) -> dict` — ۴۶۸–۴۸۵
قالب گزارش quick: `{ok, mode:"quick", degraded, degradations (budget.reasons+extras), steps:[{name,ok,detail}], failed, reason, url (detail گام serve موفق), repairs, telemetry: budget.telemetry()}` — «قالب استاندارد به‌علاوهٔ mode و صداقت».

### `publish(src, output_dir, *, job=None) -> Step` — ۴۹۲–۵۴۲
- نبود dist: اگر package.json هم نیست ← موفق «no frontend to publish (quick build)»؛ وگرنه شکست «there is no frontend/dist to publish».
- خواندن manifest قبلی؛ **فقط فایل‌هایی که خود این تابع قبلاً گذاشته حذف می‌شوند** (docstring: «خالی‌کردن کل دایرکتوری ساده‌تر بود و همچنین هرچه کاربر در `~/.lazarus/output` نگه می‌دارد را پاک می‌کرد — که دِینِ این تابع نیست»)؛ `_inside` گارد symlink؛ کپی `copy2` همهٔ فایل‌های dist با مسیر نسبی نرمال‌شده؛ نوشتن manifest جدید `{"files": written}`؛ `_prune_empty` دایرکتوری‌های خالی‌شده؛ لاگ `published N file(s)`.

### `hot_publish(src, output_dir, relatives, *, job=None) -> Step` — ۵۴۵–۵۸۶
«rebuild حلقهٔ edit: یک صفحه عوض شد، یک صفحه کپی شد. manifest ادغام می‌شود نه بازنویسی — hot publish هرگز نباید فایلی که build کامل گذاشته را un-publish کند.» مسیرها dist-relative و vetted: `..` در جزء مسیر ← skip با لاگ «climbing path»؛ `_inside` برای target؛ skip مسیرهای غایب؛ copy2؛ append به files فقط اگر جدید؛ نوشتن manifest مرتب‌شده؛ Step("hot_publish", True, "N files").

### `_inside(base, target) -> bool` — ۵۸۹–۵۹۶
`resolve()` هر دو (OSError ← False)؛ True اگر `base == target or base in target.parents` — «symlinkها resolve شده».

### `_prune_empty(dirs, root)` — ۵۹۹–۶۲۰
«حذف دایرکتوری‌هایی که publish خالی گذاشت، عمیق‌ترین اول، بالارونده تا پدر هم خالی. فقط دایرکتوری‌هایی که واقعاً فایل منتشرشده داشتند نامزدند. sweep قبلی کل درخت خروجی را rglob و هر دایرکتوری خالی را rmdir می‌کرد — حتی یکی که کاربر برای دلیل خودش ساخته بود. دایرکتوری خروجی سایت تولیدی را سرو می‌کند ولی مال ما نیست که مرتبش کنیم.» rmdir فقط وقتی خالی موفق است؛ OSError ← break.

### `build(project, output_dir, *, job=None, ask=None, repair=True) -> dict` — خطوط ۶۲۷–۸۴۱ (کل مسیر standard)
- **docstring خلاصه:** نصب، build، اثبات import، publish، استارت؛ «گام‌ها ترتیبی می‌روند و در اولین شکست سخت می‌ایستند: `npm run build` بعد از `npm install` شکسته فقط خطای دومِ گیج‌کننده درباره ماژولی که هرگز fetch نشد می‌دهد».
- سه گام «بیشتر از فرمان‌اند — چک‌اند» و شکست چک قبل از تسلیم به repair می‌رود: `pip install` (خطایی که نام فایل پروژه را ببرد — import شکسته در هوک نصب، traceback «No module named» — همان فایل بازنویسی؛ خطای رزولوشن سادهٔ «no such package» نام فایل ندارد و repair رد می‌کند تا حدس نزند)، `npm install` (همان قاعده)، `npm run build` («Vite's "Could not resolve './x' from src/App.jsx" یک مسئلهٔ فایل با مسیر فایل است؛ کامپوننت شکسته بازنویسی و build دوباره — همین حلقه است که React شکسته را بدون انسان به کار می‌برد»).
- **مسیر quick در خط ۶۶۴–۶۶۹:** «یک برنامهٔ quick کل مسیر دیگری می‌رود — بدون venv، بدون npm، صفحه‌های SSR، repair کپ‌شده، degrade به‌جای شکست. مسیر استاندارد پایین دست‌نخورده است، بایت‌به‌بایت» ← `return _build_quick(...)`.
- **گام‌های standard:** حلقهٔ سه‌گانهٔ (`pip`, `npm install`, `npm run build`) با `run_with_repair` (گیت reserve: `fixer.calls_left <= RESERVE_FOR_CONVERGENCE` ← skip repair با ثبت reason «budget reserve kept for import/tests convergence»؛ وگرنه `fixer.run(check)` و اعتماد به step پایانی خود repair)؛ هر شکست سخت ← break؛ `else` حلقه: `converge("import", import_check)` — docstring: «یک run() سه دور است و آبشار نام‌های تعریف‌نشده در هر دور یک فایل را بالا می‌آورد، پس یک run() نمی‌تواند روی کلاس خطایی که انگیزهٔ repair بود همگرا شود. ادامه تا هر pass دست‌کم یک فایل بازنویسی کند و بودجه بماند؛ passی که هیچ چیزی فیکس نکرد یعنی blame نمی‌نشیند و passهای بیشتر تغییر نمی‌دهند»؛ سپس در صورت import: **گیت tests پس از فیکس TDC-02** — یک پروب اولیه؛ اگر detail با `runtime.TESTS_SKIPPED` شروع شد («هرگز اجرا نشد») بدون converge ثبت می‌شود (فایلی برای blame نیست؛ قرمز مگر `allow_unverified=True` — opt-in صریح اپراتور در امضای build — که سبزِ برچسب‌دار می‌گذرد)؛ وگرنه (سوئیت واقعاً اجرا شد و رد شد) `converge("tests", run_tests)` همان حلقهٔ پیش‌رانِ import است؛ سپس اگر همهٔ steps ok: اعمال `program["todo"]` (audit) با fixer، import دوباره پس از بازنویسیِ برخاسته از نظر audit («بازنویسی‌ای که از یک نظر می‌آید باز هم باید import شود»)؛ سپس اگر هنوز همه ok: `publish` → `runtime.start` («همین است که نتیجه را website می‌کند؛ publishِ dist تنها صفحه‌ای می‌داد که رندر می‌شد و بعد هر درخواست /api می‌شکست چون Flask استارت نشده بود؛ یک پروسه هر دو را سرو می‌کند») → `smoke_probe` → اگر repair/ask: **runtime agent کامل** (پس از فیکس MRT-01: `runtime_agent.install_site(_state["url"])` اگر running؛ `runtime_agent.run(project, ask, job=job)` داخل try/except — کرش ← ثبت `repairs["runtime_agent"] = {ok: False, reason: "runtime agent crashed: ..."}` و ادامهٔ مسیر تا LIVE؛ در موفقیت ثبت `{ok, fixed, reason: "؛ ".join(errors)[:500]}`؛ اگر فیکس شد smoke دوباره)؛ `else` لاگ تفکیک‌شده: گامِ شکسته «tests» ← «the generated test suite is a gate and did not pass -- ship deliberately unverified only with allow_unverified=True»؛ غیر آن ← «the backend does not import...» (تفکیک «اجرا شد و نگذشت» از «اصلاً اجرا نشد»).
- **پایان (۸۲۰–۸۴۱):** `ok = all(step.ok)`؛ ثبت `program["repairs"]` (فقط fixed/reason هر کلید dict) در program.json («سابقهٔ repair در برنامه ثبت شود تا ری‌استارت یا audit نشان دهد چه در فاز نصب فیکس شد؛ executor تلاش‌های خودش را در فیلد attempts هر دستورالعمل ثبت می‌کند»)؛ `url` = detail گام "serve" موفق؛ بازگشت dict `{ok, steps, failed, reason, url, repairs}` (بدون mode/telemetry — فرق با quick).

## ۶) پوشش ترتیبی فایل

| خطوط | چی هست | چرا |
|---|---|---|
| ۱–۳۲ | docstring: چهار فرمان + دو اعلان صریح + اصلاح تاریخی preview | قرارداد ایمنی و صداقت |
| ۳۴–۴۰ | importهای سطح (فقط stdlib) | لایه‌بندی؛ بقیه محلی |
| ۴۲–۶۱ | timeoutها، RESERVE، manifest، tail | ثابت‌های عملیاتی |
| ۶۳–۸۲ | سقف‌های quick (8 کال/720s، ۲ دور repair، agent 2/4/240) | قرارداد Fast Mode §2 |
| ۸۵–۱۰۴ | Step + _log/_step | واحد گزارش |
| ۱۰۷–۱۳۳ | run_command (بدون shell، DEVNULL، سه خطا) | اجرا امن |
| ۱۳۶–۱۵۵ | venv_python/find_npm | یافتن ابزار |
| ۱۵۸–۲۲۶ | install_backend/install_frontend/build_frontend | سه گام نصب/ساخت با اعلان |
| ۲۲۹–۲۷۱ | _program_record/_program_source/_is_quick_build | قلب تصمیم quick |
| ۲۷۴–۳۰۰ | _quick_converge | حلقهٔ repair quick |
| ۳۰۳–۳۵۴ | _run_runtime_agent_quick | عامل runtime کپ‌شده |
| ۳۵۷–۴۶۵ | _build_quick + توقف/SSR/import/tests/todo/publish/serve/smoke | کل مسیر quick |
| ۴۶۸–۴۸۵ | _quick_result | گزارش quick |
| ۴۸۸–۵۴۲ | publish با manifest | انتشار امن |
| ۵۴۵–۵۸۶ | hot_publish | rebuild حلقهٔ edit |
| ۵۸۹–۶۲۰ | _inside/_prune_empty | گاردهای مسیر و تمیزکاری محدود |
| ۶۲۳–۶۶۹ | سرآغاز build + docstring سه چک + شاخهٔ quick | مرز دو مسیر |
| ۶۷۱–۷۴۸ | standard: run_with_repair + حلقهٔ سه‌گانه | repair خط‌کشی‌شده |
| ۷۵۰–۷۸۸ | converge import/tests + اعمال todo | همگرایی |
| ۷۸۹–۸۱۸ | publish→start→smoke→runtime agent | زنده‌کردن سایت |
| ۸۲۰–۸۴۱ | جمع‌بندی standard + ثبت repairs در program.json + dict نهایی | قرارداد خروجی |

## ۷) بازبینی سخت‌گیرانه

- **`_program_source` بدون مصرف‌کننده (خط ۲۳۹–۲۴۱):** تعریف شده و در هیچ‌جای src/tests نامش نیست (Grep) — کد مردهٔ احتمالی از دورهٔ فیکس 8486d8c؛ فقط `_program_record` مصرف می‌شود.
- **گام "serve" با نام ضمنی:** `_build_quick` و `build` بر `s.name == "serve"` تکیه دارند در حالی که Stepهای serve در `runtime.py:519–569` ساخته می‌شوند — کوپلینگ رشته‌ای بین دو ماژول بدون ثابت مشترک؛ تغییر نام در runtime این دو را بی‌صدا می‌شکند.
- **تکرار دوباره‌ای `record(imported)` بعد از converge در quick (خط ۴۱۹–۴۲۴):** `_quick_converge` نتیجهٔ آخر را برمی‌گرداند و دوباره record می‌شود؛ قبلش `import_check` اولیه record نشده — پس در لگ فقط نسخهٔ نهایی می‌نشیند؛ درست اما جزئی: تاریخچهٔ تلاش اول حذف می‌شود.
- **`converge` در standard بدون سقف دور مستقل (خط ۷۱۶–۷۳۸):** فقط بودجه (calls_left) و «هیچ فایلی فیکس نشد» متوقفش می‌کند؛ در برابر `_quick_converge` که کپ دور صریح دارد — عمدی (spec: استاندارد بودجهٔ بلندتر دارد) اما ناهم‌ساخت دو حلقه، خواننده را گول می‌زند.
- **`run_with_repair` به `outcome["ok"]` با کلید اجباری تکیه دارد (خط ۷۱۱) در حالی که `_quick_converge` از `outcome.get("ok")` استفاده می‌کند:** قرارداد Repair.run باید همیشه ok داشته باشد؛ عدم‌هم‌پوشانی گارد = ریسک KeyError اگر روزی Repair کلید را نیاورد.
- **گارد `_inside` برای حذف stale (خط ۵۲۲) هست اما برای کپی‌های publish مسیر نسبی از `rglob` خود dist می‌آید — امن؛ در hot_publish هر دو گارد (`..` و `_inside`) هست؛ خطر path traversal پوشیده است.**
- **لاگ اعلان‌های فرمان فقط وقتی job هست (خط ۱۱۶):** بدون job هیچ اعلانی — در تست‌های headless مشکلی نیست ولی در فراخوانی بدون job (هیچ‌کدام در src نداریم) اعلان «third-party code» می‌پرد؛ فرض معماری: build همیشه با job می‌آید.
- **TODO/ریسک امنیتی:** ریسک اصلی همین‌جا جوهری است — اجرای کد ثالث — و با اعلان صریح + بدون shell + DEVNULL + timeout خط‌کشی شده؛ ارزیابی: مدیریت‌شده.

## ۸) اتصال‌ها

**چه کسی این را می‌خواند/صدا می‌زند (Grep در src/ و tests/):**
- `src/lazarus/modules/session.py` — `from . import ... toolchain` (خط ۳۷) و فراخوانی `toolchain.build(project, output_dir, job=..., ask=..., repair=...)` در مسیر build (dispatch با build_depth در session).
- `src/lazarus/modules/live_edit.py` خط ۳۸۲ — `toolchain.hot_publish(src, output_dir, pages, job=job)`.
- `src/lazarus/modules/runtime.py` — کامنت خط ۶۶۰ در toolchain: «runtime imports from here» (دور وابستگی با importهای محلی).
- `src/lazarus/modules/repair.py` — Repair با قرارداد `fixed/calls_left/run(check, rounds)/from_todo` که toolchain مصرف می‌کند.
- `src/lazarus/modules/quickbuild.py` — `render_site` فقط در `_build_quick`.
- `src/lazarus/modules/runtime_agent.py` — entry point تطبیقی در quick و run کامل در standard.
- تست‌ها: `tests/test_quick_mode.py` (سقف‌ها و مسیر quick)، `tests/test_fastmode_fc.py` (خط ۲۶ — hot_publish/ssr)، `tests/test_executor_gates.py` (گیت‌های publish/quick)، `tests/test_session.py` (dispatch build_depth)، `tests/test_runtime_repair.py` (فیکس 8486d8c — `failed=='ssr'`).

**این چه چیزی را می‌خواند/صدا می‌زند:** `runtime` (import_check/run_tests/start/smoke_probe/status)، `repair.Repair`، `quickbuild.render_site`، `runtime_agent`، `budget.StageBudget`، `engine.editor.Editor`، `projects.read_json/write_json`؛ فرمان‌های سیستم: `python -m venv`، `pip install`، `npm install`، `npm run build` (همگی بدون shell)؛ فایل‌ها: `program.json`، `.lazarus-publish.json`، `backend/requirements.txt`، `frontend/package.json`، `frontend/dist/**`.

## wiring MRT-03 (برش ۲ — PR #52، منتظر ریویو RUN)

`run_command` پارامتر `policy` گرفت (پیش‌فرض `BUILD_POLICY`) و هر فرزند را با `env=sandbox.child_env(policy)` و `preexec_fn=sandbox.preexec_for(policy)` اجرا می‌کند؛ call-siteهای install (pip backend، npm install) صریحاً `INSTALL_POLICY` می‌دهند.

## بسته‌شدن MRT-04 (PR #55)

`run_command` از `subprocess.run` به `Popen` با `start_new_session=True` (POSIX setsid) رفت — PID فرزند همان PGID است؛ در timeout کل گروه سیگنال می‌گیرد: SIGTERM، پنجرهٔ فیض `_KILL_GRACE_SECONDS = 5`، سپس SIGKILL (`_kill_group`؛ fallback تک‌پردازه‌ای non-POSIX مستند). کلاس باگ: نوه‌های npm lifecycle/pip hook/pytest-server بعد از timeout یتیم می‌ماندند و build dir/venv/پورت را نگه می‌داشتند. رگرسیون `tests/test_mrt04_process_tree.py` PID نوه را رصد می‌کند (شامل فرزندِ سیگTERM-گریز).

## تور ایمنی فرانت‌اند + گام تشخیص — SELF-HEAL-FE-013 (PR #75، ۲۰۲۶-۱۰-۱۸)

`has_real_frontend(src)`: سه حالت dist — نبود index («سایت صفحهٔ اول ندارد»)، تک‌سند بدون bundle («تنها صفحه یک سند است») و واقعی (`assets/*.js` یا ≥۲ صفحه). `ensure_frontend_pages(project)`: اگر dist واقعی نبود، `quickbuild.render_fallback_site` را رندر و با Editor.overwrite می‌نویسد (صفر کال مدل)؛ bundle ساخته‌شده واقعی byte-identical می‌ماند؛ استثنای رندر = Step failed = توقف پیش از publish. سیم‌کشی در `build()` استاندارد: گام `frontend` بعد از گیت تست‌ها (داخل imported.ok) و گام `diagnosis` (diagnose با backend=False) پیش از publish — هر دو در `steps` هستند پس شکستشان publish/serve را می‌بندد. مسیر quick دست‌نخورده ماند (خودش صفحات را اول رندر می‌کند).
