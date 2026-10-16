# مستند کامل فایل `src/lazarus/modules/runtime.py`

> تولیدشده در بازبینی عمیق ۴-عاملی LAZARUS · commit 00c699e · tag v5.13.3 · 2026-10-16

## ۱) شناسنامه

| ویژگی | مقدار |
|---|---|
| مسیر نسبی | `src/lazarus/modules/runtime.py` |
| تعداد خطوط واقعی | ۶۴۱ خط (`wc -l`؛ فایل با newline خاتمه می‌یابد) |
| حجم | ۲۵٬۵۱۱ بایت (`stat -c %s`) |
| نوع فایل | Python ماژول (۱۸ تابع سطح ماژول؛ بدون کلاس؛ به‌علاوهٔ یک قالب رشته‌ای حاوی ۴ تابع لانچر) |
| جایگاه در پکیج | `lazarus.modules.runtime` — لایهٔ `modules/`، همسایهٔ `toolchain` (که `Step`/`run_command`/`venv_python` را به اینجا قرض می‌دهد)، `live_edit`، `quickbuild`؛ متمایز از `runtime_agent` (لایهٔ agent روی سایت زنده) |
| نقش یک‌خطی | اجرای پروژهٔ تولیدشده، نه فقط build آن: نوشتن لانچر `serve.py` تک‌پروسهٔ تک‌origin، تخصیص پورت، pidfile با توکن هویتی، import-smoke، اجرای تست‌های پروژه، probe دود، و start/stop با راستی‌آزمایی هویت پیش از سیگنال |

سطر نخست docstring: «Running the generated project, not just building it.» (خط ۲). استدلال هستi (خط ۴-۹): publish کردن `dist/` صفحه‌ای می‌دهد که هر `fetch("/api/...")` اش می‌میرد چون Flask هیچ‌وقت روشن نشده — «A preview that looks finished and answers no data is worse than an honest failure.»

## ۲) جایگاه در معماری

این ماژول آخرین ایستگاه پایپ‌لاین تحویل است: بعد از این‌که `toolchain.build` (مسیر استاندارد) یا `toolchain._build_quick` (مسیر quick) مخزن را buildable کردند، اینجا پشتش را به «وب‌سایت» تبدیل می‌کند. مصرف‌کنندگانش سه‌اند: `toolchain` که در هر دو مسیر `runtime.import_check` (toolchain.py:416/420/445/753/780)، `run_tests` (۴۳۴/۷۶۳)، `start` (۴۵۲/۷۹۱) و `smoke_probe` (۴۵۴/۷۹۲/۸۱۵) را صدا می‌زند؛ `live_edit` که چرخهٔ restart را با `status`/`stop`/`start`/`smoke_probe` می‌سازد (live_edit.py:241/363-364/372/397-398)؛ و `web/app.py` که فقط `free_port` را برای پورت output-app برمی‌دارد (app.py:523-525). مالکیت‌ها: (۱) متن کامل `serve.py` به‌عنوان قالب قطعیِ دست‌نویسِ لازاروس — «Written by Lazarus, not by a model» (خط ۸۷)؛ (۲) چرخهٔ حیات پروسه: جدول درون‌حافظه‌ای `_running` + pidfile روی دیسک تا restart لازاروس هم سرور را پیدا کند (خط ۲۶-۳۰)؛ (۳) قرارداد توقف امن: pidfile یک توکن تصادفی دارد که در argv خود سرور هم هست و `stop()` پیش از هر سیگنال هر دو را می‌سنجد تا PID بازیافتی قربانی نشود و SIGTERM بی‌اثر به SIGKILL ارتقا یابد (خط ۳۲-۳۵). وابستگی به `toolchain` دوسویه اما نامتقارن است: runtime در سطح ماژول از toolchain import می‌کند (خط ۵۳) و toolchain عمداً runtime را فقط داخل تابع import می‌کند (toolchain.py:660 کامنت «local: runtime imports from here»).

## ۳) وابستگی‌ها

| واردشده | از کجا | دقیقاً برای چه |
|---|---|---|
| `from __future__ import annotations` | stdlib (`__future__`) | خط ۳۸؛ امضاهای تأخیری (`int \| None` در `start`) |
| `os` | stdlib | خط ۴۰؛ `os.kill(pid,0)` در `_alive` (۲۷۱)، `os.killpg`/`os.getpgid` در `_terminate_pid`/`_terminate` (۶۰۸/۶۱۱/۶۲۵/۶۳۲)، env در قالب لانچر (`os.environ` خط ۱۶۳/۱۶۵) |
| `secrets` | stdlib | خط ۴۱؛ `secrets.token_hex(16)` تولید توکن هویت سرور در `start` (خط ۵۲۸) |
| `signal` | stdlib | خط ۴۲؛ `signal.SIGTERM`/`SIGKILL` در `_terminate_pid` (۶۰۶) و `_terminate` (۶۲۵/۶۳۲) |
| `socket` | stdlib | خط ۴۳؛ probe بایند در `free_port` (۲۲۷-۲۳۰: `socket.socket(AF_INET, SOCK_STREAM)`، `SO_REUSEADDR`، `bind(("127.0.0.1", port))`) |
| `subprocess` | stdlib | خط ۴۴؛ `Popen` سرور در `start` (۵۳۸)، `subprocess.run` در `_process_identity` (۲۹۶) و `import_check` (۳۹۰)، انواع خطا (`SubprocessError`/`TimeoutExpired`) |
| `sys` | stdlib | خط ۴۵؛ `sys.executable` به‌عنوان مفسر جایگزین وقتی venv نیست (۳۶۹، ۵۲۶) |
| `time` | stdlib | خط ۴۶؛ `time.monotonic` برای رزرو پورت و grace توقف (۲۲۰/۲۳۳/۶۱۶)، `time.time` برای deadline بوت (۵۵۰) و `started` pidfile (۲۵۹)، `sleep` (۵۶۵/۶۲۰) |
| `urllib.error` | stdlib | خط ۴۷؛ تفکیک `HTTPError` از `URLError` در `_answers` (۲۴۲/۲۴۴) و `smoke_probe` (۴۹۲/۴۹۴) |
| `urllib.request` | stdlib | خط ۴۸؛ `urlopen` در `_answers` (۲۴۰) و `smoke_probe` (۴۸۹) |
| `Path` | stdlib (`pathlib`) | خط ۴۹؛ همهٔ مسیرها (`src/PIDFILE`، `/proc/...`، log و …) |
| `LAUNCHER_FILE` | `..engine.profiles` (re-export از `flask_react_sqlite.LAUNCHER_FILE = "serve.py"`؛ profiles/flask_react_sqlite.py:85، profiles/__init__.py:24) | خط ۵۱؛ نام فایل لانچر — `SERVE_FILE = LAUNCHER_FILE` (۵۶)، گشت argv در `_is_ours` (۳۱۷) و argv پروسه در `start` (۵۳۹) |
| `from . import projects` | `lazarus.modules.projects` | خط ۵۲؛ `projects.write_json` (projects.py:215) در `_record` (۲۵۷) و `projects.read_json` (projects.py:230) در `status` (۳۳۲) و `stop` (۵۹۱) |
| `Step, run_command, venv_python` | `.toolchain` (همان پکیج؛ toolchain.py:85/107/140) | خط ۵۳؛ `Step` گزارش همهٔ مراحل، `run_command` اجرای pytest/pip در `run_tests` (۴۴۱/۴۴۸/۴۵۸)، `venv_python` یافتن مفسر پروژه در `import_check` (۳۶۸)، `run_tests` (۴۳۱) و `start` (۵۲۵) |

