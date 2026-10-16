# مستند کامل فایل `src/lazarus/engine/blueprint_store.py`

> تولیدشده در بازبینی عمیق ۴-عاملی LAZARUS · commit 00c699e · tag v5.13.3 · 2026-10-16

## ۱) شناسنامه

| ویژگی | مقدار |
|---|---|
| مسیر | `src/lazarus/engine/blueprint_store.py` |
| تعداد خطوط واقعی | ۳۶۰ (`wc -l`؛ حجم ۱۲٬۳۷۸ بایت) |
| نوع فایل | Python ماژول (فقط stdlib + دو import درون‌پکیجی؛ هیچ وابستگی شبکه‌ای/AI) |
| جایگاه در پکیج | یکی از ۴ زیرماژولِ حاصل از تجزیهٔ T7.1 (PR #55): `blueprint_store` / `blueprint_units` / `blueprint_stages` / `blueprint_validate` + فاساد `blueprint_engine.py`؛ مطابق سند ناحیهٔ ۲ بلوک‌های B1 (ذخیره‌سازی+چک‌پوینت) و B2 (کمک‌دامنه + آدرس‌دهی واحد) را در خود دارد |
| نقش یک‌خطی | لجر چک‌پوینت بلوپرینت (blank/load/save/mark_*) + کلاس Budget شمارش کال‌ها با دیوار سهمیه + پرس‌وجوهای فقط‌خواندنی روی بلوپرینت parse‌شده و آدرس‌دهی «واحد» (unit) برای هر آیتم |

Docstring ماژول (خطوط ۱–۸) قرارداد را صریح می‌کند: «Stateless of the model: nothing here talks to the API. Everything above this layer (units, stages, validate) imports from here; this module imports from nobody in the blueprint package.» — یعنی این فایل **پایین‌ترین لایهٔ** زیرسیستم blueprint است و جهت وابستگی فقط رو به بالا.

## ۲) جایگاه در معماری

این ماژول پایهٔ هرم blueprint است: بعد از تأیید Proposal، موتور `blueprint_engine` (فاساد) با `blank_blueprint()` یا `load_blueprint()` طرح را به‌دست می‌آورد، unitها و stageها روی همین دیکشنری کار می‌کنند و هر پیشرفت با `mark_done`/`mark_failed`/`save_blueprint` اتمی روی دیسک چک‌پوینت می‌شود تا resume بدون از‌دست‌رفتن کارِ پرداخت‌شده ممکن باشد. کلاس `Budget` سقف کال‌های یک run را اعمال می‌کند و با `spent_before=calls_used` هزینهٔ عمر بلوپرینت را به‌کاربر نمایش می‌دهد؛ `QUOTA_WALL` و `MAX_UNIT_ATTEMPTS` دو گیت توقف «بیهوده‌نکردن سهمیه» را تعریف می‌کنند (T3.1/T3.2). توابع `unit_for_*` نگاشت «کلاس/جدول/یوزکیس → شناسهٔ واحد اجرایی» (`class:X`، `methods:X:i`، `tables:i`، `usecases:i`) را مالکیت می‌کنند که `blueprint_validate` برای گزارش و `blueprint_stages` برای رسترِ اجرا به آن نیاز دارد. صداکنندگان اصلی: `blueprint_engine` (re-export سطح قرارداد)، `blueprint_units` (رانندهٔ واحد)، `blueprint_stages` (کوئری کلاس‌ها)، `blueprint_validate` (چک‌ها + repair)، و از بیرونِ زیرسیستم `session.py`، `compiler_engine/runner` و `proposal_runner` همه از طریق فاساد `blueprint_engine` مصرف می‌کنند. این فایل هیچ‌کس را در پکیج blueprint صدا نمی‌زند و فقط به `paths` و `lib.atomic_write` تکیه دارد — همین آن را به تنها نقطهٔ «حقیقتِ وضعیت» Blueprint تبدیل کرده است.

## ۳) وابستگی‌ها

| واردشده | از کجا | دقیقاً برای چه |
|---|---|---|
| `annotations` (from `__future__`) | stdlib، خط ۱۰ | فعال‌سازی ارزیابی دیرهنگام annotationها تا امضاهای `dict[str, str]` / `list[list[dict]]` روی پایتون‌های قدیمی‌تر مجاز بماند |
| `json` | stdlib، خط ۱۲ | `json.load` خواندن بلوپرینت و قالب خالی (۷۲، ۸۱)؛ `json.dumps(indent=2, ensure_ascii=False)` نوشتن (۱۱۲) |
| `os` | stdlib، خط ۱۳ | فقط خواندن ۵ متغیر محیطی `LAZARUS_BP_*` در خطوط ۲۷، ۲۹، ۳۱، ۳۷، ۴۴ |
| `threading` | stdlib، خط ۱۴ | `threading.Lock` برایthread-safety متدهای `Budget` (۲۲۶، ۲۳۴، ۲۵۰، ۲۵۵، ۲۶۰) |
| `time` | stdlib، خط ۱۵ | `time.strftime("%Y-%m-%d %H:%M:%S")` برای مهرِ `updated_at` در `save_blueprint` (۱۱۱) |
| `paths` (ماژول، not from-import) | `.paths` (همان پکیج)، خط ۱۷ | `paths.artifact("blueprint.json")` → `BLUEPRINT_PATH` (۲۲) و `paths.template("blueprint_blank.json")` → `BLANK_PATH` (۲۴) — بستن مسیرها در import-time |
| `atomic_write` | `.lib`، خط ۱۸ | نوشتن اتمی چک‌پوینت (tempfile + `os.replace`) در `save_blueprint` (۱۱۲) |

هیچ import درون تابع وجود ندارد؛ کل فایل ۷ import بالا را دارد. import هرگز از هیچ ماژولِ دیگرِ زیرسیستم blueprint انجام نمی‌شود (قرارداد docstring خط ۶–۷ و واقعیت کد).

## ۴) ثابت‌ها و متغیرهای سطح ماژول

| نام | نوع | مقدار/پیش‌فرض | نقش و اثر |
|---|---|---|---|
| `BLUEPRINT_PATH` | `str` | `paths.artifact("blueprint.json")` (خط ۲۲) | مسیر پیش‌فرض چک‌پوینت؛ مقدار پیش‌فرضِ پارامتر `path` در `load_blueprint`/`save_blueprint` و همچنین re-exportشده به فاساد (مصرف `compiler_runner.py:43`) |
| `BLANK_PATH` | `str` | `paths.template("blueprint_blank.json")` (خط ۲۴) | مسیر قالب اسکیمای خالی `engine/json/blueprint_blank.json`؛ تنها نقطهٔ اتصال آن فایل به کد (خوانده‌شده در `blank_blueprint`) |
| `METHOD_BATCH` | `int` | `int(env LAZARUS_BP_METHOD_BATCH)` پیش‌فرض **۵** (خط ۲۷) | اندازهٔ رستر متدها در `_method_batches` → واحدهای `methods:{class_id}:{index}` |
| `TABLE_BATCH` | `int` | `int(env LAZARUS_BP_TABLE_BATCH)` پیش‌فرض **۴** (خط ۲۹) | اندازهٔ رستر کلاس‌های entity در `_table_batches` → واحدهای `tables:{index}` |
| `USECASE_BATCH` | `int` | `int(env LAZARUS_BP_USECASE_BATCH)` پیش‌فرض **۳** (خط ۳۱) | اندازهٔ رستر capabilityها در `_usecase_batches` → واحدهای `usecases:{index}` |
| `MAX_UNIT_ATTEMPTS` | `int` | `int(env LAZARUS_BP_UNIT_ATTEMPTS)` پیش‌فرض **۲** (خط ۳۷) | سقف تلاش یک واحد؛ کامنت ۳۴–۳۶: بعد از این تعداد «دیگر rate limit نیست، پرامپت است که مدل نمی‌تواند جواب دهد» → unit تا `--retry-failed` صریح رها می‌شود. گیت‌های `_run_units` (units:190) و stageهای تک‌واحدی (engine:251/290) و توابع `exhausted_units`/`clear_attempts` |
| `QUOTA_WALL` | `int` | `int(env LAZARUS_BP_QUOTA_WALL)` پیش‌فرض **۳** (خط ۴۴) | آستانهٔ دیوار سهمیه: کامنت ۴۰–۴۳ — وقتی این‌many واحد پشت‌سرهم رد شدند «هر کال بعدی هدرِ قطعی پنج retry است» → run متوقف تا فردا. مصرف در `Budget.walled` (۲۶۶) و تست‌ها (`test_blueprint_split.py:124`, `test_budget_gates.py:63`) |
| `_QUOTA_MARKS` | `tuple[str, ...]` | `("429", "rate limit", "ratelimit", "usagelimit", "quota", "too many requests")` (خطوط ۴۷–۴۸) | زیررشته‌های نشانهٔ خطای سهمیه؛ مصرف در `_is_quota_error` با `str(exc).lower()` |

متغیر عمومیِ تغییرپذیر سطح ماژول وجود ندارد؛ همهٔ state در دیکشنری data (لجر) و نمونه‌های `Budget` زندگی می‌کند.

## ۵) کلاس‌ها و توابع

### `_is_quota_error(exc: object) -> bool` — خطوط ۵۲–۶۲
- **ورودی:** هر شیء exception (به‌صورت `str(exc).lower()`).
- **خروجی:** `True` اگر هر یک از `_QUOTA_MARKS` زیررشتهٔ متن باشد.
- **منطق:** ۱) `text = str(exc).lower()` (۶۱)؛ ۲) `any(mark in text for mark in _QUOTA_MARKS)` (۶۲).
- **منطق دامنه (docstring ۵۳–۶۰):** تفکیک «API سرویس نکرد» از «پرامپت بی‌جواب»؛ پاسخ بد باید در شمارش واحد بنشیند، 429 هیچ‌چیز دربارهٔ واحد نمی‌گوید و شمردنش کارِ سالم را از بین می‌برد.
- **عوارض جانبی:** ندارد. (کال‌کننده‌ها: `load_blueprint` برای شفای چک‌پوینت‌های قدیمی در ۱۰۳؛ `blueprint_units.py:269-288`؛ `blueprint_engine.py:267/305`.)

