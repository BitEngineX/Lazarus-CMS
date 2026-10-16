# مستند کامل فایل `src/lazarus/engine/blueprint_units.py`
> تولیدشده در بازبینی عمیق ۴-عاملی LAZARUS · commit 00c699e · tag v5.13.3 · 2026-10-16

## ۱) شناسنامه

| ویژگی | مقدار |
|---|---|
| مسیر نسبی | `src/lazarus/engine/blueprint_units.py` |
| تعداد خطوط واقعی | ۳۱۶ خط + سطر پایانی (لیست مرجع: ۳۱۶) |
| نوع فایل | Python — رانندهٔ واحد (unit driver) + kit پرامپت |
| جایگاه در پکیج | یکی از چهار زیرماژولِ facade پس از T7.1؛ فقط `blueprint_store` را import می‌کند و خودش توسط `blueprint_stages` و `blueprint_engine` مصرف می‌شود (docstring خط ۱۰: «Imports only the store; the stage builders import this module») |
| نقش یک‌خطی | `_run_units`: حلقهٔ موازی چک‌پوینت‌دار هر مرحلهٔ batch — skip انجام‌شده‌ها، گیت واحدهای مأیوس، شارژ Budget پیش از کال، چک‌پوینت لحظهٔ موفقیت، طبقه‌بندی خطای quota؛ به‌همراه هلپرهای مشترک متن پرامپت |

## ۲) جایگاه در معماری

این فایل موتور اجرای همهٔ مراحل batch استاندارد است: `build_blueprint` (blueprint_engine.py) برای inventory/classes/methods/tables/ui/api/usecases به `_run_units` زنجیرهٔ (کلید، payload)، worker و apply می‌دهد و این تابع مسئول ترتیب، توقف، بودجه و چک‌پوینت است. قرارداد همزمانی مهم است: **`worker` در نخ استخر اجرا می‌شود و `apply_result` روی نخ caller** — همین «تک‌نویسنده» است که `data` را بدون lock منسجم نگه می‌دارد (docstring خط ۱۷۳–۱۷۷: «It is not the GIL doing the protecting»؛ نخ‌های استخر فقط می‌خوانند و هر واحد برش‌هایی مجزا از آنچه همان لحظه apply می‌شود می‌خواند). خطای quota به «دیوار» (walled) تبدیل می‌شود تا run pause کند و نسوزد.

## ۳) وابستگی‌ها

| واردشده | از کجا | برای چه |
|---|---|---|
| `json` | stdlib (خط ۱۵) | `json.dumps` در `_context_block` |
| `os` | stdlib (خط ۱۶) | خواندن env `LAZARUS_BP_WORKERS` (خط ۳۱) |
| `re` | stdlib (خط ۱۷) | `_IDENT` (خط ۷۱) |
| `Callable` | `collections.abc` (خط ۱۸) | hint `should_stop` |
| `ThreadPoolExecutor`, `as_completed` | `concurrent.futures` (خط ۱۹) | استخر موازی MAX_WORKERS |
| `AIError` | `.lib` (خط ۲۱) | پایهٔ BudgetSkipped و دستگیرهٔ خطای worker |
| `_Stopped`, `normalize_text` | `.proposal_engine` (خط ۲۲) | استثنای توقف صریح + نرمال‌سازی متن |
| `Budget`, `MAX_UNIT_ATTEMPTS`, `_is_quota_error`, `attempts_on`, `classes_of`, `is_done`, `mark_done`, `mark_failed`, `save_blueprint` | `.blueprint_store` (خط ۲۳–۲۵) | لجر چک‌پوینت، بودجه، رسترو کلاس‌ها |

## ۴) ثابت‌ها و متغیرهای سطح ماژول

