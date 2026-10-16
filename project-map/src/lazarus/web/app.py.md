# مستند کامل فایل `src/lazarus/web/app.py`

> تولیدشده در بازبینی عمیق ۴-عاملی LAZARUS · commit 00c699e · tag v5.13.3 · 2026-10-16

## ۱) شناسنامه

| ویژگی | مقدار |
|---|---|
| مسیر | `src/lazarus/web/app.py` |
| تعداد خطوط واقعی | 1176 (`wc -l`) |
| نوع فایل | Python (ماژول Flask) |
| جایگاه در پکیج | زیربستهٔ `lazarus.web` (کنار `__init__.py`، `templates/` و `static/`) |
| نقش یک‌خطی | کل بک‌اند وب LAZARUS: دو اپ Flask («پس‌زمینهٔ admin» و «origin خروجی سایت تولیدشده»)، همهٔ routeهای احراز هویت/چت/نظارت بر پیشرفت/تنظیمات، و سه گارد امنیتی (CSRF، LoginGuard، TokenBucket) |

## ۲) جایگاه در معماری

این فایل لایهٔ presentation/HTTP کل محصول است و انتهای پایپ‌لاین `chat → Proposal → Blueprint → ISA → ASM → executor → وب‌سایت` را به کاربر وصل می‌کند: هر پیام چت از `/api/chat` به `modules/session.Session.handle()` می‌رود، هر ساخت روی `modules/jobs.Registry` به‌صورت Job پس‌زمینه‌ای اجرا می‌شود و پیشرفتِ آن — برخلاف نام‌گذاری رایج SSE — با **polling دوره‌ای** (`GET /api/build/<job_id>`، حدود هر ۲ ثانیه از سمت صفحه) جمع می‌شود، نه با EventSource؛ این فایل هیچ endpointی با `text/event-stream` ندارد. تنها فراخوان‌کنندهٔ تولیدی آن `src/lazarus/__main__.py` است (خطوط 31، 38، 44، 45): `create_app()` اپ admin را می‌سازد و `start_output_app()` اپ دومِ خروجی را روی پورت 5200–5299 در یک نخ daemon بالا می‌آورد. مالکیت این فایل: مرز اعتماد بین «محتوای مدل‌نوشته» و «صفحهٔ admin» (دو origin جدا با CSP سخت)، ثبت تاریخچهٔ چت در `core/memory.Memory` (یک‌بار برای هر پاسخ Job)، ترجمهٔ خطاها به جمله‌های فارسی کوتاه (`_friendly_error`)، و گاردهای امنیتی درخواست (CSRF با `hmac.compare_digest`، محدودسازی تلاش ورود با `LoginGuard` ماندگار روی دیسک، bucket محدودیت نرخ `/api/chat`). این فایل خودش هیچ منطق موتوری ندارد — همهٔ کار سنگین را به `engine/` و `modules/` می‌سپارد و فقط قرارداد JSON صفحهٔ chat را تعریف می‌کند.

## ۳) وابستگی‌ها

| واردشده | از کجا | دقیقاً برای چه |
|---|---|---|
| `hmac` | stdlib | مقایسهٔ امن توکن CSRF با `hmac.compare_digest` (خط 590) |
| `json` | stdlib | خواندن/نوشتن `guard.json` در `LoginGuard._load/_save` (خطوط 159، 172) |
| `secrets` | stdlib | ضرب توکن CSRF با `secrets.token_urlsafe(32)` (خط 567) |
| `threading` | stdlib | قفل هر سه کلاس گارد (`_RecentSet`، `LoginGuard`، `TokenBucket`) و نخ daemon اپ خروجی (خطوط 106، 154، 219، 530) |
| `time` | stdlib | مُهر زمانی تلاش‌های ورود، پرکردن توکن bucket، پاک‌سازی پنجره‌ها (خطوط 162، 178، 189، 195، 222، 229) |
| `OrderedDict` | `collections` | حافظهٔ LRU-مانند برای `_RecentSet._items` و `TokenBucket._buckets` (خطوط 105، 218) |
| `Path`, `PurePath` | `pathlib` | مسیر guard.json، resolve مسیر خروجی در `_safe_output_path`، پسوند فایل (خطوط 153، 171، 243، 247–248، 460، 471) |
| `urlparse` | `urllib.parse` | تجزیهٔ `api_url` در `_key_destination_error` (خط 407) |
| `requests` | PyPI | `requests.get` در `/api/fetch-models` (خط 961)، `requests.post` در `/api/test-model` (خط 1007)، و `requests.exceptions.RequestException` در `_friendly_error` (خط 374) |
| `Flask`, `jsonify`, `redirect`, `render_template`, `request`, `session`, `url_for` | `flask` | ساخت اپ‌ها، پاسخ JSON، ریدایرکت، رندر قالب، دسترسی به درخواست/نشست، ساخت URL (خط 12–13؛ مصرف در سراسر فایل) |
| `__version__` | `..` (`lazarus/__init__.py`) | تزریق نسخه به همهٔ قالب‌ها در `inject_version` (خطوط 15، 664) |
| `Config` | `..core.config` | خواندن/نوشتن تنظیمات در هر request (`cfg()` خط 594)، `secret_key` (541)، `login`/`complete_setup`/`verify_password`/`set_password`/`add_model`/`remove_model`/`public_data`/`save`، `output_dir` |
| `Memory` | `..core.memory` | ثبت پیام‌های چت (`save_message` خط 620) و تاریخچه (`get_history` خط 1126) |
| `jobs` | `..modules.jobs` | `jobs.registry.get/finished/active` و ثابت `jobs.RUNNING` (خطوط 649، 899، 931، 1122) |
| `session as chat_session` | `..modules.session` | `Session(cfg()).handle/.stop/.state/.resume_hint/.data` (خطوط 860، 886، 914، 929، 1124، 1127، 1129) |
| `AIError` | `..engine.lib` — **import داخل تابع** `_friendly_error` | تشخیص خطای خانوادهٔ AI برای ترجمهٔ خط 353–362 |
| `stats_snapshot` | `..engine.lib` — **import داخل تابع** `api_stats` | شمارنده‌های زندهٔ فراخوانی AI (خط 1156–1157) |
| `ExecutionError` | `..modules.executor` — **import داخل تابع** `_friendly_error` | جملهٔ اختصاصی شکست اجرای کد تولیدی (خط 366–370) |
| `CompileError` | `..engine.compiler_engine` — **import داخل تابع** `_friendly_error` | جملهٔ اختصاصی شکست کامپایل (خط 367–373) |
| `runtime` | `..modules.runtime` — **import داخل تابع** `start_output_app` | `runtime.free_port(5200, 5299)` برای انتخاب پورت اپ خروجی (خط 523–525؛ import تعمداً تنبل تا پشتهٔ toolchain دیر لود شود) |
| قالب‌های Jinja (مصرف غیر-import) | `web/templates/` | `index.html` (خطوط 726، 1174)، `setup.html` (755، 758، 761، 769)، `login.html` (782، 792، 793)، `error.html` (709)، `admin.html` (813)، `chat.html` (820)، `settings.html` (826)، `api_settings.html` (832) |

## ۴) ثابت‌ها و متغیرهای سطح ماژول

| نام | نوع | مقدار/پیش‌فرض | نقش و اثر |
|---|---|---|---|
| `ALLOWED_EXT` | `set[str]` | `{".css",".js",".html",".png",".jpg",".jpeg",".svg",".ico",".gif",".webp",".woff",".woff2",".json",".txt"}` (۱۵ عضو، خط 21–22) | تنها پسوندهایی که catch-all خروجی (`_safe_output_path`) حاضر است از `output_dir` سرو کند؛ هر پسوند دیگر → `None` → 404 |
| `CONTENT_TYPES` | `dict[str, str]` | ۱۴ کلید: `.css`→`text/css; charset=utf-8`، `.js`→`application/javascript; charset=utf-8`، `.html`→`text/html; charset=utf-8`، `.json`→`application/json; charset=utf-8`، `.txt`→`text/plain; charset=utf-8`، `.svg`→`image/svg+xml`، `.png`→`image/png`، `.jpg`/`.jpeg`→`image/jpeg`، `.gif`→`image/gif`، `.webp`→`image/webp`، `.ico`→`image/x-icon`، `.woff`→`font/woff`، `.woff2`→`font/woff2` (خط 24–39) | سرستون `Content-Type` دستی در `_serve`؛ کلید ناموجود → `application/octet-stream` |
| `TEXT_EXT` | `set[str]` | `{".css",".js",".html",".json",".txt",".svg"}` (خط 41) | تعیین می‌کند `_serve` فایل را با `read_text("utf-8")` بخواند یا `read_bytes()` |