### `blank_blueprint() -> dict` — خطوط ۷۱–۷۳
- **ورودی/خروجی:** ندارد / دیکشنری تازهٔ `json.load(BLANK_PATH)`.
- **منطق:** `open(BLANK_PATH, encoding="utf-8")` + `json.load`.
- **عوارض IO:** هر بار فایل قالب را از دیسک می‌خواند (بدون کش). اگر فایل نبود یا JSON خراب بود استثنا می‌دهد (برخلاف `load_blueprint` که catch دارد).

### `load_blueprint(path: str = BLUEPRINT_PATH) -> dict` — خطوط ۷۷–۱۰۶
- **ورودی:** مسیر چک‌پوینت (پیش‌فرض `BLUEPRINT_PATH`).
- **خروجی:** دیکشنری بلوپرینت که همیشه کلید `progress` و زیرکلیدهای `completed`/`failed`/`calls_used` دارد.
- **منطق گام‌به‌گام:**
  1. ۷۹–۸۳: تلاش برای `json.load(path)`؛ در `FileNotFoundError`/`json.JSONDecodeError`/`OSError` → `blank_blueprint()` (fallback).
  2. ۸۵–۸۶: اگر data دیکشنری نبود یا `"progress" not in data` → `blank_blueprint()`.
  3. ۸۸–۹۱: مهاجرت اسکما: برای هر `key,value` از قالب، `data.setdefault(key, value)` («چک‌پوینت قدیمی هم لود شود»).
  4. ۹۲–۹۵: تضمین زیرساختار progress: `setdefault("completed", [])`، `setdefault("failed", {})`، `setdefault("calls_used", 0)`.
  5. ۹۷–۱۰۵: شفای چک‌پوینت‌های کد قدیمی — رکوردهای `failed` که `transient` ندارند ولی reasonشان `_is_quota_error` است به `transient=True` و `attempts=0` بازطبقه‌بندی می‌شوند (کامنت: «سهمیهٔ free-tier لحظه‌ای پاک نمی‌شود، فردا پاک می‌شود»).