| نام | نوع | مقدار | نقش |
|---|---|---|---|
| `MAX_WORKERS` (خط ۳۱) | int | `int(os.environ.get("LAZARUS_BP_WORKERS", "3"))` | عرض استخر؛ کامنت ۲۹–۳۰: کمتر از ۶ِ proposal_engine چون blueprint یک مرتبه بزرگی کال بیشتر می‌زند و راحت‌تر به rate limit می‌خورد |
| `_IDENT` (خط ۷۱) | `re.Pattern` | `^[A-Za-z_][A-Za-z0-9_]*$` | اعتبارسنجی شناسهٔ قابل‌استفاده |
| `_TYPE_RULE` (خط ۱۴۳–۱۴۸) | str | متن قاعدهٔ انواع: «هر نوع یا class id از roster، یا enum id، یا primitive از لیست دقیق: string, int, float, decimal, bool, datetime, date, time, uuid, json, bytes, void. کانتینرها list<T> و map<K,V>. هرگز نوعی خارج از roster نساز» | بلاک ثابت پرامپت‌های مرحله |
| `BudgetSkipped` (خط ۳۵–۴۳) | class (AIError) | — | زیرکلاس AIError برای «واحدی که هرگز به API نرسید چون دیوار بالا بود»؛ به‌عنوان AIError همهٔ دستگیره‌های quota موجود کار می‌کنند و به‌عنوان نوع خودش، حلقهٔ completion «skip پیش از کال» را از «رد پس از retry واقعی» تشخیص می‌دهد: فقط اولی شارژش برگردانده می‌شود (docstring خط ۳۹–۴۳) |

## ۵) کلاس‌ها و توابع

### `class BudgetSkipped(AIError)` — خطوط ۳۵–۴۳
- **صفت‌ها:** هیچ (فقط نوع معنایی).
- **نقش:** علامت‌دهی skip بدون مصرف واقعی؛ در `_run_units` شارژِ submit-time را پس می‌گیرد و شمارندهٔ تلاش را صفر نگه می‌دارد.

### `_clean(value, limit: int = 400) -> str` — خطوط ۵۲–۵۳
- **منطق:** `normalize_text(str(value or ""))[:limit]` — نرمال‌سازی + برش.
- **خروجی/raises:** str؛ هیچ.

### `_as_list(value) -> list` — خطوط ۵۷–۶۲
- **منطق:** list ← همان؛ None/"" ← []؛ غیر آن ← [value] (تک‌عضوی).

### `_str_list(value, limit: int = 200) -> list[str]` — خطوط ۶۶–۶۷
- **منطق:** هر عضو `_as_list` با `_clean` تمیز و برش، حذف رشته‌های خالی.

### `_ident(value) -> str` — خطوط ۷۵–۷۸
- **منطق:** `str(value or "").strip()`؛ اگر `_IDENT` خورد همان رشته، وگرنه `""`.
- **کاربرد:** گرفتن شناسه‌های معتبر از پاسخ مدل پیش از رجیستر.

### `_context_block(data: dict) -> str` — خطوط ۸۷–۸۸
- **منطق:** `json.dumps(data.get("design_context") or {}, ensure_ascii=False, indent=2)` — بلوک متن JSON مرحلهٔ context برای پیوست به همهٔ پرامپت‌های بعدی.

### `_architecture_block(data: dict) -> str` — خطوط ۹۲–۹۹
- **منطق:** خط `style: ...` + برای هر layer و module یک خط `layer|module {id}: {responsibility برش ۱۱۰}`؛ join با \n.

### `_class_roster(data: dict, limit: int = 90) -> str` — خطوط ۱۰۳–۱۰۹
- **منطق:** برای هر کلاس از `classes_of` یک سطر `{id} [{stereotype}, {module}] {purpose برش ۹۰}`؛ خالی ← "(none yet)"؛ docstring: «همهٔ نام کلاس‌ها در یک سطر، تا کال‌ها با واقعیت هم‌راستا بمانند».

### `_enum_roster(data: dict) -> str` — خطوط ۱۱۳–۱۱۸
- **منطق:** برای هر enum یک سطر `{id}: نام‌ها با کاما`؛ خالی ← "(none)".

### `_method_roster(data: dict) -> str` — خطوط ۱۲۲–۱۲۸
- **منطق:** برای هر کلاس با متدِ نام‌دار: `{class_id}: name, name, ...`؛ خالی ← "(none yet)".

### `_notes_block(notes: str) -> str` — خطوط ۱۳۲–۱۳۹
- **منطق:** اگر notes خالی ← ""؛ وگرنه بلاک متن «نسخهٔ قبلی این واحد توسط validation رد شد. دقیقاً این مشکلات را رفع کن و هیچ چیز دیگر را تغییر نده:\n{notes}» — کانال بازخورد repair به پرامپت.