نکتهٔ ساختاری: هیچ import دیگری — حتی داخل تابع — در این فایل نیست؛ جهتِ وابستگیِ دوم از toolchain به runtime با import تأخیریِ داخل‌تابعی حل می‌شود، نه اینجا.

## ۴) ثابت‌ها و متغیرهای سطح ماژول

| نام | نوع | مقدار/پیش‌فرض | نقش و اثر |
|---|---|---|---|
| `SERVE_FILE` | `str` | `LAUNCHER_FILE` یعنی `"serve.py"` (خط ۵۶) | نام لانچر داخل درخت پروژه؛ همان رشته که در argv جستجو می‌شود تا هویت پروسه ثابت شود |
| `PIDFILE` | `str` | `".lazarus-serve.json"` (خط ۵۷) | نام فایل حالتِ سرور داخل ریشهٔ پروژه؛ `{pid, port, token, started}` |
| `_STOP_GRACE` | `float` | `8.0` (خط ۶۱) | ثانیه‌های انتظار پس از SIGTERM پیش از SIGKILL در مسیر pid-only (`_terminate_pid`)؛ کامنت ۵۹-۶۰: مسیر in-memory زمان‌بندی خودش را روی `Popen.wait` دارد |
| `FIRST_PORT` / `LAST_PORT` | `int` | `5100` / `5199` (خطوط ۶۵-۶۶) | بازهٔ پورت پیش‌فرض پروژهٔ تولیدشده؛ ۵۰۰۰ معمولاً خودِ لازاروس است (کامنت ۶۳-۶۴). عدد ۵۱۰۰ به‌طور مستقل داخل قالب لانچر هم هست (خط ۱۶۵) — یافتهٔ §۷ |
| `BOOT_TIMEOUT` | `float` | `45.0` (خط ۷۰) | سقف انتظار برای پاسخ Flask پس از spawn؛ «سخاوتمندانه چون اولین request دیتابیس و seed هم می‌سازد» (کامنت ۶۸-۶۹) |
| `BOOT_POLL` | `float` | `0.4` (خط ۷۱) | گام poll حلقهٔ بوت |
| `_OUTPUT_TAIL` | `int` | `4000` (خط ۷۴) | سقف نویسهٔ tail خروجی در `Step.detail` و `_tail` — «Bounded so a traceback cannot fill the job log, long enough to contain one» |
| `_running` | `dict[str, subprocess.Popen]` | `{}` (خط ۷۶) | جدول پروسه‌های زنده به کلید `str(src)`؛ قلب چرخهٔ حیات in-memory؛ توسط `start` پر (۵۵۹) و توسط `stop` خالی (۵۸۵) می‌شود |
| `_SERVE_TEMPLATE` | `str` | سورس کامل `serve.py` (خطوط ۸۳-۱۸۶) | لانچر قطعی؛ چهار تابع درونی `_load_app`/`_prepare`/`_mount_frontend`/`main` دارد (شرح کامل §۵-درون‌قالب)؛ «Nothing here is generated per-project, so there is nothing here to get wrong» (خط ۸۷-۸۸) |
| `_reservations` | `dict[int, float]` | `{}` (خط ۲۰۵) | پورت‌های اخیراً واگذارشده به کلید پورت با مقدار `time.monotonic`؛ «in-process advice with a TTL, not locks» (کامنت ۲۰۰-۲۰۴ — TOCTOU صریح) |
| `_RESERVATION_TTL` | `float` | `60.0` (خط ۲۰۶) | عمر رزرو؛ پس از آن پورت دوباره واگذارپذیر است |
| `TESTS_TIMEOUT` | `int` | `300` (خط ۴۱۱) | سقف ثانیهٔ اجرای سوت پروژهٔ تولیدشده؛ «Long enough for a generated suite, short enough that a hung test cannot hold the one build slot forever» (کامنت ۴۰۹-۴۱۰) |

## ۵) کلاس‌ها و توابع

هیچ کلاسی در فایل نیست. ۱۸ تابع سطح ماژول مطابق ترتیب کد؛ پیش از آن، توابع درونی `_SERVE_TEMPLATE`.