- **raises:** فقط اگر `blank_blueprint()` خودش شکست بخورد (فایل قالب غایب/خراب).
- **عوارض جانبی:** رکوردهای failed داخل data را درجا تغییر می‌دهد (بدون ذخیرهٔ خودکار).

### `save_blueprint(data: dict, path: str = BLUEPRINT_PATH) -> None` — خطوط ۱۱۰–۱۱۲
- **ورودی:** لجر + مسیر.
- **منطق:** ۱) `data["progress"]["updated_at"] = time.strftime(...)` (۱۱۱)؛ ۲) `atomic_write(path, json.dumps(data, indent=2, ensure_ascii=False))` (۱۱۲).
- **عوارض:** دیکشنری ورودی را mutate می‌کند؛ دیسک می‌نویسد (اتمیک: mkstemp + `os.replace` در `lib.py:578-592`). `KeyError` اگر `progress` نباشد (برخلاف load، دفاعی نیست).

### `is_done(data: dict, unit: str) -> bool` — خطوط ۱۱۶–۱۱۷
- `unit in data["progress"]["completed"]` — پرس‌وجوی خالص؛ `KeyError` روی لجرِ بدون progress.

### `mark_done(data: dict, unit: str) -> None` — خطوط ۱۲۱–۱۲۴
- ۱۲۲–۱۲۳: append به `completed` فقط اگر از قبل نبود (check-then-act)؛ ۱۲۴: `failed.pop(unit, None)` — موفقیت رکورد شکست را پاک می‌کند.

### `mark_failed(data: dict, unit: str, reason: str, *, transient: bool = False) -> None` — خطوط ۱۲۸–۱۴۴
- **docstring ۱۲۹–۱۳۵:** `transient` یعنی «API رد کرد نه اینکه پرامپت بی‌جواب باشد» → شمارندهٔ تلاش عمداً دست‌نخورده می‌ماند تا واحد در run بعدی کامل retry شود.
- **منطق:** ۱۳۶–۱۳۸: رکورد قبلی را بگیر (اگر dict نبود → `{}`)؛ ۱۳۹: `attempts = int(record.get("attempts", 0))`؛ ۱۴۰–۱۴۴: رکورد تازه با `reason=str(reason)[:200]` (برش ۲۰۰ نویسه)، `attempts` (همان قبلی اگر transient، وگرنه +۱)، `transient=bool(transient)`.
- **اثر:** شمارش تلاش فقط برای خطاهای دائمی؛ خطای سهمیه «نوشته» می‌شود ولی واحد را از دور خارج نمی‌کند (T3.2).

### `attempts_on(data: dict, unit: str) -> int` — خطوط ۱۴۸–۱۵۰
- `int(record.get("attempts", 0))` اگر رکورد dict باشد، وگرنه `0` — خوانش دفاعی گیت‌ها.