| `RECORDED_MAX` | `int` | `1000` (خط 52) | سقف حافظهٔ `recorded` (دی‌دوپ id پاسخ‌ها) و سقف تعداد bucketهای `TokenBucket`؛ بدون این سقف مجموعه/دیکشنری با عمر طولانی پروسه بی‌رویه بزرگ می‌شد |
| `OUTPUT_PORT_RANGE` | `tuple[int, int]` | `(5200, 5299)` (خط 57) | باند پورت اپ خروجی؛ بالاتر از 5100–5199 خودِ پروژه‌های تولیدشده، پایین‌تر از بقیهٔ ادعاهای Lazarus |
| `OUTPUT_CSP` | `str` | `"default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; connect-src 'none'; form-action 'none'; object-src 'none'; base-uri 'none'; frame-ancestors 'none'"` (خط 67–70) | CSP محتوای مدل‌نوشته: بدون شبکه (connect-src none)، بدون فرم، بدون object/base-uri؛ تنها راه باز شدن `frame-ancestors` تابع `output_csp` است |
| `LOGIN_MAX_ATTEMPTS` | `int` | `8` (خط 125) | سقف تلاش ورود ناموفق در پنجره برای هر IP |
| `LOGIN_WINDOW` | `int` | `300` (ثانیه، خط 126) | پنجرهٔ ۵ دقیقه‌ای LoginGuard؛ پیام 429 صفحه هم «۵ دقیقه دیگر» می‌گوید (خط 784) |
| `CHAT_RATE` | `float` | `10 / 60.0 ≈ 0.1667` توکن بر ثانیه (خط 131) | نرخ پرشدن bucket `/api/chat` → عملاً ۱ درخواست مجاز در هر ~۶ ثانیه پس از خالی شدن |
| `CHAT_BURST` | `int` | `10` (خط 132) | ظرفیت لحظه‌ای bucket؛ انسانِ پشت کیبورد جا می‌شود، اسکریپت سقف می‌خورد |
| `FM_EDITS_MAX` | `int` | `12` (خط 275) | حداکثر تعداد ادیت‌های Fast Mode که payload صفحه حمل می‌کند (chipهای بالای چت) |

> متغیر سطح ماژول دیگری وجود ندارد؛ سه ثابت CSRF (`CSRF_FIELD`، `CSRF_HEADER`، `PUBLIC_POST_ROUTES`) و آبجکت‌های `recorded`/`guard`/`chat_limiter` **داخل** `create_app` بسته می‌شوند و در بخش ۵ توضیح داده شده‌اند.

## ۵) کلاس‌ها و توابع

### ۵.۱ سطح ماژول

#### `def output_csp(frame_ancestors=None) -> str` — خط 73–90
- **ورودی:** `frame_ancestors: list[str] | None` — originهای مجاز برای iframe کردن محتوای خروجی.
- **خروجی:** رشتهٔ CSP.
- **منطق گام‌به‌گام:**
  1. اگر `frame_ancestors` falsy است → همان `OUTPUT_CSP` با `frame-ancestors 'none'` (خط 84–85).
  2. اعضای رشته‌ایِ غیرخالی فیلتر و با فاصله join می‌شوند (خط 86)؛ اگر حاصل خالی بود → همان `OUTPUT_CSP` (خط 87–88).
  3. در غیر این صورت فقط زیررشتهٔ `"frame-ancestors 'none'"` با `"frame-ancestors <origins>"` جایگزین می‌شود (خط 89–90)؛ بقیهٔ directiveها دست‌نخورده.
- **عوارض:** ندارد (تابع خالص). **raises:** ندارد.
- **نکتهٔ امنیتی (docstring خط 74–83):** `frame-ancestors` در مرورگر با origin صفحهٔ *فریم‌کننده* سنجیده می‌شود؛ فقط ادمین مجاز به فریم‌کردن خروجی است و خروجی هرگز نمی‌تواند ادمین را فریم کند چون ادمین خودش `X-Frame-Options: DENY` می‌فرستد (خط 691).

#### `class _RecentSet` — خط 93–121
مجموعه‌ای با فراموشی قدیمی‌ترین عضوها (الگوی LRU روی `OrderedDict`) برای دی‌دوپ id پاسخ‌های ثبت‌شده.

| صفت | نوع | مقدار اولیه | نقش |
|---|---|---|---|
| `maxlen` | `int` | `RECORDED_MAX` (1000) | سقف تعداد عضوها |
| `_items` | `OrderedDict[str, None]` | `{}` | نگهداری اعضا؛ مقدار بی‌معناست، ترتیب = تازگی |
| `_lock` | `threading.Lock` | — | صیانت از read-modify-write بین نخ‌های Flask |

- **`__init__(self, maxlen=RECORDED_MAX)` — خط 103–106:** فقط انتساب سه صفت بالا.
- **`add(self, key) -> bool` — خط 108–117:** زیر قفل؛ اگر `key` موجود بود → `move_to_end` (تازه‌سازی) و `return False`؛ وگرنه درج و تا برقراری `len > maxlen` با `popitem(last=False)` از قدیمی‌ترین انتهاست؛ `return True` یعنی «تازه بود». مصرف‌کننده: `_remember_once`.
- **`__len__(self) -> int` — خط 119–121:** زیر قفل طول را می‌دهد. **یافتهٔ بازبینی: هیچ‌جای ریپو صدا زده نمی‌شود (کد مردهٔ کوچک).**
- **raises:** ندارد.

#### `class LoginGuard` — خط 135–202
ردیاب تلاش ناموفق ورود به‌ازای IP، با ماندگاری روی دیسک (ری‌استارت، throttle را پاک نمی‌کند) و آگاهی از پروکسی (`trust_proxy`). قفل واحد: چون Flask با `threaded=True` پاسخ می‌دهد، دو لاگین همزمان قبلاً همان دیکشنری را read-modify-write می‌کردند و یک شکستِ گم‌شده = یک تلاش مجانی برای مهاجم (T5.2).

| صفت | نوع | مقدار اولیه | نقش |
|---|---|---|---|
| `max_attempts` | `int` | `LOGIN_MAX_ATTEMPTS` (8) | آستانهٔ محدودسازی |
| `window` | `int` | `LOGIN_WINDOW` (300) | پنجرهٔ ثانیه‌ای |
| `path` | `Path` | `~/.lazarus/guard.json` | محل ماندگاری |
| `_lock` | `threading.Lock` | — | گارد جدول تلاش‌ها |
| `_attempts` | `dict[str, list[float]]` | حاصل `_load()` | IP → مُهرهای زمانی تلاش‌های ناموفق |

- **`__init__(self, max_attempts=8, window=300, path=None)` — خط 149–155:** انتساب‌ها؛ `path=None` → پیش‌فرض `Path.home()/".lazarus"/"guard.json"`؛ سپس یک‌بار `_load()`.
- **`_load(self) -> dict` — خط 157–166:** فایل را می‌خواند و JSON-parse می‌کند؛ خروجی غیر-dict → `{}`؛ مقادیر غیر-list حذف؛ مُهرهای قدیمی‌تر از `window` فیلتر؛ هر `OSError/ValueError` → `{}`. IO: یک خواندن دیسک در بوت.
- **`_save(self) -> None` — خط 168–175:** `mkdir(parents=True, exist_ok=True)` روی والد؛ نوشتن در `guard.json.tmp` و سپس `tmp.replace(self.path)` (نوشتن اتمیک)؛ `OSError` سکوتاً بلعیده می‌شود — تعمدی: «گاردی که نمی‌تواند بنویسد، در حافظه همچنان گارد است».
- **`_prune(self) -> None` — خط 177–184:** پاک‌سازی مُهرهای منقضی برای همهٔ IPها؛ IP بدون تلاش معتبر حذف کامل می‌شود. فقط زیر `record` صدا زده می‌شود.
- **`is_limited(self, ip) -> bool` — خط 186–191:** زیر قفل؛ تلاش‌های معتبر فیلتر و داخل دیکشنری به‌روز می‌شوند؛ `True` اگر `len(recent) >= max_attempts`. (ننوشتن روی دیسک اینجا: وضعیتِ «محدود» از تلاش‌های قبلاً ذخیره‌شده می‌آید.)
- **`record(self, ip) -> None` — خط 193–197:** زیر قفل؛ append مُهر فعلی، `_prune`، `_save`. عوارض: یک نوشتن دیسک per attempt.
- **`reset(self, ip) -> None` — خط 199–202:** زیر قفل؛ حذف IP و `_save`. مصرف: ورود موفق (خط 787).
- **raises:** هیچ متدی exception بیرون نمی‌دهد.

#### `class TokenBucket` — خط 205–238
bucket توکن حداقلی درون-حافظه، کلیدخورده با هویت کلاینت؛ محدود `/api/chat`.

| صفت | نوع | مقدار اولیه | نقش |
|---|---|---|---|
| `rate` | `float` | پارامتر (`CHAT_RATE`) | توکن بر ثانیه |
| `capacity` | `float/int` | پارامتر (`CHAT_BURST`) | سقف توکن |
| `maxlen` | `int` | `RECORDED_MAX` | سقف تعداد کلیدها (الگوی `_RecentSet`؛ ۳۰۰۰ IP کاوش‌شده قبلاً یعنی ۳۰۰۰ entry زندهٔ بی‌صاحب — zone-4 C2) |
| `_buckets` | `OrderedDict[str, tuple[float, float]]` | `{}` | کلید → `(tokens, last_refill_time)` |
| `_lock` | `threading.Lock` | — | اتمیک‌کردن allow |

- **`__init__(self, rate, capacity, maxlen=RECORDED_MAX)` — خط 214–219:** انتساب ساده.
- **`allow(self, key) -> bool` — خط 221–238:** `now = time.time()`؛ زیر قفل:
  1. کلید موجود: `tokens, last` خوانده و `move_to_end` — اخراجِ LRU اخراجِ بی‌کارهاست نه فعال‌ها (خط 226).
  2. کلید تازه: `tokens = capacity`, `last = now`.
  3. پرشدن نسبی: `tokens = min(capacity, tokens + (now - last) * rate)`.
  4. اگر `tokens >= 1`: ذخیرهٔ `(tokens - 1, now)` و `allowed=True`؛ وگرنه ذخیرهٔ `(tokens, now)` و `allowed=False`.
  5. اخراج تا `len <= maxlen` با `popitem(last=False)`.
  6. بازگشت `allowed`.