### `_run_units(data, units, worker, apply_result, budget, path, progress=None, label="", retry_failed=False, should_stop=None) -> int` — خطوط ۱۵۷–۳۱۶ (هسته)
- **ورودی:** `units` لیست `(key, payload)`؛ `worker(payload)` در نخ استخر و ممکن است AIError بدهد؛ `apply_result(target, payload, result)` روی نخ caller؛ `budget` با پروتکل take/refund/hit_quota/clear_quota/walled/exhausted/total؛ `path` فایل چک‌پوینت؛ `label` برای گزارش؛ `retry_failed` فورس retry؛ `should_stop` poll.
- **خروجی:** int — تعداد واحدِ موفقِ این فراخوان.
- **raises:** عمداً هیچ به بیرون؛ همهٔ خطاها به mark_failed تبدیل می‌شوند.
- **منطق گام‌به‌گام:**
  1. **پیش‌پالایش (۱۸۶–۱۹۹):** done → skip؛ مأیوس (بدون retry_failed) → `exhausted`؛ بقیه → pending. پیام `skipping N unit(s) that keep failing (--retry-failed to try again)`؛ بدون pending ← 0.
  2. **شمارنده‌ها (۲۰۱–۲۰۳):** done/failures/`stalled` (واحدهایی که دیوار سهمیه بلعید؛ «یک‌بار گزارش می‌شود نه یک‌بار برای هرکدام»).
  3. **`guarded(payload)` داخلی (۲۰۵–۲۱۶):** اگر `budget.walled` ← `BudgetSkipped` (کامنت ۲۰۶–۲۰۸: بعد از بالا آمدن دیوار هر کال همان 429 را پس از پنج retry برمی‌گرداند؛ شکست اینجا رایگان است و کوتاه؛ شارژِ submit-time توسط حلقهٔ completion برمی‌گردد). اگر `stopped()` ← `_Stopped()` (کامنت ۲۱۱–۲۱۳: استخر می‌تواند بین درخواست توقف و sweep کنسل، واحد صف‌شده را شروع کند؛ این چک توقف را قطعی می‌کند نه احتمالاتی).
  4. **زیرسالن (۲۲۱–۲۲۸):** برای هر pending: چک stop ← break؛ `budget.take()` ناموفق ← break؛ `pool.submit(guarded, payload)` با نگاشت future→(key,payload). **یعنی شارژ در submit گرفته می‌شود، پیش از ورود به نخ.**
  5. **کنسل پس از توقف (۲۳۰–۲۳۶):** اگر stop فعال ← هر future که `cancel()` شد شارژش `budget.refund()` می‌شود (کامنت ۲۳۱–۲۳۳: واحد شارژ‌شده اما شروع‌نشده برای run رهاشده کال نمی‌سوزاند).
  6. **حلقهٔ `as_completed` (۲۳۸–۲۹۸):**
     - cancelled ← continue؛ اگر stop ← کنسل باقی‌مانده + refund (۲۳۹–۲۴۶).
     - `future.result()`؛ **`_Stopped`** ← refund + continue (واحد نه done نه failed — rerun مثل نو برمی‌دارد)؛ **`BudgetSkipped`** ← refund، `stalled += 1`، `mark_failed(transient=True)` با reason «skipped: the API is rate limiting» (شارژ برمی‌گردد، شمارندهٔ تلاش صفر می‌ماند، run بعدی مثل نو retry می‌کند)؛ **AIError دیگر** ← `failures += 1`؛ اگر `_is_quota_error` و `budget.walled` ← stalled؛ وگرنه `budget.hit_quota()` + پیام `{key}: rate limited - {exc}`؛ در هر دو حالت `mark_failed(transient=True)` (شمارندهٔ تلاش دست‌نخورده)؛ **خطای معمولی** ← `budget.clear_quota()`، `mark_failed(str(exc))` دائمی، پیام `{key}: failed - {exc}`.
     - **پاسخ موفق:** `apply_result` در try؛ اگر KeyError/TypeError/ValueError ← `clear_quota`، `mark_failed("unusable reply: ...")` دائمی، failures، پیام `{key}: unusable reply` (پاسخ بی‌استفاده = خطای واقعی واحد).
     - **چک‌پوینت (۲۹۴–۲۹۸):** `clear_quota`؛ `mark_done`؛ `data["progress"]["calls_used"] = budget.total`؛ `save_blueprint(data, path)`؛ `done += 1` — **هر واحد بلافاصله به دیسک**؛ «یک interrupt حداکثر یک واحد هزینه دارد» (docstring ۱۷۷–۱۷۸).
  7. **پس از حلقه (۳۰۰–۳۱۶):** اگر stalled ← پیام «N more unit(s) left untouched - waiting on the quota, not retried»؛ اگر failures ← ثبت `calls_used` و save حتی بدون موفقیتی («counters تلاش ماندگار شوند تا run بعدی units ناامید را کورکورانه retry نکند»، ۳۰۴–۳۰۸)؛ اگر stop ← پیام `stopped by request - done/N pending done, rerun to finish the rest`؛ اگر label ← پیام `{label}: {done}/{len(pending)}`؛ بازگشت done.