### `forget(data: dict, unit: str) -> None` — خطوط ۱۵۴–۱۵۷
- حذف unit از `completed` («Drops a unit from the completed set so it will be rebuilt») — نیمهٔ اول جفتِ repair: `blueprint_validate.py:457` پس از `_fix` واحد را forget می‌کند تا `_run_units` آن را بازسازد.

### `exhausted_units(data: dict) -> dict[str, str]` — خطوط ۱۶۱–۱۷۷
- **خروجی:** `{unit: reason}` برای واحدهای `failed` که `attempts >= MAX_UNIT_ATTEMPTS`.
- **منطق:** ۱۷۲–۱۷۶: iterate روی `(data["progress"].get("failed") or {})`؛ رکورد غیر-dict → رد؛ `int(record.get("attempts",0)) >= MAX_UNIT_ATTEMPTS` → `out[unit] = str(reason or "unknown")`.
- **docstring ۱۶۲–۱۷۰:** تفاوت «remaining» و «قابل‌ادامه» را افشا می‌کند — probe تاریخی: «a caller ... saw "1 unit remains", resumed, and got "1 unit remains" again with no call made». مصرف‌کنندهٔ اصلی: `session.py:773` (پیام «keeps failing» به کاربر وب) و `test_session.py:825`، `test_budget_gates.py:132/156`.

### `clear_attempts(data: dict) -> int` — خطوط ۱۸۱–۱۹۶
- **خروجی:** تعداد واحدهای پاک‌شده.
- **منطق:** ۱۹۰–۱۹۶: iterate روی `list(...)` (نسخهٔ کپی برای mutation-در-حین-پیمایش)؛ هر رکورد dict با `attempts >= MAX_UNIT_ATTEMPTS` → `record["attempts"] = 0` و `cleared += 1`.
- **docstring ۱۸۲–۱۸۸:** معادل برنامه‌نویسی‌شدهٔ `--retry-failed`؛ «وب‌سشن با آن پاسخ دوبارهٔ کاربر به همان کلمه یعنی "سخت‌تر تلاش کن" نه replay بی‌اثر». مصرف: `session.py:669-673`، `test_session.py:829-834`.

### `class Budget` — خطوط ۲۰۵–۲۷۰

کلاس سقف‌گذارِ کال‌های مدلِ یک run. docstring (۲۰۶–۲۱۸): «When the cap is reached the run stops cleanly rather than erroring: the checkpoint on disk stays valid and the next run picks up where this one left off... `spent` counts this run only, `total` adds what earlier runs already spent, which is the number worth writing to the checkpoint.»

| صفت | نوع | مقداردهی | نقش |
|---|---|---|---|
| `max_calls` | `int \| None` | `__init__` (۲۲۱) | `None` = بی‌سقف (منطق quick از سقف پیش‌فرض خودش می‌سازد) |
| `spent` | `int` | ۰ (۲۲۲) | کال‌های شارژشدهٔ **این run** (`take` +۱، `refund` −۱) |
| `spent_before` | `int` | `max(0, int(spent_before))` (۲۲۳) | `calls_used` چک‌پوینتِ قبلی؛ پایهٔ `total` |
| `blocked` | `int` | ۰ (۲۲۴) | تعداد `take`های ردشده؛ مبنای `exhausted` |
| `quota_hits` | `int` | ۰ (۲۲۵) | شمارش رد ۴29 پیاپی؛ مبنای `walled` |
| `_lock` | `threading.Lock` | ۲۲۶ | محافظ همهٔ mutationها (take/refund/hit_quota/clear_quota) |

متدها:

- **`__init__(self, max_calls: int | None = None, spent_before: int = 0)` — ۲۲۰–۲۲۶.** مقداردهی جدول بالا؛ نکته: `spent_before` منفی به ۰ clamp می‌شود.
- **`total -> int` (property) — ۲۲۸–۲۳۱.** `spent_before + spent` — «هزینهٔ عمر بلوپرینت»؛ در `blueprint_engine` به `progress.calls_used` نوشته می‌شود و در `show_report`/`blueprint_report` نمایش.
- **`take() -> bool` — ۲۳۳–۲۳۹.** زیر قفل: اگر سقف هست و `spent >= max_calls` → `blocked += 1; return False`؛ وگرنه `spent += 1; return True`. **شارژ هنگام submit** (نه هنگام رسیدن پاسخ) — ریشهٔ باگ تاریخی T3.1 که probe آن «۶ کال واقعی، ۲۰ شارژ» بود و با `refund` جبران شد.
- **`refund(calls: int = 1) -> None` — ۲۴۱–۲۵۱.** زیر قفل: `spent = max(0, spent - max(0, int(calls)))`. docstring ۲۴۲–۲۴۹: شارژ در submit رخ می‌دهد، پس واحدِ skip‌شده توسط دیوار باید برگردد («a skipped unit is not work the build paid for. Probe: 6 real calls billed as 20»). کال‌کننده‌ها: `blueprint_units.py:236/246/254/260`.
- **`hit_quota() -> None` — ۲۵۳–۲۵۶.** زیر قفل: `quota_hits += 1` — «یک کال که API صریحاً رد کرد».
- **`clear_quota() -> None` — ۲۵۸–۲۶۱.** زیر قفل: `quota_hits = 0` — «یک کال گذشت، پس ردّهای قبلی بلاپ بودند».
- **`walled -> bool` (property) — ۲۶۳–۲۶۶.** `quota_hits >= QUOTA_WALL` — «API هر کال را رد می‌کند؛ خرج بیشتر بی‌فایده است».
- **`exhausted -> bool` (property) — ۲۶۸–۲۷۰.** `blocked > 0` — یک take ردشده کافی است تا کل run «exhausted» اعلام شود.