- **raises:** ندارد. مصرف: `chat_limiter.allow(client_ip())` در `/api/chat` (خط 848).

#### `def _safe_output_path(output_dir, filename) -> Path | None` — خط 241–255
- **ورودی:** دایرکتوری خروجی و نام فایل درخواستی.
- **خروجی:** مسیر مطلق امن یا `None`.
- **منطق:**
  1. پسوند (`PurePath(filename).suffix.lower()`) باید عضو `ALLOWED_EXT` باشد، وگرنه `None` (خط 243–245).
  2. `output_dir.resolve()` و `(base / filename).resolve()`؛ `OSError/RuntimeError` → `None` (خط 246–250).
  3. شرطِ «داخل‌بودن»: `base == target` یا `base in target.parents`؛ وگرنه `None` (مسیر پیمایی/symlink رد می‌شود، خط 251–252).
  4. اگر هدف فایل موجود نبود → `None` (خط 253–254).
- **عوارض/IO:** فقط resolve/بینجامی فایل؛ محتوایی نمی‌خواند (خواندن با `_serve`).

#### `def _progress(snap) -> str` — خط 258–270
- **ورودی:** snapshot دیکشنری یک job (`jobs.Job.snapshot()`).
- **خروجی:** یک سطر توصیفی برای حباب چت: `label` (یا `kind`، یا `"working"`) + در صورت وجود `total`: `"done/total"` + در صورت وجود `now`: متن گام فعلی — همه با جداکنندهٔ `" · "`.
- **نکته:** عمداً «زبانِ خودش» ندارد؛ `now` هرچه worker اعلام کرده همان می‌آید. raises: ندارد. عوارض: ندارد.

#### `def _fm_payload(config, sess, output_url="") -> dict` — خط 278–323
- **ورودی:** `Config`، `Session` (یا `None`)، URL اپ خروجی.
- **خروجی:** بلاک Fast Mode که صفحهٔ chat می‌خواند — یک دیکشنری با کلیدهای:
  - `mode`: `config.data["build_depth"]` یا `"quick"` (خط 308)
  - `default_mode`: `fast_mode.default_depth` یا `"quick"` (309)
  - `budgets`: `fast_mode.stage_budgets` اگر dict، وگرنه `{}` (310)
  - `total_seconds` / `max_calls`: فقط اگر `int`، وگرنه `None` (311–312)
  - `site`: `{"live": (sess.state == "live"), "url": data["site_url"], "output_url": output_url}` (313–317)
  - `smoke` / `degraded`: یک سطر صادقانه از session data، تا وقتی مرحلهٔ مربوط ثبت نکرده رشتهٔ خالی (320–321)
  - `edits`: آخرین `FM_EDITS_MAX` (۱۲) عضو از `data["edits"]` که str/dict باشند (303–306)
- **منطق:** هر عدد از `config.fast_mode` می‌آید (منبع یگانه: `config.py`)؛ قالب هیچ عددی هاردکد ندارد. فیلدهای session به‌صورت best-effort خوانده می‌شوند: قبل از ثبت‌شدن، خالی می‌آیند. توابع داخلی: `_str(value)` (خط 299–300) — فقط str واقعی برمی‌گرداند، بقیه `""`.
- **مقاومت:** `sess=None` → `data={}`, `state=""`؛ `sess.data` غیر-dict → `{}` (خط 294–296). raises: ندارد.

#### `def _saved_model(config, index) -> dict | None` — خط 326–339
- **ورودی:** `Config` و ایندکس مدل ذخیره‌شده.
- **خروجی:** entry دیکشنری از `config.data["models"]` یا `None`.
- **منطق:** اگر `index` `int` نبود یا خارج بازهٔ `[0, len(models))` بود → `None`؛ entry غیر-dict → `None` (خط 335–339).
- **چرایی (docstring):** کلیدهای API فقط سمت سرور زندگی می‌کنند (`public_data` و `/api/models-list` هر دو redact می‌کنند)؛ پس هر اکشن روی مدل ذخیره‌شده (تست/فعال‌سازی) باید همین‌جا entry و کلیدش را resolve کند. ایندکسِ خارج از بازه از تب کهنه مشکلِ کلاینت است نه خطای سرور.

#### `def _friendly_error(exc) -> str` — خط 342–392
- **ورودی:** یک استثنا یا رشتهٔ خطای یک job تمام‌شده.
- **خروجی:** جملهٔ فارسی کوتاه و صادقانه برای حباب چت/JSON خطا.
- **منطق شاخهٔ `BaseException` (خط 352–378):**
  1. import تابعی `AIError` از `..engine.lib` (353).
  2. اگر `AIError` است و متنش `429` یا `rate limit`/`rate_limit` (lowercase) دارد → جملهٔ «محدودیت نرخ سرویس هوش مصنوعی (HTTP 429): … چند دقیقه صبر کنید و دوباره تلاش کنید.» (356–360).
  3. بقیهٔ `AIError`ها → «سرویس هوش مصنوعی در دسترس نیست یا پاسخ قابل‌استفاده نداد؛ تنظیمات API و اتصال را بررسی کنید.» (361–362).
  4. `ExecutionError` (import از `..modules.executor`) → «اجرای کد تولیدشده شکست خورد؛ جزئیات در لاگ ساخت ثبت شد.» (366–370).
  5. `CompileError` (import از `..engine.compiler_engine`) → «برنامهٔ تولیدشده معتبر نبود؛ ساخت متوقف شد…» (367–373).
  6. `requests.exceptions.RequestException` → «اتصال به ارائه‌دهنده برقرار نشد…» (374–375).
  7. `OSError` → «خطای دیسک یا شبکه رخ داد؛ دوباره تلاش کنید.» (376–377).
  8. بقیه → «خطای غیرمنتظره‌ای رخ داد؛ جزئیات در لاگ سرور ثبت شد.» (378).