### توابع درونیِ قالب لانچر `_SERVE_TEMPLATE` (سورس `serve.py` تولیدی)
- **`_load_app() -> app` (قالب، خطوط ۱۱۰-۱۱۷):** `from backend.app import create_app`؛ `ImportError` → `from backend.app import app as existing` (یک app سطح ماژول هم قبول است)؛ در غیر این صورت `create_app()`. یعنی «The generated Flask app, however this project chose to expose it».
- **`_prepare(app) -> None` (۱۲۰-۱۴۱):** برای جفت‌های `("backend.migrations.run", ("run","main","migrate","upgrade"))` و `("backend.seed", ("seed","main","run"))`: `__import__` با skip روی ImportError (۱۲۶-۱۲۹)؛ اولین صفت callable از نام‌های کاندید (۱۳۰-۱۳۳)؛ اجرا در `app.app_context()` با fallback `entry(app)` روی `TypeError` (۱۳۴-۱۳۹)؛ هر Exception → `print("[serve] {module} did not complete: …")` و ادامه — «a failed seed must not stop the server» (۱۴۰-۱۴۱).
- **`_mount_frontend(app) -> None` (۱۴۴-۱۵۸):** `send_from_directory` از flask؛ نبود `frontend/dist` → پیام «serving the API only» (۱۴۸-۱۵۰)؛ وگرنه دو route catch-all `"/"` و `"/<path:path>"` که فایل واقعی را می‌فرستد و بقیه را `index.html` — SPA fallback (۱۵۲-۱۵۸).
- **`main() -> int` (۱۶۱-۱۸۱):** argparse با `--host` (env `HOST`، پیش‌فرض `127.0.0.1`)، `--port` (env `PORT`، پیش‌فرض `5100`) و `--serve-token` (۱۶۲-۱۶۹؛ help صریح: توکن در `.lazarus-serve.json` ثبت می‌شود تا لازاروس پیش از stop هویت را تأیید کند)؛ سپس `_load_app` → `_prepare` → `_mount_frontend` → route `/__alive` برمی‌گرداند `{"ok": True}` (۱۷۵-۱۷۷) → `app.run(debug=False, use_reloader=False)` (۱۸۰). نقطهٔ ورود `__main__` با `raise SystemExit(main())` (۱۸۴-۱۸۵).

### `write_launcher(src: Path) -> Path` — خطوط ۱۸۹-۱۹۳
- **منطق:** `Path(src)/SERVE_FILE` را با `_SERVE_TEMPLATE` (utf-8) بازنویسی می‌کند و مسیر را برمی‌گرداند. «overwriting any earlier copy» — هر نسخهٔ قبلی (حتی دست‌ساز) پاک می‌شود. عوارض: IO دیسک، بدون raises اعلام‌شده.

### `free_port(first: int = FIRST_PORT, last: int = LAST_PORT) -> int` — خطوط ۲۰۹-۲۳۵
- **خروجی/raises:** اولین پورت آزاد؛ اتمام بازه → `RuntimeError(f"no free port between {first} and {last}")` (۲۳۵).
- **منطق گام‌به‌گام:** (۱) پاک‌سازی رزروهای منقضی با `time.monotonic` و TTL (۲۲۰-۲۲۳)؛ (۲) حلقه روی `range(first, last+1)`؛ پرش از رزروشده‌ها (۲۲۴-۲۲۶)؛ (۳) probe بایند روی `127.0.0.1` با `SO_REUSEADDR`؛ `OSError` → پورت بعدی (۲۲۷-۲۳۲)؛ (۴) موفقیت → رزرو با مهر زمانی و بازگشت (۲۳۳-۲۳۴).
- **قرارداد:** پاسخ OS نه فرض؛ docstring ۲۱۳-۲۱۸ دلیل دور شدن از ۵۰۰۰ و رزرو ۶۰ ثانیه‌ای برای رقابت buildهای همروندِ یک پروسه را توضیح می‌دهد؛ کامنت ۲۰۰-۲۰۴ پنجرهٔ TOCTOU بین probe و بایند واقعی سرور را صریحاً می‌پذیرد (پروسهٔ دوم همان پورت را می‌گیرد و probe بوتِ `start` آن را «به شیوهٔ صادقانه» می‌گیرد).

### `_answers(url: str, timeout: float = 2.0) -> bool` — خطوط ۲۳۸-۲۴۵
- **منطق:** `urlopen`؛ پاسخ با `200 <= status < 500` → True (۲۴۱)؛ `HTTPError` با کد `< 500` هم True — «a 404 still means Flask is listening» (۲۴۲-۲۴۳)؛ `URLError/OSError/ValueError` → False (۲۴۴-۲۴۵). ۵۰۰ یعنی هنوز آماده نیست.

### `_pidfile(src: Path) -> Path` — خطوط ۲۵۲-۲۵۳
- تک‌خطی: `Path(src)/PIDFILE`.

### `_record(src: Path, pid: int, port: int, token: str) -> None` — خطوط ۲۵۶-۲۵۹
- `projects.write_json` با `{"pid", "port", "token", "started": time.time()}`. تنها نویسندهٔ pidfile؛ فقط روی موفقیت بوت صدا زده می‌شود (۵۶۰).

### `_forget(src: Path) -> None` — خطوط ۲۶۲-۲۶۶
- حذف pidfile با خوردن `OSError` (نبودن/اجازه‌نداشتن بی‌اهمیت است).