### `_batches(items: list, size: int) -> list[list]` — خطوط ۲۷۴–۲۷۷
- `size = max(1, size)`؛ برش‌های `[items[i:i+size] for i in range(0, len(items), size)]`.
- docstring: «Deterministic batching - repair relies on reproducing the same split» — قطعیت رستر پیش‌نیاز بازتولیدِ همان unit-keyها در repair/resume است.

### `classes_of(data: dict) -> list[dict]` — خطوط ۲۸۱–۲۸۲
- `data.get("classes") or []` — رسترو کلاس‌ها با تحمل `None`/غایب.

### `class_by_id(data: dict, class_id: str) -> dict | None` — خطوط ۲۸۶–۲۹۰
- جستجوی خطی اولین کلاس با `entry.get("id") == class_id`؛ `None` اگر نباشد.

### `entity_classes(data: dict) -> list[dict]` — خطوط ۲۹۴–۲۹۵
- `[c for c in classes_of(data) if c.get("stereotype") == "entity"]` — فقط کلاس‌های entity (پایهٔ جداول data_model و رستر جدول‌ها).

### `all_method_ids(data: dict) -> set[str]` — خطوط ۲۹۹–۳۰۶
- برای هر کلاس و هر متدِ `name`-دار: `out.add(f'{entry["id"]}.{name}')` — مجموعهٔ `Class.method`؛ مصرف `blueprint_validate.py:112/244` برای کشف متد بی‌مالک/تکراری. توجه: ایندکس مستقیم `entry["id"]` (۳۰۵) برخلاف `.get` در بقیهٔ فایل.

### `_method_batches(entry: dict) -> list[list[dict]]` — خطوط ۳۱۰–۳۱۱
- `_batches(entry.get("methods") or [], METHOD_BATCH)` — رستر متدهای یک کلاس.

### `_table_batches(data: dict) -> list[list[dict]]` — خطوط ۳۱۵–۳۱۶
- `_batches(entity_classes(data), TABLE_BATCH)` — رستر کلاس‌های entity (جداول از طریق `maps_to_class` به این رستر نگاشت می‌شوند).

### `_usecase_batches(data: dict) -> list[list[dict]]` — خطوط ۳۲۰–۳۲۲
- `caps = (data.get("design_context") or {}).get("capabilities") or []`؛ `_batches(caps, USECASE_BATCH)` — رستر capabilityها (یوزکیس‌ها به capability والدشان نگاشت می‌شوند).

### `unit_for_method(data: dict, class_id: str, method_name: str) -> str` — خطوط ۳۲۶–۳۳۲
- ۳۲۷: `entry = class_by_id(data, class_id)`؛ ۳۲۹–۳۳۱: اگر پیدا شد، رستر متدهای کلاس را می‌پیماید و اولین batch شامل `m.get("name") == method_name` → `f"methods:{class_id}:{index}"`؛ ۳۳۲: fallback `f"class:{class_id}"` (متد گم‌شده به unit سطح کلاس می‌چسبد).

### `unit_for_table(data: dict, table_name: str) -> str` — خطوط ۳۳۶–۳۴۶
- ۳۳۷–۳۴۱: در `data["data_model"]["tables"]` دنبال جدولِ هم‌نام → `owner = table.get("maps_to_class")`؛ ۳۴۲–۳۴۵: اگر owner بود، اولین رسترِ entity شامل `entry["id"] == owner` → `f"tables:{index}"`؛ ۳۴۶: fallback همیشه `"tables:0"`.

### `unit_for_usecase(data: dict, use_case_id: str) -> str` — خطوط ۳۵۰–۳۶۰
- ۳۵۱–۳۵۵: در `data["use_cases"]` دنبال یوزکیسِ هم‌id → `capability = use_case.get("capability")`؛ ۳۵۶–۳۵۹: اولین رستر capability شامل `c.get("id") == capability` → `f"usecases:{index}"`؛ ۳۶۰: fallback همیشه `"usecases:0"`.

## ۶) پوشش ترتیبی فایل