- **منطق شاخهٔ رشته (پس از WEBCLI-04، PR #45):** متن نرمال‌سازی whitespace می‌شود؛ اگر `http 429`/`rate limit`/`rate_limit` (lowercase) در آن بود → جملهٔ فارسی 429 با دستور «دوباره «ادامه» بگویید»؛ وگرنه **جملهٔ کاتالوگ امن** «خطای غیرمنتظره‌ای رخ داد؛ جزئیات در لاگ سرور ثبت شد.» — pass-through سقف‌دارِ متن خام حذف شد چون همان متن می‌توانست مسیر/کلید را حمل کند. رشتهٔ خالی ← خالی (فالبک «the job produced no result» برای job متوقف‌شده).
- **قرارداد امنیتی (docstring):** `str(exc)` استثناهای ناشناخته هرگز به صفحه نمی‌رسد (استثناها قبلاً مسیر مطلق و URL ارائه‌دهنده حمل کرده‌اند)؛ traceback فقط در لاگ سرور/لاگ job.

#### `def _job_failure_message(job) -> str` — پس از WEBCLI-04 (PR #45)
- **ورودی:** job تمام‌شده (`job.error`، `job.id`).
- **خروجی:** جملهٔ کاتالوگ امن؛ اگر `job.error` غیرخالی باشد با پسوند `(شناسهٔ کار: <job.id>)`.
- **قرارداد:** `job.error` خام فقط درون‌حافظه‌ای می‌ماند (طبقه‌بندی 429 و تطبیق با لاگ)؛ هرچه به صفحه/history می‌رود از این helper عبور می‌کند. شناسهٔ کار دستگیرهٔ correlation به ورودی لاگ‌شدهٔ `jobs._run` در logger `lazarus.modules.jobs` است.

#### `def _key_destination_error(config, api_url) -> str | None` — خط 395–423
- **ورودی:** `Config` و URL مقصدی که قرار است کلید API به آن برود.
- **خروجی:** `None` یعنی مجاز؛ وگرنه رشتهٔ خطای فارسی.
- **منطق:**
  1. `urlparse`؛ scheme باید `http` یا `https` باشد (408–409) و hostname غیرخالی (410–412).
  2. allowlist از `config.data["api_url_allowlist"]` (فقط strها، lowercase، خط 413–414؛ کلید در `config.py:136` مستند شده).
  3. `https`: اگر allowlist غیرخالی و host عضو نبود → خطا؛ وگرنه مجاز (415–419).
  4. `http`: فقط لوکال (`localhost`, `127.0.0.1`, `::1`) یا عضو allowlist مجاز است — «یک Ollama/LM Studio محلی ارائه‌دهندهٔ مشروع است» (420–423).
- **چرایی (docstring خط 399–405):** `/api/test-model` و `/api/fetch-models` دو مسیری‌اند که کلید در هدر `Authorization` خارج می‌شود؛ مسیر اگزفیلوشن اثبات‌شده: کلید فعال از یک probe با `api_key` خالی (که به کلید ذخیره‌شده fallback می‌کرد) به دامنهٔ مهاجم رفت. این تابع همان دیوار است.

#### `def _serve(path, csp=OUTPUT_CSP) -> tuple` — خط 426–439
- **ورودی:** مسیر فایل و CSP اختیاری.
- **خروجی:** تاپل فلکس `(body, 200, headers)`.
- **منطق:**
  1. `Content-Type` از `CONTENT_TYPES` (پیش‌فرض `application/octet-stream`).
  2. `.html` → افزودن `Content-Security-Policy` و `X-Content-Type-Options: nosniff` (431–433).
  3. `.svg` → `Content-Disposition: attachment; filename="<name>"` تا اسکریپت inline اجرا نشود (435–436).
  4. عضو `TEXT_EXT` → `read_text("utf-8")`؛ بقیه → `read_bytes()` (437–439).
- **raises:** `OSError` اگر فایل بین resolve و خواندن حذف شود (فراخواننده 404 داده بود؛ مسیر اینجا عملاً تضمین‌شده است).

#### `def create_output_app(output_dir, frame_ancestors=None) -> Flask` — خط 442–490
اپ Flask دوم و حداقلی: origin اختصاصی محتوای مدل‌نوشته. **هیچ نشست، هیچ API و هیچ secret ندارد** — فقط فایل‌های `output_dir`. CSP آن `connect-src 'none'` و `form-action 'none'` می‌گذارد: صفحهٔ متخاصم رندر می‌شود ولی نمی‌تواند «به خانه زنگ بزند»؛ کوکی ادمین که host را به اشتراک می‌گذارد اینجا هیچی نمی‌خرد (zone-4 C1-2: سروِ هم‌origin خروجی و ادمین قبلاً به صفحهٔ تولیدشده اجازهٔ دسترسی same-origin به API ادمین را می‌داد).
- **گام‌ها:** `output_dir = Path(output_dir)`؛ `csp = output_csp(frame_ancestors)` (460–462).
- **`@app.after_request hard_headers(response)` — خط 464–467:** `X-Content-Type-Options: nosniff` روی *همهٔ* پاسخ‌ها.
- **routeها (هر سه GET، بدون متد صریح):**
  - `GET /` → `index()` (469–474): `output_dir/index.html` با `_serve(..., csp)`؛ نبودِ فایل → متن `"Nothing has been built yet."` با 200.
  - `GET /preview/<path:filename>` → `preview(filename)` (476–481): `_safe_output_path` → `None` یعنی `"Not found", 404`؛ وگرنه `_serve(path, csp)`.
  - `GET /<path:filename>` → `serve_file(filename)` (483–488): دقیقاً مثل `preview` — catch-all.
- **raises:** ندارد؛ خطاها به errorhandler 500 ادمین ربطی ندارند (این اپ errorhandler ندارد).

#### `def admin_frame_origins(host, port) -> list[str] | None` — خط 493–508
- **ورودی:** هاست و پورتِ صفحهٔ admin.
- **خروجی:** فهرست originهای `http://` یا `None` (پورت 0/None = سیاست تاریخی غیرقابل-فریم).
- **منطق:** `hosts = ["localhost", "127.0.0.1"]` (مرورگر این دو را دو origin جدا می‌داند)؛ اگر `host` و عضو `("0.0.0.0","", "localhost","127.0.0.1")` نبود → اضافه (LAN IP/نام کانتینر)؛ خروجی `[f"http://{h}:{int(port)}" ...]`. `0.0.0.0` origin قابل‌نام‌کردنی برای مرورگر نیست و عمداً رد می‌شود؛ استقرار ریمتی که فریم ریمیت می‌خواهد باید کلید کانفیگ آینده داشته باشد نه اینجا (docstring 496–501).

#### `def start_output_app(config, *, host="127.0.0.1", admin_port=0) -> str` — خط 511–534
- **ورودی:** `Config`؛ keyword-only: `host` (bind)، `admin_port` (پورت اپ admin برای `frame-ancestors`).
- **خروجی:** URL سایت (`http://localhost:<port>/`) یا `""` اگر پورتی آزاد نبود — «سایت دست‌نیافتنی می‌شود، نه اینکه بی‌سروصدا به origin ادمین برگردد».
- **منطق:**
  1. import تابعی `runtime` (تنبل: پشتهٔ toolchain را دیر pull می‌کند، 523).
  2. `port = runtime.free_port(*OUTPUT_PORT_RANGE)`؛ `RuntimeError` → `return ""` (524–527).
  3. `create_output_app(config.output_dir, frame_ancestors=admin_frame_origins(host, admin_port))` (528–529).
  4. نخ daemon با نام `"lazarus-output"` اجرای `output_app.run(host=host, port=port, debug=False, use_reloader=False)` (530–533).
- **عوارض:** bind پورت شبکه، نخ پس‌زمینهٔ ماندگار. مصرف‌کننده: `__main__.py:44`.

#### `def create_app() -> Flask` — خط 537–1176
کارخانهٔ اپ admin. تمام منطق داخل این تابع بسته می‌شود (closures). به‌ترتیب کد:

**بوت (537–550):** `Flask(__name__)`؛ `boot_config = Config()`؛ `app.secret_key = boot_config.data["secret_key"]` (کلید در کانفیگ کاربر، هرگز هاردکد نیست)؛ `SESSION_COOKIE_HTTPONLY=True` و `SESSION_COOKIE_SAMESITE="Lax"` (نیمهٔ مرورگری دفاع CSRF)؛ `guard = LoginGuard()` در `app.extensions["lazarus_login_guard"]`؛ `chat_limiter = TokenBucket(CHAT_RATE, CHAT_BURST)` در `app.extensions["lazarus_chat_limiter"]`.

**CSRF (552–592):**
- ثابت‌های محلی: `CSRF_FIELD = "csrf_token"` (560)، `CSRF_HEADER = "X-CSRF-Token"` (561)، `PUBLIC_POST_ROUTES = ("/admin/login", "/admin/setup")` (562).
- **`_csrf_token() -> str` — خط 564–569:** توکن از `session` می‌خواند؛ نبود → `secrets.token_urlsafe(32)` و ذخیره در نشست (ضرب تنبل در اولین رندر).
- **`csrf_protect() -> None | tuple` (`@app.before_request`) — خط 571–592:** فقط برای POST؛ اگر کاربر لاگین نیست و مسیر جزو فرم‌های عمومی نیست → عبور (route خودش 401 می‌دهد و نباید چیز دیگری لو برود، 579–580). توکن موردانتظار از `session`؛ توکن ارائه‌شده به‌ترتیب از هدر `X-CSRF-Token`، فیلد فرم `csrf_token`، یا `request.get_json(silent=True)["csrf_token"]` (582–588)؛ مقایسه با `hmac.compare_digest(str(expected), str(supplied))` (589–590)؛ ناموفق → `jsonify({"error": "CSRF token missing or invalid"}), 400` (591).

**دستیارهای درخواست (594–610):**
- **`cfg() -> Config` — 594–596:** `Config()` تازه به‌ازای هر request تا «تنظیمات ذخیره‌شده فوراً اثر کند».
- **`client_ip() -> str` — 598–607:** اگر `config.data["trust_proxy"]` و هدر `X-Forwarded-For` موجود → اولین IP قبل از کاما؛ وگرنه `request.remote_addr` یا `"unknown"`. اعتماد کورکورانه به XFF یعنی کلاینت هویت خودش را انتخاب می‌کند و هر دو گارد را دور می‌زند — opt-in اپراتور شرط است.
- **`require_login() -> bool` — 609–610؛ پس از WEBCLI-05 (PR #46): `bool(session.get("logged_in"))` و `session.get("epoch") == cfg().credential_epoch()` — نشستِ مهرشده با epoch کهنه مردود است (عمق پشت `revoke_stale_sessions`).**

**ثبت تاریخچه (612–653):**
- `recorded = _RecentSet()` — خط 616 (بستهٔ create_app).
- **`_remember(role, text) -> None` — 618–620:** اگر `text` → `Memory().save_message(role, text)`.
- **`_remember_once(job_id, text) -> None` — 622–636:** ثبت پاسخِ یک job تمام‌شده فقط بارِ اول؛ اگر `text` خالی است id سوزانده نمی‌شود (پاسخی که poll/sweep بعدی می‌توانست جمع کند از دست نمی‌رود، 633–634)؛ وگرنه `recorded.add(job_id)` → `True` یعنی تازه → `_remember("assistant", text)`.
- **`_collect_finished() -> None` — 638–653:** برای همهٔ `jobs.registry.finished()`: `reply = job.result.get("response")` (اگر result هست)؛ اگر خالی و `job.error` هست → پس از WEBCLI-04 (PR #45) `reply = f"❌ {_job_failure_message(job)}"` — جملهٔ کاتالوگ امن با شناسهٔ کار، نه متن خام؛ سپس `_remember_once(job.id, reply)`. چرایی: poll جواب را وقتی جمع می‌کند که مرورگر بپرسد؛ reload/تب بسته/لپ‌تاپ خوابیده یعنی پاسخِ یک blueprint پانزده‌دقیقه‌ای گم می‌شد — این sweep آن حفره را می‌بندد.

**تزریق به قالب‌ها (655–682):**
- **`inject_version()` (`@app.context_processor`) — 655–664:** `{"version": __version__}` — یک نسخه، یک منبع؛ پاس‌دادن per-route یعنی جعبهٔ نسخه در مسیری که فراموش کند یک release عقب می‌ماند.
- **`inject_csrf()` — 666–670:** `{"csrf_token": _csrf_token()}` — همین‌جا session entry آن ساخته می‌شود که POST بعدی چک می‌شود.
- **`inject_output_url()` — 672–682:** `{"output_url": app.config.get("OUTPUT_URL", "")}` — ادمین هرگز خروجی را سرو نمی‌کند (T1.2)؛ خالی یعنی قالب لینک را نشان می‌دهد ولی غیرفعال.

**هدرها و خطای ۵۰۰ (684–710):**
- **`no_cache(response)` (`@app.after_request`) — 684–692:** `Cache-Control: no-store, no-cache, must-revalidate, max-age=0`، `Pragma: no-cache`، `Expires: 0` و `X-Frame-Options: DENY` (ادمین فریم‌شدنی نیست — ضد clickjacking، T5.2).
- **`internal_error(exc)` (`@app.errorhandler(500)`) — 694–710:** آخرین خط دفاع؛ هیچ traceback خامی بیرون نمی‌رود. `app.logger.error(..., exc_info=True)`؛ مسیرهای `/api/*` → `jsonify({"error": "خطای داخلی سرور؛ جزئیات در لاگ ثبت شد.", "status": "error"}), 500`؛ بقیه → `render_template("error.html", message=...)` با 500.

**بخش PUBLIC (712–738):**
- **`_list_output_sites(config) -> list[dict]` — 714–722:** همهٔ `*.html`های `config.output_dir` (با `rglob`، مرتب) → `[{"name": stem, "file": rel-posix, "size": st_size}]`؛ نبودِ دایرکتوری → `[]`.
- **`GET /` → `index()` — 724–726:** `render_template("index.html", sites=_list_output_sites(cfg()))` — لندینگ عمومی، بدون لاگین.
- **`GET /preview/<path:filename>` → `preview(filename)` — 728–738:** فایل هرگز از ادمین سرو نمی‌شود؛ اگر `OUTPUT_URL` خالی → `"The output server is not running.", 503`؛ وگرنه `redirect(output_url + "preview/" + filename)` برای سازگاری لینک/بوک‌مارک قدیمی.

**بخش FIRST-TIME SETUP (740–769):**
- **`GET/POST /admin/setup` → `setup()` — 742–769:** اگر `is_first_run` نیست → redirect به `login`. POST: `gen_username/gen_password` (اعتبار اولیه) با `config.login()` چک می‌شود — اشتباه → قالب با `"اطلاعات ورود اشتباه است"`؛ `new_username` ≥۲ کاراکتر و `new_password` ≥۸ کاراکتر؛ سپس `config.complete_setup(new_user, new_pass)`، `session["logged_in"]=True`، `session["user"]=new_user`، **پس از WEBCLI-05 (PR #46): `session["epoch"] = config.credential_epoch()` — مهر epoch**، redirect به `admin`. GET: قالب خالی.

**بخش AUTH (771–805):**
- **`GET/POST /admin/login` → `login()` — 773–793:** اگر `is_first_run` → redirect به `setup`. POST: `ip = client_ip()`؛ `guard.is_limited(ip)` → قالب لاگین با `"تلاش زیاد. ۵ دقیقه دیگر امتحان کنید."` و **429**؛ `config.login(username, password)` موفق → `guard.reset(ip)`، نشست پر می‌شود (`logged_in`, `user` از `config.data["username"]`؛ پس از WEBCLI-05 (PR #46) مهر `epoch` هم دارد)، redirect به `admin`؛ ناموفق → `guard.record(ip)` و پیام `"نام کاربری یا پسورد اشتباه است"`.
- **`POST /logout` → `logout()` — 795–805:** فقط POST با توکن CSRF (GET-link قبلاً با یک `<img src>` از هر صفحه‌ای ادمین را log out می‌کرد)؛ `session.clear()` و redirect به `index`.

**بخش ADMIN (807–832):** چهار صفحه، هر کدام: `require_login` نبود → redirect به `login`.
- **`GET /admin` → `admin()` — 809–814:** `admin.html` با `sites` و `config=cfg().public_data()`.
- **`GET /admin/chat` → `admin_chat()` — 816–820:** `chat.html` با `public_data()`.
- **`GET /admin/settings` → `admin_settings()` — 822–826:** `settings.html` با `public_data()`.
- **`GET /admin/settings/api` → `admin_api()` — 828–832:** `api_settings.html` با `public_data()`.

**بخش API (834–1168):** الگوی مشترک: `require_login` نبود → `jsonify({"error": "login"}), 401`. ورودی JSON با `request.get_json(silent=True) or {}`.

- **`POST /api/chat` → `api_chat()` — 836–871:** یک نوبت گفتگو. پیش‌چکِ کلیدِ API **حذف شده** — session کلید را فقط جایی که می‌خواهد پول ببرد می‌خواهد، پس سلامِ کنسارد (canned greeting) روی نصبِ بی‌تنظیمات هم پاسخ می‌گیرد. `chat_limiter.allow(client_ip())` نشد → 429 با `"درخواستهای زیاد؛ کمی صبر کنید."`. `message` خالی → 400 `"پیام خالی است"`. **قبل از پیوستن نوبت جدید به ترانسکریپت `_collect_finished()`** تا پاسخِ بی‌شنیده قبلی روی حفرهٔ تاریخچه ننشیند و ترتیب برای همیشه به‌هم نخورد (855–858). `chat_session.Session(cfg()).handle(msg)`؛ استثنا → لاگ + `_friendly_error` → 500 با `{"response": "❌ …", "error": …, "status": "error", "files": []}`. موفق: `_remember("user", msg)`؛ اگر `result["job"]` خالی است → `_remember("assistant", result["response"])` (پاسخِ نوبتِ شروع‌کنندهٔ job از مسیر poll ثبت می‌شود، نه اینجا)؛ بازگشت همان result (871).
- **`POST /api/stop` → `api_stop()` — 873–886:** درخواست توقف مرحلهٔ در حال اجرا در امن‌ترین نقطهٔ بعدی (بین دستورالعمل‌های executor، بین دستورهای install، بین گام‌های proposal/blueprint)؛ `Session(cfg()).stop()` بدون اجرای فعال هم امن است و پیام «هیچ چیزی در حال اجرا نیست» می‌دهد؛ خروجی همان دیکشنری session با `jsonify`.
- **`GET /api/build/<job_id>` → `api_build(job_id)` — 888–944:** قلب نظارت بر پیشرفت. `jobs.registry.get(job_id)` → `None` (پروسه ری‌استارت شده یا job از رجیستری بیرون افتاده) → **404** با `{"status": "error", "job": job_id, "files": [], "response": "این کار دیگر در حال اجرا نیست.", "error": "unknown job"}` تا حلقهٔ poll بایستد نه اینکه بچرخد (899–906). `snap = job.snapshot()`؛ **پس از WEBCLI-04 (PR #45):** `snap.pop("log", None)` — دنبالهٔ لاگ اصلاً سوار نمی‌شود (هیچ بخشی از صفحه آن را نمی‌خواند و برای job ناموفق همان dump traceback بود). `snap["fm"] = _fm_payload(config, sess, OUTPUT_URL)` تا pollِ در حال اجرا هم نوار بودجه و وضعیت edit را جابجا کند بدون request دوم (913–916). تغییرنام کلیدها: `snap["job_state"] = snap.pop("state")` و `snap["job"] = snap.pop("id")` چون `"state"` در همه‌جای صفحه یعنی stateِ *گفتگو*؛ سپس `snap["state"] = sess.state` پر می‌شود — بدون این، وسط ساخت گام‌های تمام‌شده «انجام‌نشده» دیده می‌شد (920–929). اگر `job_state == jobs.RUNNING` → `jsonify({**snap, "status": "working", "files": [], "response": _progress(snap)})` (931–933). تمام‌شده: اگر `job.result` → `finished = {**snap, **job.result, "job": job.id}` (`"job"` دوباره ست می‌شود چون resultِ session `"job": ""` دارد و idِ poll را پاک می‌کرد، 935–938)؛ وگرنه → **پس از WEBCLI-04 (PR #45):** `msg = _job_failure_message(job)` و `error: msg if job.error else ""` و `response: f"❌ {msg}"` — متن خام `job.error` هرگز از پاسخ عبور نمی‌کند؛ فقط کاتالوگ + `(شناسهٔ کار: <id>)`. در هر دو حالت `_remember_once(job.id, finished["response"])` و بازگشت (943–944).
- **`POST /api/fetch-models` → `api_fetch_models()` — 946–971:** `api_url`/`api_key` الزامی (نبود → `{"error": "URL و Key الزامی است", "models": []}`)؛ گارد مقصد `_key_destination_error` قبل از خروج کلید (957–959)؛ `requests.get(api_url.rstrip("/") + "/models", Bearer, timeout=15)`؛ 200 → `sorted([m["id"] …])` از `r.json()["data"]` → `{"models": [...]}`؛ غیر 200 → `{"error": f"HTTP {code}", "models": []}`؛ استثنا → warning لاگ + `{"error": _friendly_error(e), "models": []}`. همهٔ خطاها با **HTTP 200** و فیلد error.
- **`POST /api/test-model` → `api_test_model()` — 973–1024:** فیلدها با fallback به `config.data["api"]` (`url`/`key`/`model`)؛ اگر `model_index` صحیح (`int`) آمد → مدل ذخیره‌شده با **کلید خودش** resolve می‌شود (`_saved_model`) — مرورگر هرگز کلیدی ندارد چون `/api/models-list` redact می‌کند (986–994؛ نبود → `{"ok": False, "error": "مدل ذخیره‌شده پیدا نشد"}`). نبودِ url/key نهایی → `{"ok": False, "error": "URL و Key الزامی است"}` (995–996). گارد مقصد روی *هر* کلیدی که این تست خرج می‌کند (997–1002). URL تضمین پسوند `/chat/completions` می‌گیرد (1003–1005). `requests.post(..., json={"model", "messages":[{"role":"user","content":"say ok"}], "max_tokens": 10}, timeout=20)`؛ غیر 200 → `{"ok": False, "error": f"HTTP {code}"}`؛ موفق → `content = choices[0].message.content or "ok"` → `{"ok": True, "response": content[:50], "model": model}`؛ استثنا → warning + `{"ok": False, "error": _friendly_error(e)}`.
- **`POST /api/save-password` → `api_save_password()` — 1026–1038؛ پس از WEBCLI-05 (PR #46):** `config.verify_password(old)` لازم؛ `new_password` ≥۸؛ `config.set_password(new_pass)` سپس `_rotate_credentials(config)` (bump epoch + rotate secret_key + re-mint نشست خودی) → `{"ok": True, "csrf_token": <تازه>}` — همهٔ نشست‌های دیگر (شامل کوکی دزدیده‌شده) ابطال می‌شوند. خطاها 200 با فیلد error.
- **`POST /api/save-username` → `api_save_username()` — 1040–1054:** `verify_password(data["password"])`؛ `new_username` ≥۲ (strip)؛ نوشتن مستقیم `config.data["username"]` + `config.save()` + `session["user"] = new_user` → `{"ok": True}`.
- **`POST /api/save-api` → `api_save_api()` — 1056–1083:** اگر `model_index` int است → «فعال‌سازی» کامل entry ذخیره‌شده: `api.url`, `api.key`, `api.model` همگی از saved (فعال‌سازی url/model با نگه‌داشتن کلید قدیمی جفت provider-credential ناهمخوان می‌ساخت — رفتار قدیمی حذف شده، 1062–1074)؛ نبود → `{"error": "مدل ذخیره‌شده پیدا نشد"}`. در شاخهٔ عادی هرکدام از `api_url`/`api_key`/`api_model` که truthy بود جایگزین می‌شود (partial update). `config.save()` → `{"ok": True}`.
- **`POST /api/add-model` → `api_add_model()` — 1085–1094:** `name`/`url`/`key` همگی الزامی (`"نام، URL و Key الزامی است"`)؛ `cfg().add_model(name, url, key)` → `{"ok": True}`. **توجه:** گارد مقصد اینجا اجرا نمی‌شود (بخش ۷).
- **`POST /api/remove-model` → `api_remove_model()` — 1096–1107:** `index` به int تبدیل می‌شود؛ `TypeError/ValueError` → `{"error": "ایندکس نامعتبر است"}` («کلاینت خراب، نه خطای سرور»)؛ `cfg().remove_model(index)` → `{"ok": True}`.
- **`GET /api/chat-history` → `api_chat_history()` — 1109–1134:** اولین چیزی که صفحهٔ بازشده می‌خواهد؛ پس اول `_collect_finished()` (1117) تا مرحله‌ای که پشت سر کاربر تمام شد به سطر قابل‌دیدن تبدیل شود؛ سپس `{"history": Memory().get_history(limit=50)` (خروجی: `[{"role", "content"}]`)، `"state": sess.state` (شاخص مرحله نباید صبر کند تا پیام بعدی، وگرنه reload نوار را خالی و «ساخت گم‌شده» نشان می‌دهد)، `"job": running.id` از `jobs.registry.active()` یا `""`، `"resume_hint": sess.resume_hint()` (`str | None` — فقط در state برنامه با برنامهٔ ناتمام روی دیسک معنا دارد)، `"fm": _fm_payload(...)}` (1122–1134).
- **`POST /api/save-depth` → `api_save_depth()` — 1136–1149:** انتخاب عمق ساخت بعدی؛ `depth` فقط `"standard"` یا `"quick"` وگرنه `{"error": "عمق ساخت نامعتبر است"}`؛ `config.data["build_depth"] = depth` + `config.save()` → `{"ok": True}`.
- **`GET /api/stats` → `api_stats()` — 1151–1157:** import تابعی `..engine.lib` و `jsonify(lib.stats_snapshot())` — شمارنده‌های زندهٔ فراخوانی AI در این پروسه.
- **`GET /api/models-list` → `api_models_list()` — 1159–1168:** لیست `config.data["models"]` با **حذف کلید `"key"`** از هر entry (list comprehension، 1164–1167) → `{"models": [...]}`.

**بخش USER (1170–1176):**
- **`GET /user` → `user_page()` — 1172–1174:** همان `index.html` با همان `sites` — لندینگ عمومی تکرارشده روی مسیر دیگر. سپس `return app` (1176).

## ۶) پوشش ترتیبی فایل

| خطوط | چه چیزی هست | چرا لازم است |
|---|---|---|
| 1 | docstring `"Web Application - Flask UI"` | شناسهٔ ماژول |
| 2–9 | importهای stdlib: `hmac, json, secrets, threading, time`، `OrderedDict`، `Path/PurePath`، `urlparse` | ابزارهای CSRF/قفل/زمان/LRU/مسیر/تجزیهٔ URL |
| 11 | `import requests` | دو فراخوانی شبکهٔ fetch-models و test-model |
| 12–13 | importهای `flask` (۷ نام) | هستهٔ ساخت اپ و routeها |
| 15–18 | importهای نسبی: `__version__`، `Config`، `Memory`، `jobs`، `session as chat_session` | اتصال به نسخه، کانفیگ، حافظه، رجیستری job و موتور گفتگو |
| 20–22 | `ALLOWED_EXT` | سفید‌لیست پسوندهای سروِ خروجی (ضد خواندن فایل‌های دیگر) |
| 24–39 | `CONTENT_TYPES` | نگاشت پسوند→Content-Type برای `_serve` |
| 41 | `TEXT_EXT` | تفکیک خواندن متنی/باینری در `_serve` |
| 43–46 | `POLL_LOG_LINES = 12` + توضیح | سقف سطرهای لاگ هر poll |
| 48–52 | `RECORDED_MAX = 1000` + توضیح | سقف حافظهٔ دی‌دوپ و bucketها |
| 54–57 | `OUTPUT_PORT_RANGE = (5200, 5299)` + توضیح | باند پورت اپ خروجی، جدا از 5100–5199 پروژه‌ها |
| 59–70 | `OUTPUT_CSP` + توضیح بلند (FD) | CSP محتوای مدل‌نوشته و تنها استثنای فریم‌کردن آن |
| 73–90 | `output_csp()` | باز کردن فقط `frame-ancestors` برای ادمین |
| 93–121 | کلاس `_RecentSet` | دی‌دوپ id پاسخ‌ها با حافظهٔ کران‌دار |
| 123–126 | `LOGIN_MAX_ATTEMPTS=8`, `LOGIN_WINDOW=300` | آستانه‌های گارد ورود (مُهر 123: ماندگاری روی دیسک) |
| 128–132 | `CHAT_RATE`, `CHAT_BURST` + توضیح | پارامترهای محدودساز `/api/chat` |
| 135–202 | کلاس `LoginGuard` (init/_load/_save/_prune/is_limited/record/reset) | throttle ورود ماندگار و proxy-aware و thread-safe |
| 205–238 | کلاس `TokenBucket` (init/allow) | محدودیت نرخ `/api/chat` با اخراج LRU |
| 241–255 | `_safe_output_path()` | دفاع پیمایی مسیر + سفید‌لیست پسوند + وجود فایل |
| 258–270 | `_progress()` | سطر پیشرفت حباب چت از snapshot |
| 273–275 | `FM_EDITS_MAX = 12` | سقف chipهای تاریخچهٔ ادیت |
| 278–323 | `_fm_payload()` (+ `_str` داخلی) | بلاک Fast Mode صفحه: مود/بودجه/سایت/ادیت |
| 326–339 | `_saved_model()` | resolve مدل ذخیره‌شده با کلیدش، فقط سمت سرور |
| 342–392 | `_friendly_error()` | ترجمهٔ کران‌دار و فارسی خطاها (استثنا یا رشتهٔ job) |
| 395–423 | `_key_destination_error()` | دیوار اگزفیلوشن کلید API (https/لوکال/allowlist) |
| 426–439 | `_serve()` | سرو فایل با Content-Type/CSP/nosniff/attachment |
| 442–490 | `create_output_app()` + routeهای `/`، `/preview/<p>`، `/<p>` + `hard_headers` | origin مستقل خروجی مدل‌نوشته |
| 493–508 | `admin_frame_origins()` | originهای ادمین برای frame-ancestors خروجی |
| 511–534 | `start_output_app()` | بالا آوردن اپ خروجی روی نخ daemon و برگرداندن URL |
| 537–550 | بوت `create_app`: secret_key، کوکی flags، دو extension | امنیت نشست و ساختار تزریق وابستگی سبک |
| 552–592 | بلوک CSRF: سه ثابت + `_csrf_token` + `csrf_protect` | دیوار CSRF روی همهٔ POSTها |
| 594–596 | `cfg()` | کانفیگ تازه در هر request |
| 598–607 | `client_ip()` | هویت throttle با opt-in پروکسی |
| 609–610 | `require_login()` | چک نشست یک‌خطی |
| 612–616 | توضیح + `recorded = _RecentSet()` | ست دی‌دوپ ثبت پاسخ‌ها |
| 618–620 | `_remember()` | ثبت پیام در Memory |
| 622–636 | `_remember_once()` | ثبت تک‌بار پاسخ job با منطق «id را با متن خالی نسوزان» |
| 638–653 | `_collect_finished()` | sweep پاسخ‌های jobهایی که کسی pollشان نکرد |
| 655–664 | `inject_version` | نسخه در همهٔ قالب‌ها |
| 666–670 | `inject_csrf` | توکن CSRF در همهٔ قالب‌ها (+ ضرب آن) |
| 672–682 | `inject_output_url` | آدرس origin خروجی برای قالب‌ها |
| 684–692 | `no_cache` | هدرهای no-store/no-cache + `X-Frame-Options: DENY` |
| 694–710 | `internal_error` | ۵۰۰ بدون traceback برای API و صفحه |
| 712–722 | سرصفحهٔ PUBLIC + `_list_output_sites()` | فهرست صفحات تولیدشده برای صفحات لیست |
| 724–726 | `GET /` `index()` | لندینگ عمومی |
| 728–738 | `GET /preview/<p>` `preview()` | ریدایرکت لینک‌های قدیمی به origin خروجی |
| 740–769 | سرصفحهٔ SETUP + `GET/POST /admin/setup` | راه‌اندازی اولیه با اعتبار تولیدشده |
| 771–793 | سرصفحهٔ AUTH + `GET/POST /admin/login` | ورود با گارد throttle و 429 |
| 795–805 | `POST /logout` | خروج POST-only با CSRF |
| 807–814 | سرصفحهٔ ADMIN + `GET /admin` | داشبورد ادمین |
| 816–820 | `GET /admin/chat` | صفحهٔ چت |
| 822–826 | `GET /admin/settings` | تنظیمات عمومی |
| 828–832 | `GET /admin/settings/api` | تنظیمات API |
| 834–871 | سرصفحهٔ API + `POST /api/chat` | نوبت گفتگو + limiter + sweep + ثبت تاریخچه |
| 873–886 | `POST /api/stop` | توقف امن مرحلهٔ فعال |
| 888–944 | `GET /api/build/<job_id>` | poll پیشرفت + پاسخ نهایی + merge snapshot/result + ثبت |
| 946–971 | `POST /api/fetch-models` | واکشی لیست مدل‌ها از ارائه‌دهنده با گارد مقصد |
| 973–1024 | `POST /api/test-model` | تست اتصال مدل با کلید فعال یا ذخیره‌شده |
| 1026–1038 | `POST /api/save-password` | تغییر پسورد با تایید پسورد فعلی |
| 1040–1054 | `POST /api/save-username` | تغییر یوزرنیم با تایید پسورد |
| 1056–1083 | `POST /api/save-api` | ذخیره/فعال‌سازی تنظیمات API (فعال‌سازی کامل entry ذخیره‌شده) |
| 1085–1094 | `POST /api/add-model` | افزودن مدل ذخیره‌شده |
| 1096–1107 | `POST /api/remove-model` | حذف مدل با ایندکس معتبر |
| 1109–1134 | `GET /api/chat-history` | تاریخچه + state + job فعال + resume_hint + fm |
| 1136–1149 | `POST /api/save-depth` | انتخاب `standard`/`quick` |
| 1151–1157 | `GET /api/stats` | شمارنده‌های زندهٔ AI client |
| 1159–1168 | `GET /api/models-list` | لیست مدل‌ها بدون کلید (redact) |
| 1170–1174 | سرصفحهٔ USER + `GET /user` | لندینگ عمومی دوم |
| 1176 | `return app` | خروج کارخانه |

## ۷) بازبینی سخت‌گیرانه

1. **عدم وجود SSE — ناهم‌خوانی مفهومی (کل فایل):** نظارت بر پیشرفت فقط با polling (`GET /api/build/<job_id>`، خط 888–944) پیاده شده؛ هیچ route `text/event-stream` یا `EventSource` وجود ندارد. هر poll کل snapshot + بلاک `fm` را از نو می‌سازد (خط 913–916) — سربار مکرر `Session(cfg())` و `_fm_payload` در هر دو ثانیه، ولی رفتاری درست.
2. **گم‌شدن پیام کاربر در خطا (خط 859–865):** `_remember("user", msg)` (خط 866) فقط بعد از موفقیت `handle` اجرا می‌شود؛ اگر `Session.handle` استثنا بدهد، پیام کاربر هرگز وارد تاریخچه نمی‌شود و ترانسکریپت نوبتِ خراب را از دست می‌دهد.
3. **ناسازگاری قرارداد خطای HTTP (خطوط 954، 959، 968، 996، 1002، 1016، 1033، 1036، 1047، 1050، 1071، 1092، 1105، 1146):** اکثر خطاهای APIهای تنظیمات با **HTTP 200 + فیلد `error`** برمی‌گردند، در حالی که `/api/chat` از 400/401/429/500 و `/api/build` از 404 استفاده می‌کند. کار می‌کند (صفحه فیلد را می‌خواند) ولی بدهی قراردادی و ضد-REST است.
4. **`/api/add-model` گارد مقصد ندارد (خط 1085–1094):** می‌توان کلید API را برای URL `http` غیرلوکال ذخیره کرد؛ `_key_destination_error` فقط در لحظهٔ *ارسال* (خط 957، 1000) اعمال می‌شود. اگزفیلوشن مسدود است ولی کلید روی URL نامطمئن انبار می‌شود؛ به‌علاوه پاک‌سازی بعدیِ اعتبارسنجی در `config.save()` به این فایل واگذار نشده.
5. **شاخهٔ رشته‌ای `_friendly_error` متن خام را عبور می‌دهد (خط 385–392):** برخلاف شاخهٔ استثنا (که استثنای ناشناخته را عمومی می‌کند)، رشتهٔ `job.error` تا ۲۰۰ کاراکتر کامل به صفحه می‌رود و ممکن است حاوی جزئیات ارائه‌دهنده/JSON باشد (کوتاه می‌شود، پاک‌سازی نمی‌شود) — فقط الگوی 429 map شده (تست‌شده در `test_retry_visibility.py:198–212`).
6. **قرارداد پنهان با `jobs.Job.snapshot` (خط 909):** `snap["log"][-POLL_LOG_LINES:]` بدون `.get` — اگر شکل snapshot در `jobs.py` تغییر کند اینجا `KeyError` و ۵۰۰ می‌شود؛ امروز امن است (snapshot خط 143–154 کلید `log` را همیشه می‌دهد).
7. **کد مرده:** `_RecentSet.__len__` (خط 119–121) در هیچ نقطهٔ `src/` و `tests/` صدا زده نمی‌شود؛ قالب `templates/user.html` نیز هیچ routeی آن را رندر نمی‌کند (`/user` خط 1172 همان `index.html` را می‌دهد).
8. **مسابقهٔ حذف فایل در `_list_output_sites` (خط 718–721):** بین `rglob` و `f.stat()` اگر فایل حذف شود `OSError` → ۵۰۰. حاشیهٔ نادر ولی محتمل هنگام build همزمان.
9. **`client_ip` و XFF (خط 598–607):** با `trust_proxy=True` اولین عضو `X-Forwarded-For` بی‌اعتبارسنجی پذیرفته می‌شود؛ پروکسیِ نامطمئن یا کلاینتی که مستقیم وصل شود می‌تواند هویت جعلی برای دور زدن `LoginGuard`/`TokenBucket` بسازد. opt-in اپراتور تعمدی است ولی سمتِ «پروکسی باید XFF سالم بفرستد» در کد چیزی تضمین نمی‌کند.
10. **`preview` ادمین ریدایرکت بدون sanitize (خط 738):** `output_url + "preview/" + filename` — چون `OUTPUT_URL` فقط از `start_output_app` می‌آید (هرگز ورودی کاربر نیست) ریسک open-redirect عملاً صفر؛ ولی `filename` با `//` یا `%2F` در نهایت 404 اپ خروجی را می‌گیرد، نه خطای تمیز.
11. **`'unsafe-inline'` در `script-src`/`style-src` خروجی (خط 67–70):** تعمدی (HTML تولیدی اسکریپت inline دارد) ولی عملاً بزرگ‌ترین ضعف CSP است؛ `connect-src 'none'` و جدا‌بودن origin جبرانش می‌کنند.
12. **fallback ارزان در نبود پورت خروجی (خط 526–527):** بازگشت `""` یعنی قالب‌ها «لینک بی‌عمل» نشان می‌دهند و `__main__` هشدار چاپ می‌کند — سکوتِ کارکردی انتخاب‌شده، نه باگ.
13. **TODO/نشانهٔ ناتمام:** هیچ `TODO`/`FIXME`/`XXX` در فایل نیست. کامنت‌های ارجاعی (T1.2، T5.2، zone-4 C1-2/C2، FD، FA/FC در خط 319) به سند طراحی درونی تیم اشاره دارند که در این ریپو متنشان یافت نمی‌شود — «نامشخص».
14. **ریسک کارایی جزئی:** `cfg()` در هر route یک `Config()` کامل می‌سازد (خواندن/parse دیسک در هر request، خط 594–596 و مصرف‌های متعدد) — تعمدی برای «اثر فوری تنظیمات»، به بهای I/O در هر درخواست.
15. **(بسته‌شده — WEBCLI-01، PR #23):** فهرست `api_url_allowlist` خالی سابقاً به‌معنای «هر میزبان HTTPS» بود و fallback کلید فعال به URL سمت کلاینت اگزفیلوشن تأییدشده می‌ساخت (بازتولید: `Bearer sk-active-demo` به `https://attacker.invalid/...`). قرارداد تازه دو-دروازه‌ای است: (۱) کلید server-vouched فقط به مقصد خودِ config — origin فعال یا url ذخیرهٔ مدل — می‌رود؛ (۲) URL سمت کلاینت فقط با کلید paste‌شده و پس از سیاست مقصد مجاز است: https فقط allowlist‌شده یا resolve‌شده به IP عمومی (`_host_resolves_public`، fail-closed)، http فقط loopback/allowlist، رد userinfo، و `allow_redirects=False` در هر دو مسیر خروجی test-model و fetch-models. helperهای تازه: `_origin` و `_host_resolves_public` (پیش از `_key_destination_error`). قفل xfail قدیمی TDC-01 به تست عادی ارتقا یافت و XPASS از suite حذف شد. **باقی‌ماندهٔ مرتبط:** بند ۴ بالا (گارد ذخیرهٔ `/api/add-model` برای URL نامطمئن) باز است — «ارسال» بسته شد، نه «انبارش»؛ پایش در M2/M3.
16. **(بسته‌شده — WEBCLI-02، PR #27):** قرارداد transport تازه: روی https (مستقیم یا `X-Forwarded-Proto` پشت proxy مورد اعتماد — خواندن config تازه در هر request، هم‌قرارداد با `client_ip`) هر `Set-Cookie` مهر `Secure` می‌گیرد و پاسخ HSTS می‌گیرد؛ روی http loopback چیزی عوض نمی‌شود (کوکی Secure آنجا توسط مرورگر drop می‌شود). نکتهٔ پیاده‌سازی که بازبین بعدی باید بداند: Flask هندلرهای `after_request` را **قبل از** `save_session` اجرا می‌کند، پس مهر Secure در override جلسهٔ `_TransportAwareSession` (درون `create_app`) زندگی می‌کند و فقط همان شیء پاسخ را تغییر می‌دهد — بدون state مشترک. دروازهٔ bind شبکه‌ای به `__main__.py` منتقل شد (`_bind_gate` + `--expose-insecure`؛ سند همان فایل).

## ۸) اتصال‌ها

**چه کسانی این فایل را import/فراخوانی می‌کنند (Grep در `src/` و `tests/`):**

| فراخواننده | محل | دقیقاً چه |
|---|---|---|
| `src/lazarus/__main__.py` | خط 31 | `from .web.app import create_app, start_output_app` |
| `src/lazarus/__main__.py` | 38، 44، 45 | `app = create_app()`؛ `output_url = start_output_app(config, host=args.host, admin_port=args.port)`؛ `app.config["OUTPUT_URL"] = output_url`؛ سپس `app.run(...)` (خط 88) |
| `src/lazarus/core/config.py` | خط 136 | کامنت: `api_url_allowlist` «Read by web.app._key_destination_error» (قرارداد دوطرفه) |
| `tests/test_web.py` | 59–60، 77–79، 287–327، 499–572، 584–586، 781–783، 883 | fixture `app_ctx` با `create_app()`؛ `create_output_app`؛ تست‌های saved-model و مدل‌ها با `monkeypatch` روی `lazarus.web.app.requests.get/post`؛ `TokenBucket`؛ `LoginGuard` |
| `tests/test_fast_mode_ui.py` | 54–55، 171، 199، 215–219، 223–225، 237–240، 254–257، 264–275 | `create_app`، `FM_EDITS_MAX`/`_fm_payload` (با session و junk)، `OUTPUT_CSP`/`output_csp`، `create_output_app`، `admin_frame_origins` |
| `tests/test_retry_visibility.py` | 29، 198–212 | `_friendly_error` برای پیام 429 (استثنا و رشته) و عبور متن عادی |
| `tests/test_web_security.py` | 24، 27 | helperهای `test_web` (`_csrf_of`, `_login`, `_post_json`) + `import lazarus.web.app as web_app` |
| `tests/test_cleanup.py`، `tests/test_fonts.py` | 14، 15 | استفاده از fixtureهای `app_ctx`/`client` تعریف‌شده در `test_web.py` (اتصال غیرمستقیم) |

**این فایل چه چیزهایی را مصرف می‌کند (خلاصهٔ جهت مخالف):**
- `modules.session.Session`: `handle(msg) → payload {"response","status","state","files","job",...}`، `stop() → dict`، `state` (property، پیش‌فرض `IDLE`)، `resume_hint() → str|None`، `data` (فایل session).
- `modules.jobs`: `registry.get(id) → Job|None`، `registry.finished() → list[Job]` (نگه‌داشتن ۸ job آخر)، `registry.active() → Job|None`، ثابت `RUNNING="running"`؛ `Job.snapshot()` با کلیدهای `id/kind/label/state/done/total/now/error/log/elapsed`؛ `job.result` (payload هم‌شکل `/api/chat`)، `job.error`، `job.id`.
- `core.config.Config`: `data["secret_key"]`، `data["api"]["url|key|model"]`، `data["models"]`، `data["is_first_run"]`، `data["trust_proxy"]`، `data["api_url_allowlist"]`، `data["fast_mode"]`، `data["build_depth"]`، `data["username"]`؛ متدهای `login/complete_setup/verify_password/set_password/add_model/remove_model/public_data/save`؛ `output_dir`.
- `core.memory.Memory`: `save_message(role, content)` (آخرین ۱۰۰ پیام نگه داشته می‌شود)، `get_history(limit=50) → [{"role","content"}]`.
- `engine.lib`: `AIError`، `stats_snapshot()` (import تابعی).
- `modules.executor.ExecutionError` و `engine.compiler_engine.CompileError` (import تابعی در `_friendly_error`).
- `modules.runtime.free_port(first, last)` (import تابعی در `start_output_app`).
- قالب‌ها: `index.html`، `setup.html`، `login.html`، `admin.html`، `chat.html`، `settings.html`، `api_settings.html`، `error.html` (و `url_for` برای endpointهای `login`، `setup`، `admin`، `index`).

## ۸) بسته‌شدن WEBCLI-04 (PR #45)

سه کانال نشت متن خام خطای job (فیلد `error` پولینگ، دنبالهٔ `log` شامل dump traceback، و sweep تاریخچه) بسته شد: پولینگ و history فقط جملهٔ کاتالوگ امن `_friendly_error` + شناسهٔ کار را می‌بینند؛ فریم‌های کامل با کلید همان شناسه در لاگ محافظت‌شدهٔ سرور (`jobs._run` → logger `lazarus.modules.jobs`) ثبت می‌شوند. `job.error` خام برای طبقه‌بندی (ساعت 429) و تطبیق لاگ عمداً درون‌حافظه‌ای می‌ماند. رگرسیون: `tests/test_webcli04_error_redaction.py` (۳ پروب) + مهاجرت سه تست قدیمیِ پین‌کنندهٔ pass-through خام. ثابت `POLL_LOG_LINES` حذف شد.

## ۹) بسته‌شدن WEBCLI-05 (PR #46)

تغییر password/username دیگر فقط hash را عوض نمی‌کند: `_rotate_credentials(config)` سه لایه را اجرا می‌کند — rotate `secret_key` (امضای همهٔ کوکی‌های قدیمی می‌شکند)، bump credential epoch (شمارندهٔ سمت‌سرور پایدار در config؛ `revoke_stale_sessions` قبل از `csrf_protect` نشستِ مهرشده با epoch کهنه را clear می‌کند)، و re-mint نشست درخواست‌کننده با CSRF تازه که پاسخ برمی‌گرداند و `settings.html` آن را در meta می‌پذیرد. login/setup epoch را مهر می‌کنند. رگرسیون: `tests/test_webcli05_credential_revocation.py` (۵ پروب).

## ۱۰) بسته‌شدن WEBCLI-03 (PR #47)

هویت throttling دیگر قابل جعل نیست: (۱) `client_ip` XFF را فقط از peerِ عضو `trusted_proxies` می‌خواند و داخل هدر rightmost را برمی‌دارد؛ (۲) `GLOBAL_LOGIN_MAX = 32` با `LoginGuard` دوم (`guard-global.json`) سقف global شکست‌های login است — بعد از آن حتی peer واقعی تازه 429 می‌گیرد؛ (۳) chat bucket همان `client_ip` را به ارث می‌برد. رگرسیون: `tests/test_webcli03_proxy_identity.py` (۵ پروب).

## ۱۱) بسته‌شدن WEBCLI-06 (PR #49)

route ریشهٔ اپ output (`GET /`) دیگر `is_file()` symlink-دنبال‌کن نمی‌زند و از همان `_safe_output_path` مسیرهای named عبور می‌کند؛ helper تازهٔ `_read_output_file` خواندن را با `O_NOFOLLOW` انجام می‌دهد تا جاسوسی symlink در پنجرهٔ resolve→read در زمان open رد شود (404)؛ فالبک پلتفرم‌های بدون فلگ: خواندن ساده (مستند در docstring). رگرسیون: `tests/test_webcli06_output_root.py` (۴ پروب).

## ۱۲) بسته‌شدن WEBCLI-08 (PR #50)

`LoginGuard` محدودشده شد: `GUARD_MAX_IDENTITIES = 512` + `_evict_overflow` (حذف کم‌فعال‌ترین هویت بعد از prune)، `GUARD_FLUSH_SECONDS = 5` با `_flush` debounce (record → dirty + checkpoint در پنجره؛ is_limited → flush تنبل؛ reset → checkpoint فوری). ثابت‌های `GLOBAL_LOGIN_MAX = 32` و allowlist `trusted_proxies` از WEBCLI-03 (PR #47) پابرجاست. رگرسیون: `tests/test_webcli08_guard_bounds.py` (۵ پروب).

## ۱۳) بسته‌شدن WEBCLI-07 (PR #53)

`_canonical_origin` (اعتبارسنجی scheme://host[:port]؛ junk → خالی)، پارامتر سوم `admin_frame_origins(host, port, public_origin)` (تنظیم‌شده → تنها همان ancestor) و `start_output_app` که `public_output_origin`/`public_admin_origin` را از config می‌خواند و URL برمی‌گرداند. رگرسیون: `tests/test_webcli07_public_origins.py`.
