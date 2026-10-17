# مستند کامل فایل `src/lazarus/modules/jobs.py`
> تولیدشده در بازبینی عمیق ۴-عاملی LAZARUS · commit 00c699e · tag v5.13.3 · 2026-10-16

## ۱) شناسنامه

| ویژگی | مقدار |
|---|---|
| مسیر نسبی | `src/lazarus/modules/jobs.py` |
| تعداد خطوط واقعی | ۳۱۰ خط + سطر پایانی (لیست مرجع: ۳۱۰) |
| نوع فایل | Python — زیرساخت کارهای پس‌زمینه (jobs) |
| جایگاه در پکیج | زیر `src/lazarus/modules/` کنار session/live_edit/runtime/toolchain؛ بین `web/app.py` (درخواست‌دهنده) و هر work function طولانی |
| نقش یک‌خطی | کلاس `Job` (وضعیت/لگ/توقف/نوتِ انتظار) + `Registry` (شروع نخ، تک-اجرا، نگه‌داشتن jobهای تمام‌شده، پاک‌سازی) + استثنای `Busy` + singleton `registry` |

## ۲) جایگاه در معماری

docstring (خط ۱–۲۳) مسئله را می‌گوید: یک build کامل چندین کال مدل است؛ داخل `POST /api/chat` هیچ‌چیز زنده نمی‌ماند — «مرورگر تسلیم می‌شود و هر پروکسی جلوی اپ زودتر» — پس request یک نخ می‌سازد، job id برمی‌گرداند و صفحهٔ چت `GET /api/build/<job>` را poll می‌کند. تابع کار یک `Job` می‌گیرد و از طریق آن صحبت می‌کند (`job.plan`، `job.step`، `job.at`، `job.log`، `job.stopping`). `stopping` **poll** می‌شود نه enforce (خط ۲۰–۲۲): «نخی را نمی‌توان وسط نوشتن امن کشت و executor در حال نوشتن فایل است؛ بین دستورالعمل‌ها چک می‌شود، جایی که توقف پروژه را منسجم و قابل‌ادامه می‌گذارد». این فایل پس از 5.13.3 صاحب یک لایهٔ تازه است: شنوندهٔ retry (`Registry._retry_listener` + `lib.set_retry_listener`) که در نخ worker ثبت می‌شود تا پیام «⏳ محدودیت نرخ API — تلاش n از 5 · صبر X ثانیه» روی سطر step بنشیند و نوار «در انتظار» نشان دهد نه «یخ‌زده» (ریشهٔ گزارش مالک در 5.13.2/5.13.3).

## ۳) وابستگی‌ها

| واردشده | از کجا | برای چه |
|---|---|---|
| `threading` | stdlib (خط ۲۷) | `Lock` (Job/Registry)، `Event` (توقف)، `Thread` (daemon worker) |
| `time` | stdlib (خط ۲۸) | `time.time()` برای started/finished/elapsed |
| `traceback` | stdlib (خط ۲۹) | `format_exc` در `_run` — «نخِ مرده باید بگوید چرا» |
| `uuid` | stdlib (خط ۳۰) | id کوتاه ۱۲ نویسی‌ای hex |
| `lib` | `..engine` (خط ۳۲) | `set_retry_listener` / `clear_retry_listener` (5.13.3) |

## ۴) ثابت‌ها و متغیرهای سطح ماژول

| نام | نوع | مقدار | نقش |
|---|---|---|---|
| `_LOG_LIMIT` (خط ۳۶) | int | `500` | سقف لگ؛ «به‌قدر کافی برای دیدن چه رخ داد، کران‌دار تا build طولانی در پروسه‌ای که هفته‌ها بالا می‌ماند بی‌کران رشد نکند» |
| `_KEEP_FINISHED` (خط ۴۱) | int | `8` | تعداد jobهای تمام‌شدهٔ نگه‌داشته‌شده؛ «تا pollی که بعد از پایان job می‌رسد جواب بگیرد نه "unknown job"» — فقط چند مورد آخر چون کل لگشان را حمل می‌کنند |
| `RUNNING` (خط ۴۳) | str | `"running"` | state فعال |
| `DONE` (خط ۴۴) | str | `"done"` | پایان موفق |
| `FAILED` (خط ۴۵) | str | `"failed"` | پایان با خطا |
| `STOPPED` (خط ۴۶) | str | `"stopped"` | پایان با درخواست توقف |
| `registry` (خط ۳۱۰) | `Registry` | singleton؛ «اپ یک registry دارد. تست‌ها خودشان می‌سازند تا این را شریک نشوند» | نقطهٔ دسترسی app |