| خطوط | چه چیزی هست | چرا لازم است |
|---|---|---|
| ۱–۸ | Docstring ماژول | اعلام قرارداد «بدون API، بدون import از هم‌بسته» — مرز معماری T7.1 |
| ۹–۱۰ | خط خالی + `from __future__ import annotations` | سازگاری syntax annotationهای مدرن |
| ۱۲–۱۵ | importهای stdlib: `json`، `os`، `threading`، `time` | چهار ابزار پایه: پارس/سریال، env، قفل، مهر زمانی |
| ۱۷–۱۸ | `from . import paths`؛ `from .lib import atomic_write` | تنها وابستگی‌های درون‌پکیجی: مسیرها + نوشتن اتمی |
| ۲۰–۲۴ | `BLUEPRINT_PATH` و `BLANK_PATH` | بستن مسیر چک‌پوینت و قالب در import-time (الگوی مشترک stage-engineها) |
| ۲۶–۳۱ | `METHOD_BATCH`/`TABLE_BATCH`/`USECASE_BATCH` | تنظیم‌پذیری رسترها از env؛ پایهٔ deterministic batching |
| ۳۳–۳۷ | `MAX_UNIT_ATTEMPTS` + کامنت | گیت «پرامپت بی‌جواب را رها کن» — جلوگیری از سوختن سهمیه در هر resume |
| ۳۹–۴۴ | `QUOTA_WALL` + کامنت | گیت «دیوار سهمیه» — توقف run به‌جای جمع‌کردن 429های یکسان |
| ۴۶–۴۸ | `_QUOTA_MARKS` | واژگان تشخیص خطای سهمیه |
| ۵۰–۶۲ | `_is_quota_error` | دسته‌بندی شکست: transient (سهمیه) در برابر دائمی (پرامپت) |
| ۶۴–۶۸ | هدر بخش «Storage and checkpointing» | سمنتیک بخش‌بندی فایل |
| ۷۱–۷۳ | `blank_blueprint` | منبع اسکیمای خالی از `json/blueprint_blank.json` |
| ۷۵–۱۰۶ | `load_blueprint` | لود مقاوم + مهاجرت اسکیما + شفای رکوردهای 429 قدیمی — ستون فقرات resume |
| ۱۰۸–۱۱۲ | `save_blueprint` | مهر `updated_at` + نوشتن اتمی — چک‌پوینت همیشه معتبر |
| ۱۱۴–۱۲۴ | `is_done` + `mark_done` | پرس‌وجوی اتمام + ثبت موفقیت با پاک‌کردن رکورد شکست |
| ۱۲۶–۱۴۴ | `mark_failed` | ثبت علت شکست با سیاست شمارش تلاش (دائمی +۱، transient دست‌نخورده) |
| ۱۴۶–۱۵۰ | `attempts_on` | خوانش دفاعی شمارنده برای گیت‌ها |
| ۱۵۲–۱۵۷ | `forget` | برداشتن unit از completed برای بازسازی (نیمهٔ repair) |
| ۱۵۹–۱۷۷ | `exhausted_units` | افشای واحدهای «نوشته‌شده» با علت — حل ابهام «۱ واحد مانده» بی‌پاسخ |
| ۱۷۹–۱۹۶ | `clear_attempts` | بازکردن واحدهای نوشته‌شده (معادل `--retry-failed` برای وب) |
| ۱۹۸–۲۰۲ | هدر بخش «Budget» | سمنتیک بخش‌بندی |
| ۲۰۴–۲۲۶ | کلاس `Budget` + docstring + `__init__` | قرارداد «سقف، توقف تمیز، نه خطا» + صفات پنج‌گانه + قفل |
| ۲۲۸–۲۳۹ | `total` + `take` | عددِ گزارش‌پذیر عمر + شارژ اتمی هنگام submit |
| ۲۴۱–۲۶۱ | `refund` + `hit_quota` + `clear_quota` | جبران شارژ کال نارسیده (فیکس T3.1/probe 6-of-20) + شمارش/ریست ردّ 429 |
| ۲۶۳–۲۷۰ | `walled` + `exhausted` | دو گیت خروج از حلقه: دیوار سهمیه، سقف بودجه |
| ۲۷۲–۲۷۷ | `_batches` | برش قطعی — پیش‌نیاز بازتولید split در repair |
| ۲۷۹–۲۹۵ | `classes_of`، `class_by_id`، `entity_classes` | سه پرس‌وجوی پایهٔ کلاس‌ها برای stages/validate |
| ۲۹۷–۳۲۲ | `all_method_ids` + سه `_*_batches` | شمارش `Class.method` + سه رستر پارامتری (متد/جدول/یوزکیس) |
| ۳۲۴–۳۶۰ | `unit_for_method` / `unit_for_table` / `unit_for_usecase` | نگاشت آیتم → کلید واحد اجرایی با fallbackهای `class:X` / `tables:0` / `usecases:0` |

پوشش ۱ تا ۳۶۰ بدون شکاف.

## ۷) بازبینی سخت‌گیرانه