### `_alive(pid: int) -> bool` — خطوط ۲۶۹-۲۷۶
- `os.kill(pid, 0)`: `ProcessLookupError` → False؛ `PermissionError` → True («someone else's process, but it exists»)؛ else True. دقت: برای zombie هم True برمی‌گردد (یافتهٔ §۷).

### `_process_identity(pid: int) -> list[str]` — خطوط ۲۷۹-۳۰۴
- **خروجی:** argv پروسه، best effort؛ تهی وقتی هیچ‌کدام جواب نمی‌دهد.
- **منطق:** (۱) `/proc/{pid}/cmdline` به‌صورت bytes؛ `OSError` → `b""` (۲۸۹-۲۹۲)؛ (۲) اگر raw هست: split روی `b"\0"` با decode `utf-8/replace` (۲۹۳-۲۹۴)؛ (۳) وگرنه fallback `ps -p {pid} -o command=` با `timeout=5` و `stdin=DEVNULL`؛ خطا یا rc غیرصفر → `[]` (۲۹۵-۳۰۳)؛ (۴) در مسیر ps، خروجی با `.strip().split()` (روی whitespace) شکسته می‌شود (۳۰۴).
- **چرایی (docstring ۲۸۴-۲۸۷):** `kill(pid,0)` فقط وجود را ثابت می‌کند نه هویت را؛ PIDs بازیافت می‌شوند و اعتماد به شماره یعنی سیگنال به پروسهٔ بی‌گناه.

### `_is_ours(pid: int, token: str = "", port: int = 0) -> bool` — خطوط ۳۰۷-۳۲۱
- **منطق:** `argv = _process_identity(pid)`؛ argv تهی یا `SERVE_FILE not in argv` → False (۳۱۶-۳۱۸)؛ اگر token هست، عضویت token در argv اثبات است (۳۱۹-۳۲۰)؛ وگرنه پورت (سازگاری با رکوردهای نسخه‌های قبل): `bool(port) and str(port) in argv` (۳۲۱). docstring ۳۱۳-۳۱۴: argv ناخوانا = False — «the cost of refusing is a stale record on disk, the cost of not refusing is a dead innocent process».

### `status(src: Path) -> dict` — خطوط ۳۲۴-۳۴۵
- **خروجی:** `{running, pid, port, url}`.
- **منطق گام‌به‌گام:** (۱) pidfile خوانده می‌شود (read از دیسک نه `_running` — تا پاسخ از restart لازاروس جان سالم به ببرد؛ docstring ۳۲۸-۳۲۹)؛ غیر-dict → حالت خاموش صفرشده (۳۳۲-۳۳۴)؛ (۲) `pid`/`port` با `int(... or 0)` (۳۳۶-۳۳۷)؛ (۳) pid نامعتبر یا پروسهٔ مرده → `_forget` و خاموش (۳۳۸-۳۴۰)؛ (۴) هویت تأییدنشده (توکن/پورت در argv نیست — PID بازیافتی) → `_forget` و خاموش؛ کامنت ۳۴۲: «the record lies about a live process» (۳۴۱-۳۴۳)؛ (۵) وگرنه `{running: True, pid, port, url: f"http://localhost:{port}/"}` (۳۴۴-۳۴۵).

### `import_check(src: Path, *, job=None) -> Step` — خطوط ۳۵۲-۴۰۲
- **خروجی:** `Step("import", ok, detail)`؛ traceback خام در detail می‌رود چون repair مستقیم به مدل می‌دهد (docstring ۳۶۴-۳۶۵).
- **منطق گام‌به‌گام:** (۱) `venv_python(src)`؛ نبود venv → `sys.executable` (۳۶۷-۳۶۹)؛ (۲) `job.step("importing the generated backend")` (۳۷۰-۳۷۱)؛ (۳) probe رشته‌ای (۳۷۳-۳۸۷): `sys.path.insert(0, src)`؛ `try: from backend.app import create_app / except ImportError: from backend.app import app as _a / else: create_app()`؛ هر Exception → `traceback.print_exc()` + `SystemExit(1)`؛ موفقیت → `print('import ok')`؛ (۴) `subprocess.run([interpreter, "-c", probe], cwd=src, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=120, stdin=DEVNULL, shell=False)` (۳۸۹-۳۹۳)؛ (۵) `OSError/SubprocessError` → `Step(False, str(exc))` (۳۹۴-۳۹۵)؛ (۶) ادغام stdout+stderr؛ rc≠0 → `job.log` با ۱۲۰۰ نویسهٔ آخر (۳۹۹-۴۰۰) و `Step(False, output[-4000:])` (۴۰۱)؛ rc=۰ → `Step(True)` (۴۰۲).
- **ارزش (docstring ۳۵۶-۳۶۲):** اولین لحظهٔ اجرای کدِ تولیدشده؛ خطاهایی که parse و substring-assert از آن‌ها می‌گذرد (decorator با نام تعریف‌نشده، import نام اشتباه، نبود `controllers/`) را همان اول می‌گیرد.

### `TESTS_TIMEOUT = 300` — خط ۴۱۱ (بالا شرح داده شد)

### `run_tests(src: Path, *, job=None, timeout: int = TESTS_TIMEOUT, unverified_ok: bool = False) -> Step` — پس از فیکس TDC-02 (پایهٔ خطی v5.13.3: ۴۱۴-۴۶۴)
- **منطق گام‌به‌گام:** (۱) بدون venv → `Step(True, "no venv, nothing to run")` (۴۳۰-۴۳۳)؛ (۲) بدون `backend/tests` → `Step(True, "no backend/tests, nothing to run")` (۴۳۵-۴۳۷)؛ (۳) `pytest --version` با `run_command` و timeout=60 (۴۳۹-۴۴۲)؛ (۴) نبود pytest → اعلام نصب در job با هشدار «pip install pytest runs setup code from pytest's own packages» (۴۴۴-۴۴۷) و `pip install --disable-pip-version-check pytest` با timeout=180 (۴۴۸-۴۵۱)؛ شکست نصب → `Step(True, "pytest could not be installed; skipping the suite")` (۴۵۲-۴۵۴)؛ (۵) اجرای `pytest -q --tb=short --no-header` در cwd=src با `timeout` (۴۵۶-۴۶۰)؛ (۶) rc≠۰ → `Step(False, output[-4000:])` (۴۶۱-۴۶۲)؛ موفقیت → خط آخر خروجی به‌عنوان detail: `f"pytest: {tail}"` (۴۶۳-۴۶۴).
- **فلسفه (docstring ۴۱۶-۴۲۸):** import_check ثابت می‌کند درخت import می‌شود؛ تست‌ها ثابت می‌کنند routeها جواب می‌دهند؛ traceback سرخ نام فایل را می‌دهد که ورودی repair است («a red suite becomes a rewrite instead of a dead end»).

### `smoke_probe(src: Path, *, job=None, timeout: float = 15.0) -> Step` — خطوط ۴۷۱-۴۹۸
- **منطق:** (۱) `status(src)`؛ خاموش → `Step(True, "server not running; nothing to probe")` (۴۸۱-۴۸۴)؛ (۲) `url = http://localhost:{port}/` و `job.step(f"probing {url}")` (۴۸۵-۴۸۷)؛ (۳) `urlopen` با خواندن ۲۰۰۰ بایت اول بدنه (۴۸۸-۴۹۱)؛ (۴) `HTTPError` → `Step(False, f"GET {url} -> {code}")` (۴۹۲-۴۹۳)؛ `URLError/OSError/ValueError` → `Step(False, … failed)` (۴۹۴-۴۹۵)؛ (۵) کد `>= 500` → fail (۴۹۶-۴۹۷)؛ وگرنه `Step(True, f"GET / -> {code}, {len(body)} bytes")` (۴۹۸).
- **نقاب (docstring ۴۷۵-۴۷۹):** `/__alive` فقط شنیدن Flask را ثابت می‌کند؛ این پله بعدی است — ریشه باید فرانت buildشده را بدهد؛ ۵۰۰ یعنی «looks up and answers nothing» و حق ندارد ready نامیده شود.

### `start(src: Path, *, job=None, host: str = "127.0.0.1", port: int | None = None) -> Step` — پس از فیکس MRT-02 (پایهٔ خطی v5.13.3: ۵۰۵–۵۷۱)
- **منطق گام‌به‌گام:** (۱) `status(src)`؛ از قبل روشن → `Step(True, existing["url"])` با لاگ؛ (۲) نبود `backend/` → `Step(True, "no backend/ to run")`؛ (۳) `write_launcher(src)`؛ مفسر venv یا `sys.executable`؛ `port = port or free_port()`؛ `token = secrets.token_hex(16)`؛ (۴) لاگ فرمان در job؛ (۵) بازکردن `.lazarus-serve.log` با حالت `"w"`؛ (۶) `Popen(..., start_new_session=True)`؛ `OSError` → بستن log و `Step(False, str(exc))`؛ (۶‌-پس‌از-فیکس) **ثبت فوری در `_booting[str(src)]` پیش از اولین poll سلامت** — بین spawn و اولین پاسخ `/__alive`، این handle تنها دسترسی به پروسه است (MRT-02)؛ (۷) حلقهٔ بوت تا `BOOT_TIMEOUT` داخل try/finally (پاک‌سازی `_booting` در هر خروجی): خروج پروسه در بوت → بستن log، tail، `Step(False, output)`؛ پاسخ `/__alive` → ثبت در `_running` + `_record` + `Step(True, site)`؛ else `sleep(BOOT_POLL)`؛ (۸) اتمام مهلت → **`_terminate(process)` مستقیم روی handle محلی — به `stop(src)` متکی نیست** (MRT-02: در لحظهٔ timeout پروسه در `_running`/pidfile نیست و stop کور است) → بستن log → `Step(False, "did not answer within …s" + tail)`.
- **raises:** `free_port` در گام (۳) `RuntimeError` می‌تواند پرتاب کند و اینجا گارد ندارد (یافتهٔ §۷).

### `stop(src: Path) -> bool` — پس از فیکس MRT-02 (پایهٔ خطی v5.13.3: ۵۷۴–۶۰۱)
- **خروجی:** True فقط وقتی چیزی واقعاً متوقف شد.
- **منطق گام‌به‌گام:** (۰-پس‌از-فیکس) `_booting.pop(str(src))`؛ handle بوتِ زنده → `_terminate` مستقیم + `_forget` + True — Stop وسط بوت دیگر کور نیست (MRT-02)؛ (۱) `process = _running.pop(str(src))`؛ handle زنده → `_terminate(process)` + `_forget` + True؛ (۲) وگرنه pidfile خوانده می‌شود؛ (۳) اگر pid هست و زنده و `_is_ours(pid, token, port)` → `_terminate_pid(pid)` + `_forget` + True؛ (۴) در غیر این صورت فقط `_forget` و False.
- **قرارداد (docstring ۵۷۸-۵۸۲):** handle زنده اثبات خودبه‌خودی است؛ pidfile نیست — پیش از هر سیگنال argv لانچر + توکن باید تأیید شود؛ سیگنال «زنجیره است نه یک ضربه».

### `_terminate_pid(pid: int) -> None` — خطوط ۶۰۴-۶۲۰
- **منطق:** حلقه روی `(SIGTERM, SIGKILL)`: اول `os.killpg(os.getpgid(pid), sig)`؛ روی `ProcessLookupError/PermissionError/OSError` → `os.kill(pid, sig)` و حتی آن هم شکست بخورد بی‌صدا (۶۰۶-۶۱۳)؛ برای SIGKILL بلافاصله `return` (۶۱۴-۶۱۵)؛ برای SIGTERM انتظار تا `_STOP_GRACE` با poll هر ۰.۲ ثانیه روی `_alive` (۶۱۶-۶۲۰).

### `_terminate(process: subprocess.Popen) -> None` — خطوط ۶۲۳-۶۳۴
- **منطق:** `killpg(getpgid(pid), SIGTERM)` با fallback `process.terminate()` (۶۲۴-۶۲۷)؛ `process.wait(timeout=8)` (۶۲۸-۶۲۹)؛ `TimeoutExpired` → `killpg(SIGKILL)` با fallback `process.kill()` (۶۳۰-۶۳۴). عدد ۸ دوبارهٔ `_STOP_GRACE` است (کامنت ۵۹-۶۰ این تفکیک را می‌گوید).

### `_tail(path: Path, limit: int = _OUTPUT_TAIL) -> str` — خطوط ۶۳۷-۶۴۱
- `read_text("utf-8", errors="replace").strip()[-limit:]`؛ `OSError` → `""`.

## ۶) پوشش ترتیبی فایل

| خطوط | چه چیزی هست | چرا لازم است |
|---|---|---|
| ۱-۱۱ | docstring: مسئله | چرا publish تنها کافی نیست: صفحه‌ای که fetchهایش می‌میرد بدتر از شکست صادقانه است |
| ۱۳-۲۴ | بخش «لانچر دستِ لازاروس است» | قطعی‌بودن `serve.py`، تک‌origin و حذف CORS/پروکسی، مقایسه با پروکسی dev سرور vite |
| ۲۶-۳۵ | بخش Lifecycle | جدول in-memory + دیسک، توقف با تأیید هویت، ارتقای SIGTERM→SIGKILL |
| ۳۸-۵۳ | importها | ۹ ماژول stdlib + `LAUNCHER_FILE` از profiles + `projects` + سه نماد از toolchain |
| ۵۵-۵۷ | `SERVE_FILE`، `PIDFILE` | نام‌های فیزیکی لانچر و pidfile |
| ۵۹-۶۱ | `_STOP_GRACE` | مهارت SIGTERM فقط برای مسیر pid-only |
| ۶۳-۶۶ | `FIRST_PORT`/`LAST_PORT` | بازهٔ پورت پروژهٔ تولیدشده، دور از ۵۰۰۰ خودِ لازاروس |
| ۶۸-۷۱ | `BOOT_TIMEOUT`/`BOOT_POLL` | پارامترهای انتظار بوت (سخاوم به‌خاطر seed/migration) |
| ۷۳-۷۶ | `_OUTPUT_TAIL` + `_running` | سقف لاگ و جدول پروسه‌های زنده |
| ۷۹-۹۵ | سربرگ لانچر + docstring قالب | قرارداد `python serve.py [--host] [--port]`، prefix API و SPA fallback |
| ۹۷-۱۰۷ | ستون‌بندی قالب: importها، `ROOT` در sys.path، `DIST` | اجرا مستقل از CWD و نشانی `frontend/dist` |
| ۱۱۰-۱۱۷ | `_load_app` (درون قالب) | تحمل هر دو سبک backend: `create_app()` یا app ماژولی |
| ۱۲۰-۱۴۱ | `_prepare` (درون قالب) | migration/seed اختیاری با امضاهای چندگانه و شکست غیرمرگبار |
| ۱۴۴-۱۵۸ | `_mount_frontend` (درون قالب) | مانت catch-all فرانت یا «API only» |
| ۱۶۱-۱۸۵ | `main` + `__main__` (درون قالب) | argparse با `--serve-token`، `/__alive`، اجرای Flask بدون reloader |
| ۱۸۹-۱۹۳ | `write_launcher` | تنها نویسندهٔ `serve.py` |
| ۱۹۶-۲۰۶ | کامنت TOCTOU + `_reservations`/TTL | رزرو درون‌پروسه‌ای با عمر ۶۰ ثانیه، نه قفل |
| ۲۰۹-۲۳۵ | `free_port` | پرسش از OS با بایند واقعی؛ RuntimeError در اتمام بازه |
| ۲۳۸-۲۴۵ | `_answers` | سلامت HTTP با تحمل 4xx و رد 5xx |
| ۲۴۸-۲۵۹ | کامنت + `_pidfile`/`_record` | ساختار pidfile `{pid,port,token,started}` |
| ۲۶۲-۲۷۶ | `_forget`/`_alive` | حذف بی‌سروصدا و تست حیات با kill(0) |
| ۲۷۹-۳۰۴ | `_process_identity` | argv از /proc با fallback `ps` — زیربنای ضد PID-recycling |
| ۳۰۷-۳۲۱ | `_is_ours` | سیاست سخت‌گیرانه: argv ناخوانا یعنی «ما نیست» |
| ۳۲۴-۳۴۵ | `status` | حالت از دیسک؛ پاک‌سازی رکورد دروغو؛ url نهایی |
| ۳۴۸-۴۰۲ | کامنت + `import_check` | ارزان‌ترین بررسی واقعی: import بک‌اند در venv خودش، traceback برای repair |
| ۴۰۵-۴۶۴ | کامنت + `TESTS_TIMEOUT`/`TESTS_SKIPPED` + `_never_ran` + `run_tests` | سوت پروژه؛ پس از TDC-02 هر «هرگز اجرا نشد» گام قرمزِ برچسب‌دار است |
| (تست‌ها) | `tests/test_runtime_repair.py` بخش «The tests gate never lies» (۶ تست) + `tests/test_fastmode_fc.py::test_quick_tests_step_is_honestly_unverified` | fail-closed سه شکل skip + گیت publish + opt-in برچسب‌دار + quick قرمزِ غیرمسدودکننده |
| ۴۶۷-۴۹۸ | کامنت + `smoke_probe` | GET / روی سایت واقعی؛ ۵۰۰ یعنی ready نیست |
| ۵۰۱-۵۷۱ | کامنت + `start` | چرخهٔ کامل spawn: لانچر، پورت، توکن، log، بوت‌پول، ثبت pidfile |
| ۵۷۴-۶۰۱ | `stop` | دو مسیر توقف (handle/pidfile) با تأیید هویت اجباری |
| ۶۰۴-۶۳۴ | `_terminate_pid`/`_terminate` | زنجیرهٔ SIGTERM→wait→SIGKILL در هر دو مسیر |
| ۶۳۷-۶۴۱ | `_tail` | خواندن ایمن انتهای log |

پوشش از خط ۱ تا ۶۴۱ بدون شکاف.

## ۷) بازبینی سخت‌گیرانه

1. **سرور یتیم در timeout بوت — `start` در برابر `stop` — ✅ بسته‌شده با فیکس MRT-02 (PR `[RUN]`):** ثبت فوری `_booting[str(src)]` پس از Popen و پاک‌سازی آن در finally؛ مسیر timeout حالا `_terminate(process)` را مستقیم روی handle محلی اجرا می‌کند و به جست‌وجوی `stop(src)` متکی نیست؛ `stop()` نیز ابتدا رجیستری بوت را می‌سنجد تا Stopِ وسط بوت کارساز باشد. تست‌های بازتولیدکننده: `tests/test_runtime_repair.py::test_boot_health_timeout_leaves_no_orphan` (بازتولید دقیق ممیزی با BOOT_TIMEOUT=0.25 و create_app خوابیده)، `::test_stop_reaches_a_server_that_is_still_booting`، `::test_boot_timeout_terminates_without_relying_on_the_registry` (مسیر timeout مستقل از رجیستری). جهش‌آزمایی ۴/۴ کشته (scripts/run_mutants_mrt02.py بیرون repo).
2. **نشت fd log در مسیر موفق — `start`:۵۳۶ و ۵۵۹-۵۶۴.** `log = open(...)` در هر سه مسیر شکست بسته می‌شود (۵۴۶/۵۵۳/۵۶۸) اما در مسیر موفقیتِ بازگشتی در ۵۶۴ هرگز `close` نمی‌شود؛ هر start موفق یک فد باز در فرایند لازاروس می‌گذارد (تا GC/C lose تفسیری). با restartهای مکرر live_edit تجمع می‌یابد.
3. **بلع `TypeError` واقعی در seed — قالب `_prepare`:۱۳۴-۱۴۱.** `try: entry() except TypeError: entry(app)` هر `TypeError` پرتاب‌شده از *درون* seed را هم «امضای نادرست» پنداشته با `app` دوباره صدا می‌زند؛ خطای دوم (و پیام `[serve] … did not complete`) علت اصلی را پنهان می‌کند و دیباگ seed خراب را گمراه‌کننده می‌کند.
4. **شکستن هویت با مسیرهای دارای فاصله — `_process_identity`:۳۰۴ ↔ `_is_ours`:۳۱۷-۳۲۱.** مسیر fallback `ps` خروجی را با `.split()` (whitespace) می‌شکند؛ در پروژه‌ای با فاصله در مسیر، توکن/`serve.py` به‌عنوان المنت دقیق پیدا نمی‌شود → `_is_ours`=False → `status` «خاموش» و `stop` امتناع → سرور زنده غیرقابل‌توقف از این مسیر (مسیر /proc در لینوکس سالم است؛ پلتفرم‌های بدون /proc آسیب‌پذیرند).
5. **`ok=True` برای skipهای ساکت — `run_tests` — ✅ سه شکل اول بسته‌شده با فیکس TDC-02 (PR `[RUN]`):** نبود venv / نبود backend/tests / شکست نصب pytest حالا از `_never_ran` می‌گذرند: `Step("tests", False, "tests skipped: … -- the suite never ran (unverified)")`؛ در standard گیت publish را می‌بندد و با `allow_unverified=True` (opt-in صریح اپراتور در `toolchain.build`) سبزِ برچسب‌دار می‌شود؛ در quick گام قرمز ثبت می‌شود ولی quick به مسیر خودش ادامه می‌دهد (ok نتیجهٔ quick روی publish/serve است). شکل چهارم («سرور روشن نیست» در `smoke_probe`:۴۸۴) یافتهٔ مستقلی است و خارج از این PR ماند.
6. **`free_port`: TOCTOU و probe تک-اینترفیس — ۲۰۰-۲۰۴، ۲۲۷-۲۳۰، و `start`:۵۲۷.** کامنت خود فایل پنجرهٔ رقابت را می‌پذیرد؛ علاوه بر آن probe فقط روی `127.0.0.1` بایند می‌کند در حالی که سرور می‌تواند روی host دیگری (مثلاً `0.0.0.0` از تماس‌دهنده) گوش دهد و پورتِ ازاد در loopback روی اینترفیس دیگر اشغال باشد. همچنین `RuntimeError` اتمام بازه در `start` گارد ندارد (در web/app.py:526-526 گرفته می‌شود، در toolchain:452/791 بدون catch صریح دیده می‌شود) و می‌تواند به‌جای Step ناموفق، build را با exception بیندازد.
7. **zombie و grace کامل — `_terminate_pid`:۶۱۶-۶۲۰ ↔ `_alive`:۲۶۹-۲۷۶.** `kill(pid,0)` برای پروسهٔ zombie هم موفق است؛ اگر سرور پس از SIGTERM zombie شود (بدون reap چون پدرِ pid-only آن لازاروس نیست)، حلقهٔ انتظار همیشه تا ۸ ثانیهٔ کامل می‌ماند و سپس SIGKILL به زombie بی‌اثر زده می‌شود — تأخیر پایدار در هر stop مسیر pidfile.
8. **pidfile خراب → `ValueError` — `status`:۳۳۶-۳۳۷ (و `stop`:۵۹۳-۵۹۵).** `int(recorded.get("pid") or 0)` روی رشتهٔ غیرعددی (دستکاری/خرابی دستی JSON) استثنای `ValueError` می‌دهد که گرفته نمی‌شود؛ در حالی که `projects.read_json` خرابی JSON را با default پوشش می‌دهد، محتوای با تیپ غلط را نه.
9. **رقابت start دوبل — `start`:۵۱۵-۵۱۹ و ۵۵۹-۵۶۰.** بدون قفل: دو فراخوانی همروند برای یک پروژه هر دو از گیت `status` رد می‌شوند، دو سرور روی دو پورت spawn می‌شود و دومین `_running[str(src)]`/`_record` اولی را بازنویسی می‌کند → سرور اول فقط از طریق pidfile (که حالا pid دومی را دارد) قابل توقف نیست → یتیم. در عمل تماس‌ها توالی‌اند (live_edit: stop سپس start) اما قرارداد ایمن نیست.
10. **تکرار عدد ۵۱۰۰ — `FIRST_PORT`:۶۵ ↔ قالب لانچر:۱۶۴-۱۶۵.** پیش‌فرض `--port` داخل `serve.py` تولیدی مستقل از `FIRST_PORT` هاردکد شده؛ تغییر بازهٔ ماژول، پیش‌فرض لانچر اجراشده با env خالی را به‌روز نمی‌کند (البته `start` همیشه `--port` صریح می‌دهد؛ drift فقط در اجرای دستی `python serve.py` پیداست).
11. **ریسک اطلاعاتی pidfile — `_record`:۲۵۶-۲۵۹.** توکن هویتی داخل `.lazarus-serve.json` در ریشهٔ پروژهٔ تولیدشده می‌نشیند و با copy/publishهای معمول جابه‌جا می‌شود؛ توکن را می‌خواند هرکس به درخت فایل دسترسی دارد (مدل تهدید محلی؛ اثر: توان stop جعلی فقط با کنترل هم‌زمان argv — عملاً نیازمند همان دسترسی). کم‌خطر اما شایان ذکر.
12. **TODO/کد مرده:** TODO صریح یافت نشد. نکتهٔ جزئی: `status` همیشه `http://localhost:{port}/` برمی‌گرداند حتی وقتی سرور روی host دیگری از `--host` بوت شده (۳۴۴-۳۴۵ و ۵۶۱) — گزارشی، نه عملیاتی. ماسک‌شدن ImportError دوم در `_load_app` قالب (۱۱۲-۱۱۶) با زنجیرهٔ context پایتون در traceback قابل ردیابی می‌ماند؛ خطای مستقل ریسک بالای یافت نشد.

## ۸) اتصال‌ها

**چه کسانی این فایل را مصرف می‌کنند** (Grep روی src/ و tests/):

| مصرف‌کننده | محل | دقیقاً چه |
|---|---|---|
| `src/lazarus/modules/toolchain.py` | ۳۷۵ (import در `_build_quick`)، ۴۱۶/۴۲۰ `import_check`، ۴۳۴ `run_tests`، ۴۴۵ `import_check`، ۴۵۲ `start`، ۴۵۴ `smoke_probe`؛ ۶۶۰ (import در `build`؛ کامنت «runtime imports from here»)، ۷۵۳/۷۶۳/۷۸۰ `import_check`/`run_tests` در repair loop، ۷۹۱ `start`، ۷۹۲/۸۱۵ `smoke_probe`، ۷۹۹ `from . import runtime_agent, runtime as _rt` | گیت‌های import/تست/سرو/دود هر دو مسیر build و حلقهٔ repair؛ docstringهای ۲۸-۳۰ و ۶۵۵-۶۵۸ قرارداد را روایت می‌کنند |
| `src/lazarus/modules/live_edit.py` | ۲۳۹-۲۴۱ `status`، ۲۷۵ (import مشترک با toolchain)، ۳۶۳-۳۶۴ `stop`+`start`، ۳۷۲ `smoke_probe`، ۳۹۲-۳۹۸ `stop`+`start` در مسیر دیگر | چرخهٔ restart بعد از هر ویرایش زنده و سنجش سلامت پس از آن |
| `src/lazarus/web/app.py` | ۵۲۳-۵۲۵ `runtime.free_port(*OUTPUT_PORT_RANGE)` با catch `RuntimeError` (۵۲۶-۵۲۷) | تخصیص پورت output-app در بوت لازاروس؛ بقیهٔ استک toolchain به‌تعویق انداخته می‌شود |
| `tests/test_runtime_repair.py` | ۳۰ (import) و ۱۲۳/۱۳۳/۱۵۰/۲۳۸/۲۶۰/۲۷۶ `import_check`، ۲۰۱/۲۸۸/۳۰۶ `write_launcher`، ۳۳۵/۴۵۵-۴۵۶ `free_port`، ۳۴۳-۳۵۰ `status`، ۳۸۱-۴۴۵ `stop`، ۷۱۲/۷۳۲ `import_check` با FakeJob | قراردادهای قفل‌شده: import-smoke، محتوای لانچر، یکتایی پورت، رد PID بازیافتی/متعلق به غیر، زنجیرهٔ SIGTERM→SIGKILL |
| `tests/test_fastmode_fc.py` | ۵ (docstring: «`runtime.start` is …») | ارجاع مستندات تست quick |
| `scripts/setup_agent_board.py` | ۱۱۸ (متن کارت T1.4 «ایمن‌سازی runtime.stop (PID recycling)») | فراموضعی؛ نشان می‌دهد ایمن‌سازی stop بخشی از بورد کارها بوده |

**این فایل چه چیزهایی را مصرف می‌کند:** `LAUNCHER_FILE = "serve.py"` از `engine/profiles/flask_react_sqlite.py:85` با re-export هاردکد در `profiles/__init__.py:24` (همان هشدار استکِ دوم که در مستند profiles آمده)؛ `projects.write_json` (projects.py:215) و `projects.read_json` (projects.py:230)؛ `toolchain.Step` (toolchain.py:85-88)، `run_command` (۱۰۷) و `venv_python` (۱۴۰). خروجی عملیاتی‌اش (pidfile `.lazarus-serve.json` و log `.lazarus-serve.log`) داخل ریشهٔ پروژهٔ تولیدشده نوشته می‌شود و `serve.py` تولیدی آن است که در quick هم به‌عنوان لانچر همان origin صفحات `quickbuild` عمل می‌کند.

## wiring MRT-03 (برش ۲ — PR #52، ریویو RUN کامل شد)

چهار call site طبق نیاز شبکه کلاس‌بندی شدند: pip install pytest ← `INSTALL_POLICY`، pytest ← پیش‌فرض `BUILD_POLICY`، و launcher سایت تولیدشده ← `SERVE_POLICY` (env scrub + rlimits، بدون netns تا smoke check پدر به loopback برسد). در ریویو RUN (عامل A به‌جای RUN طبق دستور کارفرما) یک seam پنجم کشف و در همان PR amend شد: `import_check` (خط ۳۹۷) کد تولیدشده را با env والد اجرا می‌کرد — اکنون `child_env(BUILD_POLICY)` + `preexec_for(BUILD_POLICY)` می‌گیرد؛ پروب هفتمِ `tests/test_mrt03_wiring.py` این نشت را قفل می‌کند. دو seam باقی‌مانده از عمد بدون sandbox‌اند: `_argv_of` فقط `ps` میزبان را می‌خواند و `spawn` خودِ sandbox است.

## بسته‌شدن MRT-04 (PR #55)

`import_check` دیگر `subprocess.run` خام ندارد — از گلوگاه `run_command` عبور می‌کند: سقف ۱۲۰ثانیه‌اش اکنون کل درخت پردازه را می‌بندد و BUILD_POLICY sandbox دوران wiring را نیز در یک نقطه نگه می‌دارد. (بعد از این PR تنها `subprocess.run` باقی‌مانده در runtime، `_argv_of` است که فقط `ps` میزبان را می‌خواند.)