## ۵) کلاس‌ها و توابع

### `class Job` — خطوط ۴۹–۱۷۷
«یک واحد کار پس‌زمینه و هر چیزی که poller می‌خواهد بداند.»

**صفت‌ها (تطابق جدول):**

| صفت | نوع | مقدار اولیه | نقش |
|---|---|---|---|
| `id` | str | `uuid.uuid4().hex[:12]` | شناسهٔ poll |
| `kind` | str | آرگومان | نوع job (مثلاً build/blueprint/edit) |
| `label` | str | آرگومان (پیش‌فرض "") | برچسب نمایش |
| `state` | str | RUNNING | چرخهٔ حیات |
| `total` | int | 0 | مخرج نوار (plan) |
| `done` | int | 0 | شمارندهٔ پیشرفت |
| `now` | str | "" | برچسب گام فعلی |
| `error` | str | "" | پیام خطا |
| `result` | None | None | خروجی work function |
| `started` | float | `time.time()` | آغاز |
| `finished` | float | 0.0 | لحظهٔ پایان (0=نیست) |
| `_log` | list[str] | [] | حلقهٔ لگ کران‌دار |
| `_note` | str | "" | نوتِ انتظار (لایوسی در retry) — «بدون آن مرحله‌ای که 429 را منتظر می‌ماند یخ‌زده خوانده می‌شود — گزارش مالک روی 5.13.2» (خط ۶۵–۶۸) |
| `_lock` | `threading.Lock` | — | محافظ همهٔ وضعیت |
| `_stop` | `threading.Event` | — | سیگنال توقف |
| `_numbered` | bool | False | «توسط `at()` ست می‌شود؛ جوب خودش را شمرده پس `_finish` نباید یکی اضافه کند» (خط ۷۲–۷۴) |

**متدها:**

- `plan(total: int) -> None` (۷۸–۸۱): زیر قفل `self.total = int(total)` — اعلام تعداد گام‌ها وقتی معلوم شد.
- `step(now: str) -> None` (۸۳–۸۹): «آغاز یک گام؛ قبلی را تمام‌شده می‌شمارد» — اگر `self.now` بوم بود `done += 1`؛ `now = now`؛ `_note = ""` (نوت پاک می‌شود).
- `at(index: int, now: str) -> None` (۹۱–۱۰۹): «آغاز گام شماره‌دار، وقتی worker شمارهٔ خودش را می‌داند.» docstring توضیح تمایز: `step()` شمردن می‌کند و مناسب executorِ فهرست‌رو است؛ blueprint این‌طور نیست — «"[3/10]" اعلام می‌کند و مراحل انجام‌شدهٔ resume را skip می‌کند و شمارنده در همان skip از مسیر می‌افتد»؛ اینجا worker شماره را می‌گوید و «فقط رو به جلو می‌رود تا یک run ادامه‌دار نتواند به‌ظاهر عقب برگردد» (`done = max(done, max(0, int(index)))`). `_numbered = True`.
- `log(line: str) -> None` (۱۱۱–۱۱۵): append + برش به ۵۰۰ عضو آخری (`del self._log[:-_LOG_LIMIT]`).
- `retry_note(message: str) -> None` (۱۱۷–۱۲۸): «لایوسی حین انتظار کال مدل برای transport retry»؛ فقط `_note` را می‌نویسد؛ «نوت در `now` اسنپ‌شات ترکیب می‌شود — نوار هم برچسب گام و شمارنده‌اش را نگه می‌دارد و هم نشانِ انتظار می‌گیرد — و `step()/at()` بعدی پاکش می‌کند. هرگز `done` را نمی‌جاند».
- `stopping` property (۱۳۰–۱۳۳): `self._stop.is_set()` — بدون قفل (Event thread-safe است).
- `snapshot() -> dict` (۱۳۷–۱۵۴): «dict ساده برای JSON؛ هرگز قفل یا Event را نشت نمی‌دهد.» ترکیب نوت: `now = f"{now} · {self._note}"` (یا فقط نوت اگر now خالی). کلیدها: id/kind/label/state/done/total/now/error/log (copy)/elapsed (`round((finished or time.time()) - started, 1)`).
- `request_stop() -> None` (۱۵۸–۱۵۹): `_stop.set()`.
- `_finish(state: str, error: str = "") -> None` (۱۶۱–۱۷۷): منطق شمارش پایانی: اگر DONE و `now` بوم و `_numbered` نیست ← `done += 1` (کامنت: «همین شمردن است که job تمام‌شده را 81/81 می‌خواند نه 80/81»)؛ اگر DONE و `_numbered` و `total` ← `done = total` (کامنت: «مرحله‌ای که موتور در resume رد کرده به هر حال تمام است؛ job تمام‌شده پر می‌خواند، نه گیر در 8/10 چون دو مرحله کاری برای انجام نداشتند»). سپس `now=""`، state/error/finished.