1. **خطوط ۲۲ و ۲۴ — بستن مسیر در import-time:** `BLUEPRINT_PATH`/`BLANK_PATH` هنگام import ماژول از `paths` گرفته می‌شوند؛ اگر پس از آن `paths.set_workspace` صدا شود (الگوی `modules/projects.py:152` → `activate()`), مقدار پیش‌فرض پارامتر `path` در `load_blueprint`/`save_blueprint` منجمد و **کهنه** می‌ماند. مسیر اصلی وب از این خطر عبور می‌کند چون session مسیر صریح می‌دهد (`session.py:812`، `blueprint_engine.py:261`)، اما `proposal_runner.py:411` (`existing = load_blueprint()`) به پیش‌فرض وابسته است.
2. **خطوط ۲۷–۴۴ — کرش import-time روی env بد:** `int(os.environ.get(...))` بدون try؛ مقدار غیرعددی در هر یک از ۵ متغیر `LAZARUS_BP_*` → `ValueError` هنگام import و مرگ کامل فرایند قبل از هر پیام خطای معنادار.
3. **خطوط ۵۲–۶۲ — تطبیق زیررشته‌ای `_QUOTA_MARKS`:** `str(exc)` می‌تواند متنِ پرامپت/پاسخ مدل را هم حمل کند (AIError محتوای reply را ضمیمه می‌کند). وب‌سایتی دربارهٔ «HTTP status codes» یا متنی حاوی "429"/"quota" در پاسخِ parse‌نشدنی → دسته‌بندی اشتباه به transient → `attempts` هرگز بالا نمی‌رود (۱۴۲) و واحد تا بی‌نهایت retry می‌شود؛ تنها مهار، دیوار `QUOTA_WALL` است که خودش را با `clear_quota` (units:278/287/294) بازنشانی می‌کند.
4. **خطوط ۱۰۰–۱۰۴ — رکورد خرابِ غیر-dict در `failed` جاودانه است:** loop شفا فقط dictها را می‌بیند (`continue` روی غیر-dict)؛ چنین رکوردی نه شفا می‌یابد نه توسط `exhausted_units`/`attempts_on` دیده می‌شود (۰ attempts) — در لجر می‌ماند و در هر save بازنویسی می‌شود.
5. **خط ۱۱۱ — `save_blueprint` دفاعی نیست:** برخلاف `load_blueprint`، دسترسی `data["progress"]["updated_at"]` بدون هیچ گاردی؛ لجرِ ناقص (مثلاً خروجی `data` ساختگی در تست یا فایل دست‌ساز بدون progress که به save رد شود) → `KeyError` + از دست رفتن کل snapshot.
6. **خطوط ۱۲۱–۱۲۴ — race در `mark_done`:** الگوی check-then-act (`if unit not in ...` سپس `append`) زیر `ThreadPoolExecutor` با `LAZARUS_BP_WORKERS > 1` بدون قفل اجرا می‌شود (برخلاف `Budget` که قفل دارد)؛ پنجرهٔ باریکِ duplicated-entry در `completed` ممکن است (در CPython کوچک، ولی قرارداد سالن units «apply در ترد main» این را کاهش — نه حذف — می‌دهد).
7. **خطوط ۲۶۸–۲۷۰ — `exhausted` یک‌طرفه است:** `blocked` هرگز کم نمی‌شود؛ حتی اگر `refund` بعد از یک take ردشده بیاید (سناریوی دیوال: سقف ۱، refund پس از کنسل)، `exhausted` تا پایان عمر شیء `True` می‌ماند. مصرف‌کننده‌ای که `exhausted` را «وضعیت فعلی» بفهمد گمراه می‌شود.
8. **خطوط ۳۰۵ و ۳۴۴ — ایندکس مستقیم `entry["id"]`:** در `all_method_ids` و `unit_for_table`؛ کلاسِ بدون `id` → `KeyError`، در حالی که بقیهٔ فایل (۲۸۸، ۲۹۵، ۳۰۲) با `.get` دفاعی است. دادهٔ مدل‌ساخته بدون id واقعاً پیش می‌آید و `validate` همان داده را «جای خالی id» گزارش می‌کند — یعنی ورودیِ معیوب به اینجا می‌رسد.
9. **خطوط ۷۱–۷۳ + ۸۹ — بازخوانی تکراری قالب:** `blank_blueprint` هر بار فایل را از دیسک باز/پارس می‌کند؛ `load_blueprint` در مسیر fallback (۸۳) و در مسیر مهاجرت (۸۹) دو بار در یک فراخوانی می‌خواند. کارایی حیاتی نیست اما در resumeهای مکرر وب هزینهٔ ثابت دارد.
10. **خطوط ۸۸–۹۱ — مهاجرت فقط سطح اول:** `setdefault` روی کلیدهای ریشه؛ افزودن اسکیمای جدید در سطح تو در تو (مثلاً کلید تازه داخل `design_context`) به چک‌پوینت‌های قدیمی تزریق نمی‌شود و مصرف‌کننده باید خودش `or {}` بگذارد (الگوی ۳۲۱).
11. **خطوط ۳۳۶–۳۴۶ — fallback کور `tables:0`:** جدولی که `maps_to_class` ندارد یا owner آن در رسترهای entity نیست به `tables:0` می‌چسبد؛ اگر «کلاس‌های entity» خالی باشد (مدل all-service)، همهٔ جدول‌ها به واحدی نگاشت می‌شوند که شاید اصلاً چیزی از آن جدول نمی‌سازد. مشابه برای `usecases:0` (۳۶۰) وقتی `capabilities` خالی است.
12. **کد مرده/بلااستفاده در src:** هیچ‌یک از `BLUEPRINT_PATH` (به‌عنوان پیش‌فرض مصرف‌نشده در مسیر وب)، `is_done` (فقط engine/units)، `forget` (فقط validate) مستقیماً از src مصرف نمی‌شوند جز از طریق فاساد — اما همه واقعاً کال می‌شوند؛ «یافت نشد» برای کد مردهٔ محض. TODO/خطر امنیتی: **یافت نشد** (بدون eval/exec/network؛ خطر کارایی همان بند ۹).