- **عوارض جانبی/IO:** نوشتن مکرر فایل blueprint؛ تغییر Budget (take/refund/hit_quota/clear_quota)؛ لجر progress.completed/failed؛ مصرف API از طریق worker (کال‌های ask_json در build_*های پاس‌شده).

## ۶) پوشش ترتیبی فایل

| خطوط | چی هست | چرا |
|---|---|---|
| ۱–۱۱ | docstring نقش + قاعدهٔ لایه‌بندی import | قرارداد معماری T7.1 |
| ۱۳–۲۵ | importهای stdlib و store | وابستگی‌ها |
| ۲۹–۳۱ | `MAX_WORKERS=3` از env | عرض استخر محافظه‌کار |
| ۳۵–۴۳ | `BudgetSkipped` | معناشناسی skip بدون مصرف |
| ۴۷–۷۸ | هلپرهای کوچک `_clean/_as_list/_str_list/_IDENT/_ident` | بهداشت دادهٔ پاسخ مدل |
| ۸۲–۱۴۸ | بلاک‌های پرامپت: context/architecture/roster کلاس/enum/متد/notes + `_TYPE_RULE` | kit مشترک پرامپت مراحل |
| ۱۵۲–۱۸۵ | سرآغاز بخش Unit driver + امضای `_run_units` + docstring همزمانی و توقف | قرارداد تک‌نویسنده |
| ۱۸۶–۱۹۹ | پیش‌پالایش done/exhausted/pending | کارِ تکراری صفر |
| ۲۰۱–۲۱۶ | شمارنده‌ها + `guarded` | دیوار و توقف قطعی |
| ۲۲۱–۲۳۶ | submit با شارژ + کنسل/refund پس از stop | بودجه در submit-time |
| ۲۳۸–۲۹۸ | حلقهٔ completion: چهار مسیر خطا + apply + چک‌پوینت | قلب تحمل خطا |
| ۳۰۰–۳۱۶ | گزارش‌های پایان + persist فیل + بازگشت done | شفافیت برای caller |

## ۷) بازبینی سخت‌گیرانه