### `class Registry` — خطوط ۱۸۰–۲۹۸
«هر jobی که این پروسه اجرا کرده و آن یکی که الان می‌رود.»

**صفت‌ها:**

| صفت | نوع | نقش |
|---|---|---|
| `_lock` | Lock | محافظ کل ساختار |
| `_jobs` | dict[str, Job] | id→Job |
| `_order` | list[str] | ترتیب ایجاد |
| `_active` | Job \| None | job در حال اجرا (تک) |

**متدها:**

- `_retry_listener(job) -> callable` — staticmethod (۱۹۱–۲۱۴): کارخانهٔ شنوندهٔ retry برای یک Job. فرهنگ kindها: rate_limit→«محدودیت نرخ API»، server→«خطای سرور ارائه‌دهنده»، timeout→«پاسخ دیرهنگام»، network→«خطای شبکه»، empty→«پاسخ خالی مدل»، retry→«تلاش مجدد». `on_retry(kind, try_no, total, wait)` ← `job.retry_note(f"⏳ {label} — تلاش {try_no} از {total} · صبر {max(1, round(wait))} ثانیه")`. docstring: «موارد retry موتور به زبان کاربر روی سطر step گفته می‌شود؛ ثبتِ thread-local چیزی است که scope می‌کند: نخِ worker نوت را می‌گیرد و ask_ai بقیهٔ نخ‌ها دست‌نخورده می‌ماند».
- `get(job_id) -> Job | None` (۲۱۸–۲۲۰): جستجو زیر قفل.
- `finished() -> list[Job]` (۲۲۲–۲۳۹): «هر jobی که ایستاده، از کهنه به تازه.» قبل از بازگشت `_prune()` (زیر قفل). docstring دلیل: «مسیر poll پاسخِ job تمام‌شده را اولین بار که جمع می‌کند ثبت می‌کند؛ مرورگری که polling را رها کرد — reload، تب بسته، اتصال قطع — پاسخ را بی‌ثبت گذاشت و تاریخ چت خطی که واقعاً تولید شده را از دست می‌داد. این تابع به route اجازه می‌دهد بعداً آن پاسخ‌ها را جمع کند». پاک‌سازی هم فقط این‌جا ممکن است چون «`start()` تنها وقتی پروسه بی‌کار است هرگز اجرا نمی‌شود؛ بدون prune اینجا استخر تمام‌شده‌ها فقط بزرگ می‌شد».
- `active() -> Job | None` (۲۴۱–۲۴۶): «job در حال اجرا یا None؛ بعد از تمام‌شدن نخ خودش را پاک می‌کند» — زیر قفل اگر state != RUNNING ← `_active = None`.
- `start(kind, work, *, label="") -> Job` (۲۵۰–۲۷۱): **یکی در هر لحظه**؛ اگر active RUNNING ← `raise Busy(self._active)` (docstring: «دو build هم‌زمان روی همان دایرکتوری پروژه و همان program.json می‌دویدند و دومی پیشرفت اولی را با کپی کهنه‌اش overwrite می‌کرد»). ساخت Job، ثبت در `_jobs`/`_order`، `_active = job`، `_prune()` — همه زیر قفل؛ سپس `threading.Thread(target=self._run, args=(job, work), name=f"lazarus-{kind}-{job.id}", daemon=True)` و start.
- `_run(job, work) -> None` — staticmethod (۲۷۳–۲۹۰): (۱) `lib.set_retry_listener(Registry._retry_listener(job))` — نخ worker شنونده را ثبت می‌کند (2.5.13.3). (۲) `job.result = work(job)` در try؛ `except Exception` ← لگ «TRACEBACK\n + format_exc» + **پس از WEBCLI-04 (PR #45): `logger.error("job %s (%s) failed", job.id, job.kind, exc_info=exc)` روی logger `lazarus.modules.jobs` — فریم‌ها با کلید job id در لاگ محافظت‌شدهٔ سرور** + `job._finish(FAILED, str(exc) or exc.__class__.__name__)` + return (کامنت: traceback به لگ می‌رود نه صفحه — «کاربر پیام را می‌گیرد و هرکه لگ را می‌بیند فریم‌ها را؛ گم‌کردنش همان چیزی است که build شکسته را به "یک چیزی خراب شد" بی‌اقدام تبدیل می‌کند»)؛ `finally` ← `lib.clear_retry_listener()` («نخ دارد می‌رود؛ نباید شنوندهٔ این job را به هرچه بعداً روی آن می‌رود ببرد»). (۳) خارج از try: `job._finish(STOPPED if job.stopping else DONE)`.
- `_prune() -> None` (۲۹۲–۲۹۸): «قدیمی‌ترین jobهای تمام‌شده را می‌اندازد؛ caller قفل را نگه داشته» — اگر بیش از `_KEEP_FINISHED` تمام‌شده باشد، اولین‌ها (به‌جز ۸ آخر) حذف.

### `class Busy(RuntimeError)` — خطوط ۳۰۱–۳۰۶
«وقتی job دومی شروع شود در حالی که یکی هنوز می‌رود.» صفت اضافه: `self.job` (job جاری). پیام: `f"a {job.kind} job is already running"`.

### singleton `registry = Registry()` — خط ۳۱۰

## ۶) پوشش ترتیبی فایل

| خطوط | چی هست | چرا |
|---|---|---|
| ۱–۲۳ | docstring: چرا job پس‌زمینه + نمونهٔ work() + فلسفهٔ poll-بودن توقف | قرارداد مصرف |
| ۲۵–۳۲ | importها (threading/time/traceback/uuid/lib) | زیرساخت |
| ۳۴–۴۶ | `_LOG_LIMIT`، `_KEEP_FINISHED`، چهار state | ثابت‌های محصول |
| ۴۹–۷۴ | `Job.__init__` + صفت‌ها + کامنت نوت/liveness | هستهٔ وضعیت |
| ۷۶–۱۱۵ | `plan`/`step`/`at`/`log` | نوشتن توسط worker |
| ۱۱۷–۱۳۳ | `retry_note` + `stopping` | لایوسی 429 + سیگنال توقف |
| ۱۳۵–۱۵۴ | `snapshot` | قرارداد JSON برای poll |
| ۱۵۶–۱۷۷ | `request_stop` + `_finish` (قواعد شمارش پایانی) | بستن چرخهٔ حیات |
| ۱۸۰–۱۸۷ | `Registry` + صفت‌ها | مخزن |
| ۱۸۹–۲۱۴ | `_retry_listener` + فرهنگ فارسی kindها | لایهٔ 5.13.3 |
| ۲۱۶–۲۴۶ | `get`/`finished` (با prune)/`active` | کوئری‌ها |
| ۲۴۸–۲۷۱ | `start` + تک-اجرایی + نخ daemon | اجرا |
| ۲۷۳–۲۹۰ | `_run`: ثبت شنونده، خطا→لگ+FAILED، پاک‌کردن شنونده، DONE/STOPPED | چرخهٔ نخ |
| ۲۹۲–۲۹۸ | `_prune` | سقف ۸ |
| ۳۰۱–۳۰۶ | `Busy` | رد درخواست دوم |
| ۳۰۹–۳۱۰ | `registry` singleton | نقطهٔ اتصال app |

## ۷) بازبینی سخت‌گیرانه

- **مسابقهٔ ظریف بین `finished()` و poll route (خط ۲۲۲–۲۳۹):** بازگشت job تمام‌شده فقط از `_jobs` زندهٔ پروسه است؛ اگر پروسه ری‌استارت شود پاسخ‌های جمع‌نشده برای همیشه می‌روند — در docstring پذیرفته شده؛ محدودیت محصولی.
- **`snapshot()` وقتی `finished` صفر است (خط ۱۵۳):** elapsed را از `time.time()` می‌گیرد — درست؛ اما اگر `work` هرگز `plan` نکمنت، `total=0` می‌ماند و نوار 0/0 می‌شود؛ مصرف‌کننده‌های فعلی همیشه plan می‌کنند — فرض اسنادشده نیست، فقط عادت.
- **`_finish(DONE)` با `total` و بدون `_numbered` اگر آخرین step هنوز باز باشد:** قاعدهٔ «done += 1 اگر now بوم» فقط وقتی جواب می‌دهد که آخرین گام با step آغاز شده و هرگز با گام پایانی جایگزین نشده باشد؛ رفتار درست اما وابسته به نیم‌باز بودن now — قرارداد ضمنی بین worker و Job.
- **توقف فقط با polling (خط ۲۰–۲۲):** درخواست توقف بین دو گام اجرایی؛ یک گام طولانی (مثلاً install 960s) نمی‌تواند قطع شود — طراحی انتخابی؛ `should_stop` موتورها همین را به مراحل ریزتر می‌برند.
- **سرریز نشدن `done` از total در `step`:** اگر worker بیش از plan گام بخواند `done` می‌تواند از `total` بزرگ شود (هر دو counter مستقل‌اند)؛ مصرف‌کنندهٔ UI فعلی min نمی‌گیرد؛ ریسک جزئی نمایش.
- **`_prune` فقط در `start` و `finished` (خط ۲۶۵، ۲۳۷):** اگر پروسه فقط pollهای get بگیرد، prune هرگز اجرا نمی‌شود؛ چون `finished()` توسط sweep هر poll route صدا می‌شود، عملاً پوشیده است — اما وابسته به عادت route است.
- **`retry_note` بدون فرم:** متن آزاد؛ سطرهای طولانی UI را می‌شکنند — ترجمهٔ کوتاه فعلی امن است.
- **TODO/کد مرده/ریسک امنیتی:** یافت نشد. (`noqa: BLE001` خط ۲۷۸ دلیلش کامنت دارد.)

## ۸) اتصال‌ها

**چه کسی این را می‌خواند/صدا می‌زند (Grep در src/ و tests/):**
- `src/lazarus/web/app.py` — مسیرهای `/api/build/<job>` و stop و start: `registry.start(...)`، `registry.get(job_id)`، `registry.finished()` (sweep پاسخ‌های جمع‌نشده)، `job.snapshot()`، `job.request_stop()`.
- `src/lazarus/modules/session.py` — در نخ worker: `job.plan/at/step/log/stopping`؛ ثبت پیام‌های `[n/m]` blueprint با `at`.
- `src/lazarus/modules/live_edit.py` و `runtime.py`/`toolchain.py` — مصرف همان قرارداد برای edit/install.
- `lib.set_retry_listener/clear_retry_listener` (`src/lazarus/engine/lib.py`) — جفت رسمی شنوندهٔ 5.13.3.
- تست‌ها: `tests/test_jobs.py`، `tests/test_web.py` (poll/stop)، `tests/test_retry_visibility.py` (۱۲ تست جدید: «نوت روی سطر job از طریق registry واقعی»)، `tests/test_stop_signal.py` (poll-based stop).

**این چه چیزی را می‌خواند/صدا می‌زند:** فقط `engine.lib` (شنوندهٔ retry). هیچ IO دیسک/شبکهٔ مستقیم — تمام نوشتن/خواندن به کارفرمایان Job واگذار است.

## بسته‌شدن WEBCLI-04 (PR #45)

`_run` در شکست، traceback را علاوه بر لگ درون‌حافظه‌ای job، به logger `lazarus.modules.jobs` با پیام حاوی `job.id` و `exc_info=exc` می‌نویسد — شناسه‌ای که پیام کاتالوگ مرورگر نشان می‌دهد به همین ورودی لاگ اشاره می‌کند. `job.error` خام درون‌حافظه‌ای می‌ماند (طبقه‌بندی 429 + تطبیق لاگ)؛ لایهٔ وب (poll/sweep) هرگز آن را به مرورگر یا history نمی‌فرستد.

## پیوست SELF-HEAL (۲۰۲۶-۱۰-۱۸ · PR #73 · merge d1db6d3cf)

> یک ردیف به نقشهٔ `kinds` در `Job._retry_listener` اضافه شد: `"fallback": "رفتن به ارائه‌دهندهٔ جایگزین"` — نُت فارسی روی همان خط step که ۴۲۹/timeout می‌گویند، تا دستِ وسط بیلد به اندپوینت زنده برای کاربر دیده باشد.