## ۸) اتصال‌ها

**چه کسانی این فایل را مستقیم import می‌کنند (src/):**
- `src/lazarus/engine/blueprint_engine.py:70-76` — فاساد T7.1: کل surface (۳۰ نام از `BLANK_PATH` تا `unit_for_usecase`) را re-export می‌کند (surface contract).
- `src/lazarus/engine/blueprint_stages.py:18` — `class_by_id, classes_of, entity_classes`.
- `src/lazarus/engine/blueprint_units.py:23-25` — `Budget, MAX_UNIT_ATTEMPTS, _is_quota_error, attempts_on, classes_of, is_done, mark_done, mark_failed, save_blueprint`.
- `src/lazarus/engine/blueprint_validate.py:17-21` — `Budget, _method_batches, _table_batches, _usecase_batches, all_method_ids, class_by_id, unit_for_method, unit_for_table, unit_for_usecase` (+ `classes_of` در همان بلوک)؛ کالِ `forget` در validate.py:457.

**مصرف غیرمستقیم از طریق فاساد `blueprint_engine` (نمادهای این فایل):**
- `src/lazarus/modules/session.py:669-681` (`load_blueprint`/`clear_attempts`/`save_blueprint`)، `:773` (`exhausted_units`)، `:812` (`load_blueprint(str(project.blueprint_path))`).
- `src/lazarus/engine/compiler_engine.py:60` + `:1840` (`load_blueprint`).
- `src/lazarus/engine/compiler_runner.py:43` (`BLUEPRINT_PATH, load_blueprint`) + `:168/:304`.
- `src/lazarus/engine/blueprint_runner.py:36-47` (`BLUEPRINT_PATH, load_blueprint, save_blueprint`).
- `src/lazarus/engine/proposal_runner.py:23-28` + `:411` (`load_blueprint()` با پیش‌فرض).
- `src/lazarus/engine/test_runner.py:366-529` — selftest موتور: `blank_blueprint/save_blueprint/load_blueprint/mark_failed/attempts_on/is_done/Budget` (سناریوهای walled، reclassify، piecemeal resume).

**تست‌ها:**
- `tests/test_blueprint_split.py:25-38` — قرارداد سطح: ۲۶ نام `_STORE` باید دقیقاً در این ماژول تعریف شده باشد (مپ `HOME` در :65)؛ تست‌های exhaustion (:110-116) و دیوار (:124-127).
- `tests/test_budget_gates.py:20` (via `bp`) — T3.1/T3.2: `bp.QUOTA_WALL`, `bp.MAX_UNIT_ATTEMPTS`, `bp.exhausted_units`, `bp.is_done` (:59-156).
- `tests/test_session.py:825-834` — `B.exhausted_units` / `B.clear_attempts`.
- `tests/test_stop_signal.py:103-180` — `bp.is_done` پس از stop.
- `tests/test_blueprint_quick.py:262` — `shared.take()` روی Budget مشترک.

**این فایل چه چیزهایی را مصرف می‌کند:** `paths.artifact`/`paths.template` (مسیرهای workspace) و `lib.atomic_write` (نوشتن اتمی، `lib.py:578-592`)؛ فایل دادهٔ `src/lazarus/engine/json/blueprint_blank.json` (از طریق `BLANK_PATH`).

---

## به‌روزرسانی STATE — PB-05: گیت ساختاری load_blueprint (2026-10-16)

> نویسنده: عامل STATE · PR: agent/state/pb05-loader-gates

`load_blueprint()` پیش از هر `.get`/`.setdefault` گیت ساختاری دارد: ریشهٔ غیر-dict یا `progress` غیر-dict → کپی forensic `<path>.broken` (متد تازهٔ `_keep_broken_copy`) + بازگشت به blank template (قبلاً `{"progress": []}` با AttributeError کل CLI/resume/CMS را می‌انداخت). اسکالرهای داخل progress خودشafe می‌شوند: `completed` باید لیست باشد وگرنه `[]`، `failed` باید dict باشد وگرنه `{}`، `calls_used` int‌پذیر وگرنه 0 (bool هم رد می‌شود). artifact سالم دست‌نخورده load می‌شود و `.broken` نمی‌سازد.