- **تورفتگی ناهم‌تراز docstring (خط ۱۸۰–۱۸۴):** بلوک `should_stop…` یک کاراکتر از چپ خارج از قالب است — صرفاً استایل؛ خطر ندارد.
- **گیت `attempts_on >= MAX_UNIT_ATTEMPTS` فقط وقتی `retry_failed` نیست (خط ۱۹۰):** با `retry_failed=True` واحدهای مأیوس retry می‌شوند اما شمارندهٔ آن‌ها پاک نمی‌شود — چه کسی `clear_attempts` را صدا می‌زند؟ در store است و blueprint_engine از طریق فلگ CLI/وب؛ اگر مسیر تمیزکردن نباشد، واحدهای مأیوس با retry_failed موفق شده و mark_done شمارنده را می‌پوشاند — پس سالم است؛ فقط خواننده باید بداند منطق پاک‌سازی در store است، نه اینجا.
- **شرط apply بدون guard ریسک partial-write (خط ۲۸۴–۲۹۲):** اگر `apply_result` نیمه‌راه تغییر در `data` بگذارد و بعد exception بدهد، لجر با state نیمه‌اعمال‌شده save می‌شود (چون بلافاصله save نمی‌کنیم — mark_failed روی data می‌نویسد و بعداً save). قبول این‌جا: تغییرات apply روی آرایه‌های جدید انجام می‌شود در stages؛ با این حال مسیر «نیمه‌اعمال» مستند نیست — ریسک نظری همگرایی، نه مشاهده‌شده.
- **`stopped()` سه‌بار در هر دور (خط ۲۱۴، ۲۲۴، ۲۴۱):** poll مکرر باید ارزان باشد؛ اگر should_stop تماس وب سنگین بدهد گلوگاه می‌شود — در session فقط چک فلگ است، پس فعلاً بی‌خطر.
- **ستون `stalled` هر دو شاخهٔ BudgetSkipped و quota-error-walled را می‌شمارد (خط ۲۶۱، ۲۷۱):** درسته اما تفکیک «skip بدون کال» و «رد پس از retry» فقط در لجر (transient) مانده — گزارش CLI با خواندن لجر آن را تفکیک می‌کند.
- **حلقهٔ as_completed روی dict futures (خط ۲۳۸):** ترتیب کامل‌شدن مستقل از ترتیب submit؛ چون apply تک‌نویسنده است درست؛ اما اگر دو واحد به یک key برخورند (تکرار key در units) mark_done دوباره بی‌سروصدا می‌شود — پیش‌شرط: کلیدها یکتا (سازنده‌ها در blueprint_engine تضمین‌شان می‌کنند).
- **کد مرده/TODO/ریسک امنیتی:** یافت نشد.

## ۸) اتصال‌ها

**چه کسی این را می‌خواند/صدا می‌زند (Grep):**
- `src/lazarus/engine/blueprint_engine.py` خط ۷۷–۸۰: `_run_units` را در سطح facade re-export و در `build_blueprint` برای ۷ مرحلهٔ batch صدا می‌زند؛ بقیهٔ نمادها surface contract.
- `src/lazarus/engine/blueprint_stages.py`: docstring blueprint_units خط ۱۰ ادعا می‌کند stage builders این ماژول را import می‌کنند (کیت پرامپت مشترک).
- تست‌ها: `tests/test_blueprint_split.py` و `tests/test_shared_tools.py` سطح نمادهای facade را قفل می‌کنند؛ `tests/test_budget_gates.py` رفتار Budget/wall/refund در `_run_units` را می‌راند؛ `tests/test_stop_signal.py` توقف وسط wave را.

**این چه چیزی را می‌خواند/صدا می‌زند:** `.blueprint_store` (Budget/is_done/attempts_on/mark_done/mark_failed/save_blueprint/classes_of/MAX_UNIT_ATTEMPTS/_is_quota_error)، `.lib` (AIError)، `.proposal_engine` (`_Stopped`، `normalize_text`)؛ فایل چک‌پوینت blueprint از طریق `save_blueprint`؛ استخر نخ با `LAZARUS_BP_WORKERS`.

---

## به‌روزرسانی STATE — PB-01: پنجرهٔ submission محدود (2026-10-16)

> نویسنده: عامل STATE · PR: agent/state/pb01-stop-propagation

حلقهٔ اجرای `_run_units` از «submit کل صف، سپس as_completed» به «پنجرهٔ لغزان به پهنای MAX_WORKERS» بازنویسی شد (wait FIRST_COMPLETED + drain پس از هر تکمیل). قراردادهای قبلی حفظ شد: شارژ در submit، refund برای _Stopped/BudgetSkipped/آینده‌های cancel‌شده، checkpoint بلافاصله پس از هر unit، دیوار quota و سقف تلاش. تفاوت رفتاری: unitهای پشت پنجره دیگر submit نمی‌شوند تا stop فرصت دیدن آن‌ها را داشته باشد (قبلاً همه submit می‌شدند و فقط گارد worker جلوی کارشان را می‌گرفت).
