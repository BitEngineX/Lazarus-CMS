# مستند کامل فایل `src/lazarus/engine/lib.py`

> تولیدشده در بازبینی عمیق ۴-عاملی LAZARUS · commit 00c699e · tag v5.13.3 · 2026-10-16

## ۱) شناسنامه

| ویژگی | مقدار |
|---|---|
| مسیر | `src/lazarus/engine/lib.py` |
| تعداد خطوط واقعی | ۸۸۹ (`wc -l`) — بایت: ۳۳,۵۳۸ |
| نوع فایل | Python ماژول (فقط کد و docstring؛ بدون CLI) |
| جایگاه در پکیج | زیرِ `lazarus/engine/`، بدون زیرپکیج؛ نقطهٔ ورود implicit موتور (`engine/__init__.py` مستقیم از آن import می‌کند) |
| نقش یک‌خطی | کلاینت AI مقاوم (ask_ai/ask_json) + استخراج JSON متسامح + ابزار مشترک فایل/متن + سیستم بودجهٔ مود quick (`Budget`/`StageMeter`/`QUICK_STAGE_LIMITS`) |

نکتهٔ نام‌گذاری: با وجود نام عمومی `lib`، این فایل سه لایهٔ جدا را در خود جمع کرده: (الف) کلاینت chat-completions با retry، (ب) ابزارهای مشترک (`atomic_write`/`contains`/`utf8_console` — سابق بر این privateهای `proposal_engine` بودند، T7.3)، (ج) بودجه و تلمتری Fast Mode (کارت FA).

## ۲) جایگاه در معماری

`lib.py` زیرساخت مشترک کل موتور است: هر stageای که با مدل حرف می‌زند از `ask_ai`/`ask_json` می‌گذرد و هر stageای فایل می‌نویسد از `atomic_write`. در پایپ‌لاین chat → Proposal → Blueprint → ISA → ASM → executor، این فایل نه stage است نه orchestrator؛ لایهٔ عرضیِ «حرف‌زدن با LLM + نوشتن اتمی فایل + سقف مصرف» است که proposal_engine/runner، blueprint_engine/stages/units/validate/runner/store، compiler_engine/runner، test_runner، intake، editor و ماژول‌های session/executor/repair/jobs/budget همه به آن وابسته‌اند. مالکیت‌ها: (۱) قرارداد credentials — env فقط پیش‌فرض می‌دهد و `use_config()` تنها درزِ تنظیمات پنل ادمین به موتور است (خط ۹۶-۱۰۶)؛ (۲) شمارنده‌های global `STATS` که صفحهٔ settings از `app.py:1157` می‌خواند؛ (۳) سقف‌های مود quick به‌شکل `QUICK_STAGE_LIMITS` و کلاس `Budget` با watchdog ۲۰۰۰ ثانیه‌ای — وعدهٔ «اولین نسخه زیر ~۲۰۰۰ ثانیه» (خط ۶۳۴-۶۴۱) و degrade به‌جای استثنای خام (spec §3.3). تماس واقعی HTTP با `requests.Session` per-thread انجام می‌شود.

## ۳) وابستگی‌ها

| واردشده | از کجا | دقیقاً برای چه |
|---|---|---|
| `annotations` | `__future__` (خط ۱۷) | امضاهای `str \| None` و ارجاع جلوتر `"Budget"` در `StageMeter.__init__` |
| `json` | stdlib (۱۹) | `json.loads` در `extract_json`، `json.dumps` در `Budget.save` |
| `os` | stdlib (۲۰) | env، مسیر `.env`، `makedirs`/`replace`/`unlink`/`fdopen` در `atomic_write` |
| `random` | stdlib (۲۱) | jitter `uniform(0, 0.75)` در backoff (خط ۳۱۷) |
| `re` | stdlib (۲۲) | `_strip_fences` (۴۱۶)، trailing-comma در `_repair` (۴۶۰) |
| `sys` | stdlib (۲۳) | `sys.stdout/stderr` در `utf8_console` |
| `tempfile` | stdlib (۲۴) | `mkstemp` در `atomic_write` (۵۸۴) |
| `threading` | stdlib (۲۵) | `_settings_lock`، `_stats_lock`، `_thread_local`، `_retry_listener_local`، `Timer` watchdog، `RLock` بودجه |
| `time` | stdlib (۲۶) | `time.sleep` در backoff، `time.monotonic` در `StageMeter`/`Budget` |
| `unicodedata` | stdlib (۲۷) | **هیچ — import مرده** (هیچ ارجاعی در ۲۸-۸۸۹ نیست؛ یافتهٔ §۷) |
| `requests` | third-party (۲۹) | `Session.post`، `requests.exceptions.Timeout/RequestException` |
| `paths` | `.paths` — همین پکیج engine | فقط داخل `Budget.save` با import موضعی (۸۸۵-۸۸۶): `paths.artifact("budget_telemetry.json")` — «lib وابسته‌سبز می‌ماند» |

هیچ import داخلی دیگری از `lazarus.*` وجود ندارد؛ این فایل پایین‌ترین لایهٔ موتور است.

## ۴) ثابت‌ها و متغیرهای سطح ماژول

| نام | نوع | مقدار/پیش‌فرض | نقش و اثر |
|---|---|---|---|
| `DEFAULT_URL` | `str` (۳۳) | `"https://opencode.ai/zen/v1/chat/completions"` | endpoint پیش‌فرض سازگار OpenAI؛ fallbackِ `configure` وقتی url خالی است (۱۳۹) |
| `DEFAULT_MODEL` | `str` (۳۴) | `"deepseek-v4-flash-free"` | مدل پیش‌فرض؛ مقدار اولیهٔ `_settings["model"]` |
| `_SCRIPT_DIR` | `str` (۳۶) | دایرکتوری همین فایل (abs) | نقطهٔ شروع اول پیمایش `.env` در `_dotenv_candidates` |
| `_settings_lock` | `threading.Lock` (۱۰۷) | — | محافظ `_settings`؛ خواندن/نوشتن credentials اتمی می‌شود |
| `_settings` | `dict[str, str]` (۱۰۸-۱۱۲) | `url=env LAZARUS_API_URL یا DEFAULT_URL`، `key=_env_key()`، `model=env LAZARUS_MODEL یا DEFAULT_MODEL` | وضعیت زندهٔ endpoint؛ در زمان import پر می‌شود، در زمان call خوانده می‌شود (فلسفهٔ ۹۶-۱۰۶) |
| `MAX_RETRIES` | `int` (۱۸۴) | `env LAZARUS_MAX_RETRIES` یا `4` | سقف تلاش مجدد `ask_ai`؛ **در import فریز می‌شود** |
| `TIMEOUT` | `int` (۱۸۵) | `env LAZARUS_TIMEOUT` یا `180` | timeout ثانیه‌ای هر POST؛ **در import فریز می‌شود** |
| `MAX_OUTPUT_TOKENS` | `int` (۱۹۱) | `env LAZARUS_MAX_OUTPUT_TOKENS` یا `16000` | سقف رشد `token_budget` وقتی پاسخ empty با `finish_reason=="length"` می‌آید (۳۹۵-۳۹۸) |
| `STATS` | `dict[str, int]` (۱۹۴) | `{"calls": 0, "retries": 0, "failures": 0}` | شمارندهٔ global فرایند؛ `_bump` زیاد می‌کند، `stats_snapshot` کپی می‌دهد، صفحهٔ settings مصرف می‌کند |
| `_stats_lock` | `threading.Lock` (۱۹۵) | — | محافظ `STATS` |
| `_thread_local` | `threading.local` (۱۹۷) | — | نگه‌داری `requests.Session` هر thread (`_session`) |
| `_retry_listener_local` | `threading.local` (۲۱۰) | — | listener اختیاری `fn(kind, try_no, total, wait)` per-thread؛ لایهٔ jobs آن را به نوت فارسی روی step در حال اجرا تبدیل می‌کند (توضیح ۲۰۰-۲۰۹: گزارش 5.13.2 «build · 0/26 · INIT_BACKEND» بدون حرکت) |
| `PLACEHOLDERS` | `list[str]` (۵۹۶-۶۰۶) | ۳۲ عبارت: ۲۱ انگلیسی + ۱۱ فارسی | عبارت‌های «جواب ندادم»؛ مصرف‌کنندهٔ اصلی `contains` و گیت‌های proposal/blueprint (انگلیسی: not mentioned، not specified، no specific، not provided، none provided، unknown، n/a، tbd، to be determined، to be decided، not answered، we need to understand، please provide، please share، please specify، let me know، could you specify، if you tell me، depends on your، you should decide، not applicable — فارسی: «مشخص نشده»، «ذکر نشده»، «نامشخص»، «تعیین نشده»، «اشاره نشده»، «لطفا مشخص کنید»، «لطفاً مشخص کنید»، «بستگی دارد به»، «اطلاعات کافی»، «ارائه نشده»، «بگویید تا») |
| `QUICK_STAGE_LIMITS` | `dict[str, tuple[int, float]]` (۶۵۰-۶۵۹) | ۸ سطر — پایین | سقف (max_calls, max_seconds) هر stage مود quick؛ آینهٔ جدول بودجهٔ `docs/fast-mode-spec.md` §2 |
| `QUICK_TOTAL_SECONDS` | `float` (۶۶۰) | `2000.0` | سقف کل ران؛ وعدهٔ ~۲۰۰۰ ثانیه و سقف watchdog |

سطرهای `QUICK_STAGE_LIMITS` یکی‌یکی:

| stage | (کال، ثانیه) | توضیح |
|---|---|---|
| `intake` | (1, 60) | یک کال روشن‌سازی؛ meter واقعی: `intake.py:646` |
| `proposal` | (1, 180) | پرپوزال تک‌کالی؛ meter واقعی: `proposal_engine.py:1147` |
| `blueprint` | (3, 420) | blueprint موتور؛ **در src/ هیچ `meter("blueprint")` وجود ندارد** — blueprint_engine پروتکل Budget خودش را دارد (`blueprint_engine.py:197`) |
| `compile` | (0, 90) | stage قطعی/آفلاین: max_calls=0 یعنی اولین `charge()` رد می‌شود؛ فقط سقف زمان ۹۰s |
| `assemble` | (0, 60) | مثل compile: صفر کال، سقف ۶۰s |
| `build` | (8, 720) | آینهٔ literalِ `toolchain.py:70-71` (`QUICK_MAX_CALLS=8`, `QUICK_MAX_SECONDS=720.0`) — اما مصرف واقعی build از `modules/budget.py:StageBudget` است نه meter این جدول |
| `runtime_agent` | (4, 240) | آینهٔ `toolchain.py:81-82` (`QUICK_AGENT_MAX_CALLS=4`, `QUICK_AGENT_MAX_SECONDS=240.0`) |
| `edit` | (2, 120) | آینهٔ `live_edit.py` (MAX_CALLS/MAX_SECONDS و StageBudget("edit", 2, 120) در `test_fastmode_fc.py:370`) |

## ۵) کلاس‌ها و توابع

### ۵.۱ توابع و کلاس‌های سطح ماژول (به ترتیب فایل)

**`_dotenv_candidates() -> list[str]` — ۳۹-۶۰.** ورودی: ندارد. خروجی: لیست مسیرهای محتمل `.env` از نزدیک به دور. منطق: برای دو نقطهٔ شروع `(_SCRIPT_DIR, os.getcwd())` (۵۱) تا ریشه بالا می‌رود (`parent == current` توقف در ۵۷-۵۸)، مسیرها را بدون تکرار در `seen` جمع می‌کند (۵۴-۵۵) و در پایان `[os.path.join(d, ".env") for d in seen]` (۶۰). side effect: ندارد؛ فقط محاسبه. docstring (۴۰-۴۸) انگیزه را توضیح می‌دهد: در حالت پکیج فایل چهار دایرکتوری پایین‌تر است و `.env` در ریشهٔ repo می‌ماند.

**`_load_dotenv() -> None` — ۶۳-۸۲.** ورودی: ندارد. خروجی/raises: ندارد (OSError هر فایل بی‌صدا رد می‌شود، ۸۱-۸۲). منطق گام‌به‌گام: برای هر candidate (۶۹) اگر فایل بود (۷۰)، خط‌به‌خط (۷۴-۸۰): strip؛ خط خالی/`#`/بدون `=` رد (۷۶-۷۷)؛ `partition("=")` و `os.environ.setdefault(key.strip(), value.strip().strip("'\""))` (۷۸-۸۰). قرارداد حیاتی: **فقط setdefault** — env واقعیِ اپراتور همیشه می‌برد (docstring ۶۴-۶۸). فراخوانی در import-time: خط ۸۵.

**`_env_key() -> str` — ۸۸-۹۳.** اولین مقدار غیرخالی بین `LAZARUS_API_KEY`، `OPENAI_API_KEY`، `API_KEY` (۸۹-۹۲)؛ وگرنه `""`. ترتیب اولویت ثابت است.

**`_normalise_url(url: str) -> str` — ۱۱۵-۱۲۸.** ورودی: base URL یا URL کامل. خروجی: URL کامل chat-completions یا `""`. منطق: strip + حذف `/` انتهایی (۱۲۳)؛ خالی → `""` (۱۲۴-۱۲۵)؛ اگر به `/chat/completions` ختم شد همان (۱۲۶-۱۲۷)؛ وگرنه پسوند اضافه (۱۲۸).

**`configure(*, url=None, key=None, model=None) -> None` — ۱۳۱-۱۴۳.** keyword-only. هر آرگومان `None` یعنی «دست نزن» (۱۳۴-۱۳۵). زیر `_settings_lock` (۱۳۷): `url is not None` → `_settings["url"] = _normalise_url(url) or DEFAULT_URL` (۱۳۸-۱۳۹)؛ `key is not None` → `key.strip()` ذخیره (۱۴۰-۱۴۱) — **دقت: `""` هم not-None است و کلید را خالی می‌کند**؛ `model is not None and model.strip()` → ذخیره (۱۴۲-۱۴۳) — اینجا برخلاف key، رشتهٔ خالی نادیده گرفته می‌شود.

**`use_config(config) -> None` — ۱۴۶-۱۵۷.** تنها درز موتور به تنظیمات CMS (docstring ۱۴۸-۱۵۳). ورودی: هر شیئی با `.data` (Config). منطق: `api = (getattr(config, "data", None) or {}).get("api") or {}` (۱۵۴) و فقط `config.data["api"]` را می‌خواند؛ سپس `configure(url=api.get("url") or "", key=api.get("key") or "", model=api.get("model") or "")` (۱۵۵-۱۵۷). عوارض: با dict خالیِ api، key به `""` پاک و url به DEFAULT برمی‌گردد (§۷).

**`credentials() -> tuple[str, str, str]` — ۱۶۰-۱۶۳.** زیر قفل، سه‌تایی `(url, key, model)` لحظه‌ای. single source of truth برای `ask_ai`.

**`has_key() -> bool` — ۱۶۶-۱۷۴.** زیر قفل `bool(_settings["key"])` (۱۷۳-۱۷۴). مصرف‌کنندگان برای انتخاب مسیر degraded آفلاین قبل از AIError قطعی (docstring ۱۶۸-۱۷۱).

**`describe_endpoint() -> str` — ۱۷۷-۱۸۲.** `f"{url} ({model})"` (۱۸۱-۱۸۲) — key عمداً حذف؛ فرم امن لاگ (مصرف: `session.py:539`).

**`set_retry_listener(fn) -> None` — ۲۱۳-۲۱۵.** `_retry_listener_local.listener = fn` — فقط روی thread جاری؛ کارگرها قبل از شروع stage ثبت می‌کنند (قرارداد ۲۰۰-۲۰۹).

**`clear_retry_listener() -> None` — ۲۱۸-۲۲۰.** listener thread جاری را `None` می‌کند؛ `finally` کارگر آن را صدا می‌زند.

**`_notify_retry(kind: str, try_no: int, total: int, wait: float) -> None` — ۲۲۳-۲۳۰.** اگر listener نبود برگشت (۲۲۴-۲۲۶)؛ وگرنه فراخوانی با cast امن `int/int/float` (۲۲۸)؛ **هر Exception از listener بلعیده می‌شود** (۲۲۹-۲۳۰ — «listener شکسته هرگز کالِ در حال گزارش را نمی‌شکند»).

**`class AIError(RuntimeError)` — ۲۳۳-۲۳۴.** تنها استثنای لایهٔ AI؛ جایگزینِ رفتار قدیم «بازگرداندن رشتهٔ Error:...» (docstring ماژول ۷-۹). subclass RuntimeError است — `app.py:363` صریحاً می‌گوید خارج از خانوادهٔ exceptionهای وب است.

**`_session() -> requests.Session` — ۲۳۷-۲۴۲.** Session per-thread با lazy ساخت در `_thread_local` (۲۳۸-۲۴۱)؛ بهرهٔ connection-pool و ایمنی thread برای پرکردن موازی سکشن‌ها.

**`_bump(field: str) -> None` — ۲۴۵-۲۴۷.** زیر `_stats_lock`، `STATS[field] = STATS.get(field, 0) + 1`.

**`stats_snapshot() -> dict` — ۲۵۰-۲۵۳.** کپی consistent از `STATS` زیر قفل؛ برای صفحهٔ settings (`app.py:1157`) و تست‌ها (`test_blueprint_quick.py:101,120`).

**`ask_ai(prompt, system="You are a senior software consultant.", *, temperature=0.3, max_tokens=4096, retries=None) -> str` — ۲۵۹-۴۰۸.** قلب فایل. ورودی: prompt الزامی؛ system پیش‌فرض مشاور ارشد؛ keywordها: temperature، max_tokens، retries (`None` → `MAX_RETRIES`، خط ۲۸۰). خروجی: strِ پاسخ. raises: `AIError` (بدون کلید ۲۷۴-۲۷۸؛ HTTP 4xx غیر-429 خط ۳۶۰-۳۶۳؛ اتمام تلاش‌ها ۴۰۷-۴۰۸) — **هرگز رشتهٔ خطا برنمی‌گرداند** (docstring ۲۶۷-۲۷۲). منطق گام‌به‌گام:
1. ۲۷۳: `credentials()` لحظه‌ای — نه import-time (توضیح ۹۶-۱۰۶: پنل ادمین کلید/مدل را در حین کار عوض می‌کند).
2. ۲۸۲-۲۸۵: headers با `Authorization: Bearer` و `Content-Type: application/json`.
3. ۲۸۶-۲۹۲: `token_budget = max_tokens` به‌شکل local تا رشد به caller نشت نکند؛ انگیزه: مدل استدلال‌گر از همان بودجه فکر می‌کند و سقفِ فقط-جواب → پاسخ خالی.
4. ۲۹۴-۳۰۲: payload با پیام‌های system/user، temperature، `max_tokens: token_budget`.
5. ۳۰۴-۳۰۹: `last_error="unknown error"`، `last_kind="retry"` — توضیح ۳۰۵-۳۰۸: صبرِ بعد از 429 خودِ backoff است و خوابِ منحنی عمومی رویش فقط gap را دوبرابر می‌کرد.
6. حلقهٔ `for attempt in range(retries + 1)` (۳۱۱): اگر attempt>0 → `_bump("retries")` (۳۱۳)؛ اگر `last_kind != "rate_limit"` → `wait = min(2 ** attempt, 20) + random.uniform(0, 0.75)` (۳۱۷ — backoff نمایی با jitter تا موازی‌کارها هم‌زمان بیدار نشوند)، `_notify_retry(last_kind, attempt + 1, retries + 1, wait)` (۳۱۸)، `time.sleep(wait)` (۳۱۹).
7. ۳۲۱: refresh `payload["max_tokens"]` از `token_budget` (رشد گام قبل اعمال شود).
8. ۳۲۳-۳۳۵: `_bump("calls")` (۳۲۴) و POST با `timeout=TIMEOUT` (۳۲۵-۳۲۷). `Timeout` → `last_error="request timed out"`، `last_kind="timeout"`، continue (۳۲۸-۳۳۱). سایر `RequestException` → `"network error: ..."`، kind `network`، continue (۳۳۲-۳۳۵).
9. ۳۳۷-۳۵۹: اگر status در `(429, 500, 502, 503, 504)`: `last_error` با بدنهٔ ۲۰۰ کاراکتر (۳۳۸). برای 429 (۳۳۹-۳۵۷): kind=`rate_limit`؛ `Retry-After` عددی → `wait = min(int, 60)` (۳۴۶-۳۴۸) وگرنه `wait = min(2 ** attempt * 5 + 2, 60)` (۳۵۰)؛ فقط اگر attempt آخر نبود خبر/خواب (۳۵۱-۳۵۶ — «تلاش آخر چیزی برای انتظار ندارد») با `_notify_retry("rate_limit", attempt + 2, retries + 1, wait)`؛ continue. برای 5xx: kind=`server`، continue (۳۵۸-۳۵۹) — خوابش در سرِ دور بعد انجام می‌شود.
10. ۳۶۰-۳۶۳: هر status دیگر (4xx غیر-429) خودبه‌خود خوب نمی‌شود: `_bump("failures")` و `raise AIError(f"HTTP {code}: {body[:300]}")`.
11. ۳۶۵-۳۶۹: `response.json()`؛ ValueError → `last_error="non-JSON body: ..."`, continue.
12. ۳۷۱-۳۷۴: `choices` خالی → continue با last_error.
13. ۳۷۶-۳۸۵: `content = message.get("content")`؛ اگر whitespace خالی بود، fallback به `reasoning_content` یا `reasoning` (۳۸۲-۳۸۵ — توضیح ۳۷۸-۳۸۱: کد قدیم فقط با None مقایسه می‌کرد و `""` را موفق می‌شمرد؛ نام فیلد هم بسته به gateway فرق دارد).
14. ۳۸۷-۴۰۳: اگر هنوز خالی: `finish` از `finish_reason`/`stop_reason` (۳۹۳-۳۹۴)؛ اگر `token_budget < MAX_OUTPUT_TOKENS` و (`finish == "length"` یا finish خالی) → `token_budget = min(token_budget * 2, MAX_OUTPUT_TOKENS)` (۳۹۸ — «رشد بودجه همان اصلاحی است که نتیجه را عوض می‌کند») و `last_error` گویا (۳۹۹)؛ وگرنه `"empty content"`؛ kind=`empty`؛ continue. headroom تمام → fail closed.
15. ۴۰۵: `return content`.
16. ۴۰۷-۴۰۸: بعد از حلقه: `_bump("failures")` و `raise AIError(f"failed after {retries + 1} attempts: {last_error}")`.

عوارض جانبی: شمارش در `STATS`، خواب‌های تا ۶۰s، فراخوانی listener، session per-thread؛ IO: فقط شبکه.

**`_strip_fences(text: str) -> str` — ۴۱۴-۴۱۷.** regex `` r"```(?:json|JSON)?\s*(.*?)```" `` با DOTALL (۴۱۶)؛ اگر fence بود group(1).strip وگرنه متن strip‌شده. فقط **اولین** fence را می‌گیرد.

**`_scan_balanced(text: str, opener: str, closer: str) -> list[str]` — ۴۲۰-۴۵۴.** همهٔ spanهای متوازن opener/closer را برمی‌گرداند و براکتِ داخل رشتهٔ JSON را نادیده می‌گیرد (docstring ۴۲۱-۴۲۴: از `find('[')+rfind(']')` مطمئن‌تر). ماشین‌حالت (۴۲۶-۴۵۴): `depth/start/in_string/escaped`؛ داخل رشته: escape مصرف، `\` شروع escape، `"` بستن رشته (۴۳۴-۴۴۰)؛ بیرون رشته: `"` ورود به رشته (۴۴۲-۴۴۳)، opener در depth=0 شروع span (۴۴۴-۴۴۷)، closer با depth>0 کاهش و در depth=0 بستن span و append `text[start:index+1]` (۴۴۸-۴۵۲). span نیمه‌باز در انتها رها می‌شود.

**`_repair(candidate: str) -> str` — ۴۵۷-۴۸۲.** «اصلاح لغزش‌های کوچک مدل‌ها»: (۱) حذف trailing comma قبل از `}`/`]` با `re.sub(r",(\s*[}\]])", r"\1", ...)` (۴۶۰)؛ (۲) پیمایش کاراکتری با `in_string/escaped` و escape کردن newline/tabs literal داخل رشته به `\n`/`\t` (۴۶۲-۴۸۱ — newline literal در JSON غیرقانونی است). خروجی: رشتهٔ اصلاح‌شده؛ raises: ندارد.

**`extract_json(text: str, want: str = "any")` — ۴۸۵-۵۲۱.** ورودی: متن دلخواه مدل؛ `want` ∈ {"array", "object", "any"}. خروجی: مقدار parse‌شده یا `None` (هرگز raise نمی‌کند به‌جز KeyError برای `want` نامعتبر در ۵۰۷-۵۱۱). منطق: متن خالی → None (۴۹۲-۴۹۳)؛ `_strip_fences` (۴۹۵)؛ مسیر سریع: `json.loads` روی کل بدنه؛ با want سازگار بود برگردان (۴۹۸-۵۰۳)؛ وگرنه برای هر جفت opener/closer به‌ترتیب `order` (۵۰۷-۵۱۱ — any: `[،]` قبل `{،}`) هر span متوازن را با نسخهٔ خام و `_repair`شده امتحان می‌کند (۵۱۳-۵۱۹)؛ شکست نهایی → `None` (۵۲۱).

**`extract_json_array(text: str)` — ۵۲۵-۵۲۷.** سازگاری با ماژول قدیم (کامنت ۵۲۴): `extract_json(text, want="array")` و فقط اگر `list` بود برگردان، وگرنه `None`. مصرف: `test_runner.py:70`.

**`ask_json(prompt, system="Reply with valid JSON only. No prose, no code fences.", *, want="any", temperature=0.2, max_tokens=4096, attempts=3)` — ۵۳۰-۵۶۵.** ورودی مثل ask_ai به‌علاوهٔ `want` و `attempts`. خروجی: JSON parse‌شده. raises: `AIError` اگر هیچ تلاشی JSON معvalid نداد (۵۶۵ — fail closed عمدی، docstring ۵۴۲-۵۴۵). منطق: حلقهٔ attempts (۵۴۷): از تلاش دوم پسوند اصلاحی به prompt چسبانده می‌شود (۵۴۸-۵۵۳)؛ `ask_ai` با `temperature` کامل فقط در تلاش اول و `0.0` بعد از آن (۵۵۷)؛ `extract_json` روی raw (۵۶۱-۵۶۳)؛ موفق → برگردان. نکته: AIError شبکه‌ایِ `ask_ai` بی‌درنگ بالا می‌رود و `attempts` فقط خرابی parse را مدیریت می‌کند. `last_raw[:300]` در پیام استثنای نهایی می‌رود (۵۶۵).

**`reset_stats() -> None` — ۵۶۸-۵۷۰.** زیر قفل، سه شمارنده را صفر می‌کند؛ مصرف واقعی: `test_ask_ai.py:70`.

**`atomic_write(path: str, text: str) -> None` — ۵۷۸-۵۹۲.** جایگزینِ رفتار قدیم «اول فایل واقعی را truncate کن» (docstring ۵۸۰-۵۸۱). منطق: `os.makedirs(os.path.dirname(path), exist_ok=True)` (۵۸۳)؛ `tempfile.mkstemp` در همان دایرکتوری با پسوند `.tmp` (۵۸۴)؛ نوشتن با `os.fdopen(handle, "w", encoding="utf-8")` (۵۸۶-۵۸۷)؛ `os.replace(tmp, path)` (۵۸۸ — اتمی چون هم‌فایل‌سیستم)؛ در هر `BaseException`: حذف tmp و re-raise (۵۸۹-۵۹۲). consumers: `editor.py:234/292/374/401`، `compiler_engine.py:106`، `blueprint_store.py`، `proposal_engine`، `Budget.save`. مصرف‌کنندهٔ عمومی‌ترین تابع این فایل است.

**`contains(text: str, needles: list[str]) -> str | None` — ۶۰۹-۶۱۴.** `text.lower()` یک‌بار (۶۱۰) و اولین needleای که `needle.lower() in low` باشد برگردانده می‌شود (۶۱۱-۶۱۳)، وگرنه `None`. مصرف: گیت placeholderها (`blueprint_validate.py:16`).

**`utf8_console() -> None` — ۶۱۷-۶۲۹.** برای بقا روی کنسول cp1252 ویندوز با نام پروژهٔ فارسی (docstring ۶۱۸-۶۲۳): برای stdout و stderr `reconfigure(encoding="utf-8", errors="replace")` (۶۲۵-۶۲۷)؛ `AttributeError/OSError` بلعیده می‌شود (۶۲۸-۶۲۹ — مثلاً stream غیرقابل reconfigure). هر runner یک‌بار در import صدا می‌زند (`proposal_runner.py:20`).

### ۵.۲ کلاس‌های بودجه (بخش FA، خط ۶۳۲-۸۸۹)

کامنت سرفصل (۶۳۴-۶۴۱) قرارداد را می‌بندد: وعدهٔ fast mode «اولین نسخه زیر ~۲۰۰۰ ثانیه» فقط با سقف hard و visible قابل حفظ است؛ `Budget` کل ران را مالک است، هر stage یک `StageMeter` با سقف کال و زمان می‌گیرد و تجاوز با `BudgetExceeded` — **قبل از خرج، نه بعد از آن** — گزارش می‌شود تا stage به مسیر fallback قاعده‌محور برود؛ quick هرگز با استثنای خام به کاربر نمی‌میرد، degrade می‌کند (spec §3.3).

**`class BudgetExceeded(RuntimeError)` — ۶۴۴-۶۴۵.** «stageای خواست از سقف کال یا زمان بگذرد». مصرف: `proposal_engine.py:39/1188`، `intake.py:29/667`، تست‌ها.

**`class StageMeter` — ۶۶۳-۷۵۵.** صرفِ یک stage در برابر سقف‌های Budget مالکش. docstring (۶۶۴-۶۷۱): thread-safe چون هر جهش از قفل Budget مالک می‌گذرد؛ `charge()` باید **قبل از** هر کال AI صدا شود.

صفات (ساخته‌شده در `__init__` ۶۷۳-۶۸۴):

| صفت | نوع | معنا |
|---|---|---|
| `budget` | `Budget` | مالک؛ منبع قفل |
| `stage` | `str` | نام stage (کلید QUICK_STAGE_LIMITS) |
| `max_calls` | `int \| None` | سقف کال؛ None = بی‌سقف |
| `max_seconds` | `float \| None` | سقف زمان؛ None = بی‌سقف |
| `calls` | `int` | کال‌های رزروشده |
| `retries` | `int` | retryهای ثبت‌شده |
| `seconds` | `float` | ثانیهٔ تجمعی منجمدشده |
| `degraded` | `bool` | آیا به fallback افتاده |
| `degrade_reasons` | `list[str]` | دلایل تکرارنشدنی degrade |
| `_started_at` | `float \| None` | شمار `time.monotonic` فعال یا None |

متدها:

- **`charge(n: int = 1) -> None` — ۶۸۷-۶۹۶.** زیر قفل مالک: اگر `max_calls is not None and calls + n > max_calls` → `_degrade_locked("call cap ... reached in stage")` (۶۹۱-۶۹۲) و `raise BudgetExceeded(...)` (۶۹۳-۶۹۵)؛ وگرنه `calls += n` (۶۹۶). ردِ هزینه **قبل از** کال اتفاق می‌افتد.
- **`count_retry(n: int = 1) -> None` — ۶۹۸-۷۰۱.** ثبت retryِ واقعاً رخ‌داده (خارج از گیت سقف)؛ زیر قفل.
- **`beat() -> None` — ۷۰۳-۷۱۴.** پایش سقف زمان بین گام‌ها؛ اگر `max_seconds is None` برگشت بی‌قفل (۷۰۵-۷۰۶)؛ وگرنه زیر قفل: `elapsed > max_seconds` → degrade + `BudgetExceeded` (۷۰۷-۷۱۴).
- **`start() -> "StageMeter"` — ۷۱۷-۷۲۰.** `_started_at = time.monotonic()` زیر قفل؛ `self` برمی‌گرداند تا زنجیره‌ای (`budget.meter("proposal").start()` — `proposal_engine.py:1147`).
- **`stop() -> None` — ۷۲۲-۷۲۷.** اگر در حال اندازه‌گیری، `seconds += elapsed` و `_started_at = None` — ثانیه‌ها تجمعی منجمد می‌شوند (چند سیکل start/stop جمع می‌شود).
- **`degrade(reason: str) -> None` — ۷۲۹-۷۳۲.** ثبت fallback **بدون raise** — «مسیر علامت‌گذاری صادقانه»؛ مصرف: `proposal_engine.py:1189`.
- **`_degrade_locked(reason: str) — ۷۳۴-۷۳۷.** (کار phía قفل‌گرفته) `degraded = True`؛ reason فقط اگر تکراری نباشد append (۷۳۶-۷۳۷).
- **`_elapsed_locked() -> float — ۷۳۹-۷۴۲.** اگر شروع نشده `seconds`؛ وگرنه `seconds + (monotonic - _started_at)`.
- **`snapshot() -> dict` — ۷۴۴-۷۵۵.** زیر قفل: `{stage, calls, retries, seconds(round3), max_calls, max_seconds, degraded, degrade_reasons(کپی)}`.

**`class Budget` — ۷۵۸-۸۸۹.** «برنامهٔ خرجِ یک build». docstring (۷۵۹-۷۶۶): `Budget.quick()` سقف‌های سخت spec + watchdog کل ران؛ `Budget.standard()` هیچ سقفی ندارد و مثل پایپ‌لاین فعلی فقط تلمتری است؛ meterها on-demand ساخته می‌شوند (`budget.meter("build")`).

صفات (`__init__` ۷۶۸-۷۸۲):

| صفت | نوع | معنا |
|---|---|---|
| `mode` | `str` | `"quick"` یا `"standard"` |
| `stage_limits` | `dict[str, tuple[int \| None, float \| None]]` | **کپی** جدول ورودی (۷۷۲ — مصون از جهش بیرونی) |
| `total_seconds` | `float \| None` | سقف کل ران؛ None = بی‌سقف |
| `total_exceeded` | `bool` | یک‌بار flip می‌شود (۷۷۴) |
| `_lock` | `threading.RLock` (۷۷۸) | **RLock نه Lock**: مسیر گزارش تو در تو است (`Budget.snapshot` قفل دارد و `StageMeter.snapshot` همان قفل را دوباره می‌گیرد — Lock ساده آنجا deadlock می‌کند، توضیح ۷۷۵-۷۷۷) |
| `_meters` | `dict[str, StageMeter]` | cache meterها (۷۷۹) |
| `_t0` | `float` | `time.monotonic` هنگام ساخت (۷۸۰) |
| `_watchdog` | `threading.Timer \| None` (۷۸۱) | تایمر daemon سقف کل |
| `on_total_exceeded` | `Callable \| None` (۷۸۲) | callback اختیاری `callback(seconds_elapsed)`؛ UI آن را cue اعلام degrade می‌کند |

متدها:

- **`quick(cls, total_seconds=None) -> "Budget"` — classmethod، ۷۸۵-۷۹۰.** `cls("quick", dict(QUICK_STAGE_LIMITS), QUICK_TOTAL_SECONDS یا total_seconds)`؛ پارامتر برای کوچک‌کردن سقف در تست‌ها.
- **`standard(cls) -> "Budget"` — classmethod، ۷۹۲-۷۹۵.** `cls("standard", {}, None)` — «بدون سقف، فقط تلمتری».
- **`meter(stage: str) -> StageMeter` — ۷۹۸-۸۰۶.** زیر قفل: اگر stage جدید بود، `stage_limits.get(stage, (None, None))` (۸۰۲-۸۰۳) و ساخت/cache (۸۰۴-۸۰۵). یعنی stage خارج از جدول در quick و همهٔ stageها در standard بی‌سقف‌اند.
- **`elapsed() -> float` — ۸۰۹-۸۱۱.** `monotonic - _t0` زیر قفل.
- **`seconds_left() -> float | None` — ۸۱۳-۸۱۶.** `None` اگر بی‌سقف؛ وگرنه `max(0.0, total - elapsed)`.
- **`total_over() -> bool` — ۸۱۸-۸۲۴.** بین گام‌ها poll می‌شود؛ اولین flip مسیر degrade را آتش می‌کند: اگر بی‌سقف یا قبلاً flip شده → `total_exceeded` (۸۲۰-۸۲۱)؛ اگر `elapsed > total_seconds` → `_fire_total()` (۸۲۲-۸۲۳).
- **`watchdog_start(callback=None) -> None` — ۸۲۶-۸۳۹.** بی‌سقف → برگشت (۸۳۲-۸۳۳)؛ `on_total_exceeded = callback or on_total_exceeded` (۸۳۴ — None جایگزین قبلی نمی‌شود)؛ تایمر قبلی cancel (۸۳۵-۸۳۶)؛ `Timer(total_seconds, _fire_total)` با `daemon = True` و start (۸۳۷-۸۳۹). docstring (۸۲۷-۸۳۱): هنگام آتش، همهٔ meterهای باز degraded و callback اجرا می‌شود — cueی UI، هرگز استثنای خام به کاربر.
- **`watchdog_stop() -> None` — ۸۴۱-۸۴۴.** cancel و None کردن تایمر.
- **`_fire_total() -> None` — ۸۴۶-۸۶۰.** زیر قفل: idempotent (۸۴۸-۸۴۹)، `total_exceeded = True`، `elapsed` ثبت (۸۵۰-۸۵۱)، همهٔ meterهای موجود `_degrade_locked("run total cap ...s reached")` (۸۵۲-۸۵۴)؛ سپس **بیرون قفل** callback با swallow کامل Exception (۸۵۵-۸۶۰ — «watchdog هرگز خودِ crash نیست»).
- **`degrade_all(reason: str) -> None` — ۸۶۲-۸۶۵.** زیر قفل، degrade همهٔ meterها با یک دلیل.
- **`snapshot() -> dict` — ۸۶۸-۸۷۷.** زیر قفل: `{mode, elapsed_seconds(round3), total_seconds, total_exceeded, stages: {name: m.snapshot()}}` — nesting با RLock امن است.
- **`save(path=None) -> str` — ۸۷۹-۸۸۹.** مسیر پیش‌فرض: import موضعی `.paths` (۸۸۵ — «lib وابسته‌سبز می‌ماند») و `paths.artifact("budget_telemetry.json")` (۸۸۶)؛ سپس `atomic_write(path, json.dumps(snapshot, indent=2, ensure_ascii=False))` (۸۸۷-۸۸۸) و برگرداندن path. مصرف: `proposal_engine.py:1220` بعد از هر quick-proposal.

## ۶) پوشش ترتیبی فایل

| خطوط | چه چیزی هست | چرا لازم است |
|---|---|---|
| ۱-۱۵ | docstring ماژول | قراردادهای پنج‌گانهٔ کلاینت (env-key، AIError به‌جای رشتهٔ Error، retry نمایی، ask_json متسامح، thread-safe) |
| ۱۷-۲۹ | importها | stdlib + requests؛ پایین‌ترین لایهٔ موتور |
| ۳۱-۳۴ | سرفصل configuration + `DEFAULT_URL`/`DEFAULT_MODEL` | endpoint و مدل پیش‌فرض |
| ۳۶ | `_SCRIPT_DIR` | لنگر پیمایش `.env` |
| ۳۹-۶۰ | `_dotenv_candidates` | یافتن `.env` در حالت پکیج/اسکریپت/checkout |
| ۶۳-۸۲ | `_load_dotenv` | لودر mini بدون وابستگی، با setdefault |
| ۸۵ | فراخوانی `_load_dotenv()` | اثر import-time env پیش‌فرض |
| ۸۸-۹۳ | `_env_key` | اولویت سه نام env برای کلید |
| ۹۶-۱۱۲ | کامنت فلسفه + `_settings_lock` + `_settings` | چرا credentials در زمان call خوانده می‌شود (پنل ادمین زنده عوض می‌کند) |
| ۱۱۵-۱۲۸ | `_normalise_url` | پذیرش base و full URL |
| ۱۳۱-۱۴۳ | `configure` | تغییر جزئی/کامل endpoint زیر قفل |
| ۱۴۶-۱۵۷ | `use_config` | تنها درز CMS→موتور؛ فقط `data["api"]` |
| ۱۶۰-۱۶۳ | `credentials` | خواندن اتمی سه‌تایی |
| ۱۶۶-۱۷۴ | `has_key` | گیت مسیر degraded |
| ۱۷۷-۱۸۲ | `describe_endpoint` | لاگ امن بدون کلید |
| ۱۸۴-۱۸۵ | `MAX_RETRIES`/`TIMEOUT` | سقف retry و timeout از env |
| ۱۸۷-۱۹۱ | کامنت + `MAX_OUTPUT_TOKENS` | سقف رشد بودجهٔ توکن برای مدل استدلال‌گر |
| ۱۹۳-۱۹۷ | `STATS` + `_stats_lock` + `_thread_local` | تلمتری global و session per-thread |
| ۲۰۰-۲۳۰ | کامنت retry-liveness + `_retry_listener_local` + set/clear/notify | گزارش retry زنده روی job line (درس 5.13.2) |
| ۲۳۳-۲۳۴ | `AIError` | استثنای واحد لایهٔ AI |
| ۲۳۷-۲۴۲ | `_session` | Session per-thread |
| ۲۴۵-۲۵۳ | `_bump`/`stats_snapshot` | شمارش و خواندن امن |
| ۲۵۶-۳۰۲ | سرآغاز `ask_ai`: امضا، گیت کلید، headers، token_budget، payload | قرارداد single-call |
| ۳۰۴-۳۵۹ | حلقهٔ retry: backoff/jitter، POST، Timeout/Network، 429 با Retry-After، 5xx | دوام در برابر نوسان سرویس بدون دوباره‌خوابیدن روی rate limit |
| ۳۶۰-۴۰۸ | خطای 4xx قطعی، non-JSON، بدون choices، fallback reasoning، رشد بودجه روی empty، fail closed نهایی | هر شکست یا retry توجیه‌پذیر است یا AIError |
| ۴۱۱-۴۱۷ | `_strip_fences` | حذف wrapper ```json |
| ۴۲۰-۴۵۴ | `_scan_balanced` | برش span متوازن با آگاهی از رشته |
| ۴۵۷-۴۸۲ | `_repair` | trailing comma و newline/tabs داخل رشته |
| ۴۸۵-۵۲۱ | `extract_json` | مسیر سریع + پیمایش spanها؛ fail به None |
| ۵۲۴-۵۲۷ | `extract_json_array` | سازگاری با ماژول قدیم |
| ۵۳۰-۵۶۵ | `ask_json` | قرارداد JSON با retry اصلاحی و fail closed |
| ۵۶۸-۵۷۰ | `reset_stats` | صفرکردن شمارنده‌ها |
| ۵۷۳-۵۹۲ | سرفصل ابزار مشترک (T7.3) + `atomic_write` | نوشتن اتمی همهٔ JSONهای موتور |
| ۵۹۵-۶۰۶ | `PLACEHOLDERS` | واژگان «جواب ندادم» دو-زبانه |
| ۶۰۹-۶۱۴ | `contains` | جستجوی substring insensitive |
| ۶۱۷-۶۲۹ | `utf8_console` | بقا روی cp1252 ویندوز |
| ۶۳۲-۶۴۵ | کامنت FA + `BudgetExceeded` | فلسفهٔ بودجه و استثنای آن |
| ۶۴۸-۶۶۰ | `QUICK_STAGE_LIMITS` + `QUICK_TOTAL_SECONDS` | جدول سقف quick (۸ سطر) و سقف کل ۲۰۰۰s |
| ۶۶۳-۷۵۵ | `StageMeter` | واحدمeter stage: charge/count_retry/beat/start/stop/degrade/snapshot |
| ۷۵۸-۸۰۶ | `Budget`: `__init__`، quick/standard، meter | مالک خرج؛ RLock برای nesting؛ meter on-demand |
| ۸۰۹-۸۶۵ | سقف کل: elapsed/seconds_left/total_over/watchdog_start/stop/_fire_total/degrade_all | watchdog 2000s و degrade یکپارچه |
| ۸۶۸-۸۸۹ | `snapshot` + `save` | تلمتری JSON و نوشتن اتمی `budget_telemetry.json` |

## ۷) بازبینی سخت‌گیرانه

1. **lib.py:27 — import مرده.** `unicodedata` وارد شده و در کل ۲۸-۸۸۹ هیچ ارجاعی ندارد (بررسی شد). کد مردهٔ import؛ حذف بی‌خطر.
2. **lib.py:۱۴۰-۱۴۱ در برابر ۱۴۲-۱۴۳ — ناهمتایی `configure` روی رشتهٔ خالی.** `key=""` (not-None) کلید ذخیره‌شده را **پاک** می‌کند و `url=""` به `DEFAULT_URL` برمی‌گردد (۱۳۹)، اما `model=""` به‌خاطر گیت `model.strip()` (۱۴۲) نادیده گرفته می‌شود. زنجیرهٔ واقعی: `use_config` (۱۵۵-۱۵۷) با `api` خالی `key=""` می‌فرستد؛ `session.py` شش بار `lib.use_config(self.config)` را صدا می‌زند (۳۷۱/۵۳۷/۶۶۵/۸۹۵/۹۳۷/۱۰۱۳) — اگر Configِ بدون بخش api به session بدهند، کلید envِ اپراتور بی‌صدا از بین می‌رود و `has_key()` False می‌شود. footgun واقعی؛ رفتار «None یعنی دست نزن» فقط برای None تضمین شده، نه `""`.
3. **lib.py:۶۵۰-۶۵۹ — شش سطر از هشت سطر `QUICK_STAGE_LIMITS` در src/ مصرف نمی‌شود.** تنها `meter("intake")` (`intake.py:646`) و `meter("proposal")` (`proposal_engine.py:1147`) وجود دارد؛ blueprint/compile/assemble/build/runtime_agent/edit یا از پروتکل Budget خودِ blueprint_engine (`blueprint_engine.py:197`) استفاده می‌کنند یا از `modules/budget.py:StageBudget` (`toolchain.py:380/325`، `live_edit.py:278`). این سطرها پیکربندی مرده‌اند که فقط تست‌ها (`test_quick_mode.py:98-103`) قفل‌شان می‌کنند — و مقادیرشان هم‌زمان به‌صورت literal در `toolchain.py:70-82` کپی شده (ریسک drift دو-مبدئی).
4. **lib.py:۸۲۶-۸۴۴ — watchdogِ سقف ۲۰۰۰ ثانیه هرگز در src/ مسلح نمی‌شود.** `watchdog_start`/`watchdog_stop`/`total_over` خارج از lib فقط در `test_quick_mode.py:145-163` صدا زده می‌شوند؛ `proposal_engine.py:1146-1220` meter و `budget.save()` را دارد ولی watchdog را نمی‌سازد — یعنی سقف `QUICK_TOTAL_SECONDS` فعلاً فقط در تست‌ها زنده است (بدهی ادغام Fast Mode، نه باگ عملی امروز).
5. **lib.py:۴۶۰ — regex حذف trailing comma روی محتوای رشته‌ها هم اجرا می‌شود.** `re.sub(r",(\s*[}\]])", ...)` قبل از پیمایش آگاه-از-رشته است؛ رشته‌ای مثل `"a, ]"` به `"a ]"` تبدیل و مقدار بی‌صدا عوض می‌شود (JSON همچنان parse می‌شود، پس خرابی پنهان است).
6. **lib.py:۳۸۲-۳۸۵ — fallback به `reasoning_content`/`reasoning` مونولوگ درونی مدل را «پاسخ» می‌کند.** خروجی زنجیرهٔ فکر مدل می‌تواند مستقیم وارد promptهای بعدی/gateها شود؛ با پاسخ‌های JSON انتظاری، نرخ خرابی parse بالا می‌رود و متن نامربوط در آرتیفکت‌ها می‌نشیند. (رفتار عمدی برای gatewayهای متنوع، ولی عارضهٔ کیفی دارد.)
7. **lib.py:۱۸۴-۱۸۵ — تناقض با فلسفهٔ ۹۶-۱۰۶.** credentials در call-time خوانده می‌شوند «چون پنل ادمین زنده عوض می‌کند»، اما `MAX_RETRIES`/`TIMEOUT`/`MAX_OUTPUT_TOKENS` در import-time فریزند؛ تغییر env/تنظیمات در حین پروسه اثری ندارد.
8. **lib.py:۳۴۶-۳۴۸ — `Retry-After` فقط وقتی رعایت می‌شود که رقم خالص باشد.** فرم HTTP-date استاندارد HTTP نادیده گرفته می‌شود و به فرمول ۳۵۰ می‌افتد (رفتار fallback قابل‌قبول ولی محدود).
9. **lib.py:۵۸۳-۵۸۴ — `atomic_write` با مسیر بدون پوشه می‌شکند.** `os.path.dirname("x.json") == ""` و `os.makedirs("")` → `FileNotFoundError`. قرارداد ضمنی «مسیر مطلق» هیچ‌جا enforce نشده؛ همهٔ callers فعلی مطلق می‌دهند.
10. **lib.py:۵۰۷-۵۱۱ — `want` نامعتبر → KeyError خام.** `order = {...}[want]` استثنای استاندارد dict می‌دهد نه AIError/ValueError گویا؛ امضای تابع fail-soft (`None`) را می‌شکند.
11. **lib.py:۱۹۴ — `STATS` global فرایندی است.** با buildهای هم‌زمان (threadهای stages) شمارنده‌ها درهم می‌ریزند؛ `stats_snapshot` مبنای نمایش settings (`app.py:1157`) است و تفکیک per-run ندارد. `reset_stats` هم فقط در تست صدا زده می‌شود.
12. **lib.py:۴۱۶ — فقط اولین fence برداشته می‌شود.** پاسخی با دو بلاک کد، محتوای بلوک اول + متن بین fenceها را می‌دهد؛ مسیرهای بعدی (`_scan_balanced`) معمولاً نجات می‌دهند ولی تضمینی نیست.
13. **lib.py:۵۹۵-۶۰۶ — `contains` substring خام است.** needles مثل `"n/a"` یا `"tbd"` در درون واژه‌های بزرگ‌تر هم match می‌شوند (false positive نظری در گیت placeholder)؛ امروز بی‌خطر، ولی قرارداد word-boundary ندارد.
14. **TODO/FIXME: صفر.** هیچ marker در فایل نیست (بررسی کامل متنی).
15. **امنیت/کارایی:** کلید در headers هر retry بازساخته می‌شود ولی مقدارش از `credentials()` ابتدای call است (۲۷۳) — ویرایش نیمه‌راه کلید نیمه-اعمال نمی‌شود (خوب). `.env`-walking از `getcwd` (۵۱) می‌تواند `.env` یک دایرکتوری والدِ نامرتبط را بخواند — setdefault ریسک را محدود می‌کند. `mkstemp` بدون fsync (۵۸۶-۵۸۸) — در قطع برق آخرین JSON ممکن است نیفتد (تحمل‌پذیر برای artifactها).

## ۸) اتصال‌ها

**چه کسانی import/فراخوانی می‌کنند (src/):**

| مصرف‌کننده | خط | چه چیزی |
|---|---|---|
| `engine/__init__.py` | ۲۷-۳۴ | re-export سطح پکیج: `AIError, configure, credentials, describe_endpoint, has_key, use_config` |
| `engine/proposal_engine.py` | ۳۹، ۱۱۴۶-۱۲۲۰ | `AIError, Budget, BudgetExceeded, PLACEHOLDERS, ask_json`؛ `Budget.quick()`/`meter("proposal")`/`charge`/`count_retry`/`degrade`/`stop`/`save` |
| `engine/proposal_runner.py` | ۱۸/۲۰/۳۶ | `lib.utf8_console()`؛ `STATS, AIError, ask_ai, ask_json` |
| `engine/blueprint_engine.py` | ۶۵-۶۶ | `AIError, PLACEHOLDERS, STATS, ask_json, atomic_write, contains` (قرارداد سطح) |
| `engine/blueprint_stages.py` | ۱۶ | `AIError, ask_json` |
| `engine/blueprint_units.py` | ۲۱ | `AIError` |
| `engine/blueprint_validate.py` | ۱۶ | `AIError, PLACEHOLDERS, contains` |
| `engine/blueprint_runner.py` | ۳۱/۴۸ | `lib` + `STATS, AIError` |
| `engine/blueprint_store.py` | ۱۸ | `atomic_write` |
| `engine/compiler_engine.py` | ۶۱/۱۰۶ | `atomic_write` |
| `engine/compiler_runner.py` | ۳۶ | `lib` |
| `engine/test_runner.py` | ۳۷/۷۰/۱۷۵۶ | `lib`، `extract_json/extract_json_array`، `STATS` |
| `engine/intake.py` | ۲۹/۶۴۶-۶۶۷ | `AIError, BudgetExceeded, ask_ai, ask_json, has_key` + `budget.meter("intake")` |
| `engine/editor.py` | ۳۸/۲۳۴/۲۹۲/۳۷۴/۴۰۱ | `atomic_write` |
| `modules/session.py` | ۳۷۱-۳۷۲، ۵۳۷-۵۳۹، ۶۶۵، ۸۹۵، ۹۳۷، ۱۰۱۳ | `lib.use_config`، `lib.has_key`، `lib.describe_endpoint` |
| `modules/executor.py` | ۴۸/۵۲۶/۶۶۷ | `lib, profiles`؛ `lib.AIError`؛ `lib.extract_json(reply, want="object")` |
| `modules/repair.py` / `modules/jobs.py` | ۴۶ / ۳۲ | `lib` (AIError در قرارداد repair؛ jobs لایهٔ listener retry) |
| `modules/budget.py` | ۳۱/۱۲-۲۱/۱۴۱/۱۴۷ | `lib.AIError` به‌عنوان سیگنال رد بودجهٔ خودش (StageBudget) |
| `web/app.py` | ۳۵۳-۳۵۴، ۱۱۵۶-۱۱۵۷ | `AIError` در errorhandler؛ `jsonify(lib.stats_snapshot())` |

**تست‌ها:** `test_ask_ai.py` (fake `_session`، `reset_stats`، `MAX_OUTPUT_TOKENS:119`)، `test_retry_visibility.py` (۲۵-۲۶، ۷۰-۷۲، ۱۰۵-۱۷۵: listener و ask_ai)، `test_shared_tools.py` (۲۳-۷۵: `atomic_write`، `contains`، یکپارچگی `PLACEHOLDERS` بین proposal/blueprint/lib، `utf8_console` دوبار)، `test_quick_mode.py` (۱۶، ۸۶-۱۶۳: `Budget.quick/standard`، `QUICK_STAGE_LIMITS`، `QUICK_TOTAL_SECONDS`، `beat`، watchdog)، `test_proposal_gates.py:18`، `test_blueprint_quick.py:101/120` (`stats_snapshot` صفر-کال)، `test_session.py:451-849` (`S.lib.has_key` monkeypatch)، `test_stop_signal.py:286-363`، `test_web.py:835`، `test_fastmode_fc.py:368-393`.

**این فایل چه چیزهایی را فراخوانی می‌کند:** `requests.Session.post` به `_settings["url"]` (۳۲۵-۳۲۷)؛ `paths.artifact` (۸۸۵-۸۸۶، import موضعی)؛ فایل `.env` (۷۳)؛ فایل artifact `budget_telemetry.json` از طریق `atomic_write` (۸۸۷-۸۸۸).

---

## به‌روزرسانی STATE — کارت ۰: قرارداد یکپارچهٔ reserve/charge/cancel (2026-10-16)

> نویسنده: عامل STATE (تیم بیرونی ۲) · یافته‌های پوشش‌داده‌شده: CORE-PERSIST-005، CORE-PERSIST-006 · PR: agent/state/budget-contract

**چکیدهٔ تغییر قرارداد.** سه تکه به lib.py اضافه شد و یک رفتار عوض شد:

1. `CallReservation` (کلاس تازه، پس از StageMeter): یک رزرو منطقی که `Budget.reserve_call(stage, n)` آن را اتمی زیر قفل Budget می‌سازد. متدها: `note_send(attempt)` (گیت + شارژ یک تلاش فیزیکی؛ هر ارسال مازاد بر اولین ارسالِ رزرو = یک retry در متر — هم transport retry، هم parse retry، بدون شمارش مضاعف)، `seconds_left()` (سخت‌ترین مهلت باقی‌مانده: total cap و سقف زمان stage، هر دو)، `cancel()` (بازپرداخت رزروی که هرگز send نشد؛ cancel دوم no-op).
2. `Budget.reserve_call(stage, n=1)` — رزرو اتمی پیش از send: زیر همان RLock، هم total deadline و هم سقف کال/زمان stage بررسی می‌شود؛ رد شدن یعنی `BudgetExceeded` **پیش از خرج** (CORE-PERSIST-005: سقف‌ها از تلمتری به قفل اجرایی). `charge()` و `beat()` هم اکنون total deadline را زیر قفل چک می‌کنند. helperهای داخلی تازه: `_total_over_locked()`، `_fire_total_locked()` (فقط فلگ + degrade مترها)، `_total_seconds_left_locked()`.
3. `StageMeter.attempts` (فیلد تازه در snapshot) — تعداد sendهای واقعی HTTP شامل retryها؛ `calls` همچنان شمارندهٔ منطقی رزروهاست (اعداد spec دست‌نخورده). `note_send()` روی متر gate را انجام می‌دهد؛ شمارش retry در `CallReservation` است تا transport و parse دو بار نشمارند. `elapsed_seconds` (پراپرتی عمومی) و `seconds_left()` هم اضافه شدند.
4. **لایهٔ ارسال آگاه به بودجه:** thread-local تازه `_call_reservation_local` با `set_call_reservation()`/`clear_call_reservation()` (هم‌الگوی `_retry_listener_local`). `ask_ai()` پیش از هر `Session.post`، اگر رزروی روی thread باشد: `note_send()` را صدا می‌زند (رد شدن یعنی `BudgetExceeded` پیش از باز شدن سوکت — **صفر HTTP پس از اتمام cap**) و timeout درخواست را به `min(TIMEOUT, seconds_left)` محدود می‌کند. بدون رزرو، رفتار دقیقاً مثل قبل است — CLI و تست‌ها هزینه‌ای نمی‌دهند.

**جایگاه در قرارداد مشترک:** مسیر quick از این لایه استفاده می‌کند (`proposal_engine.quick()` و `intake.quick_summary()` به‌جای `charge()` رزرو می‌سازند و در `try/finally` پاک می‌کنند) و مسیر execution (`modules/budget.py:StageBudget.wrap_ask`) نیز رزرو را روی thread می‌گذارد. سمت blueprint (`blueprint_store.Budget`) قرارداد take/refund خودش را دارد و در همین کارت دست نخورده — نقطهٔ اتصال بعدی تیم داخلی B. سمت لغو (poll پیش از charge/persist) در PB-01/PB-10 بسته می‌شود؛ قرارداد stop مشترک با RUN روی همین لایه سوار می‌شود.

## پیوست SELF-HEAL (۲۰۲۶-۱۰-۱۸ · PR #73 · merge d1db6d3cf)

> این پیوست توسط رگرسیون SELF-HEAL-011 به مستند بالا اضافه شد؛ شماره خطوط بر اساس commit پس از merge است و ممکن است با جدول اصلی جابه‌جا باشد.

| تغییر | جایگاه | قرارداد |
|---|---|---|
| زنجیرهٔ failover | `_fallbacks` (ماژول-سطح)، `_candidate()`، `set_fallbacks()`، `fallbacks()` | `use_config` اکنون `data["models"]` را هم می‌خواند: نرمال‌سازی URL (افزودن `/chat/completions`)، حذف ورودی‌های بی‌url/بی‌کلید، حذف تکراری‌ها و خودِ primary. `set_fallbacks` قرارداد عمومی همان پردازش برای فراخوان‌های دیگر است. |
| پیمایش کاندیدها | `ask_ai()` بازنویسی‌شده + `_send_one()` | قرارداد retry قدیمی عیناً به `_send_one` منتقل شد (reservation/timeout/backoff/429/رشد max_tokens). `ask_ai`: primary با بودجهٔ کامل، هر fallback با `min(2, retries)`؛ `_notify_retry("fallback", ...)` پیش از هر دست؛ fallbackِ پاسخگو با `configure()` به primary ارتقا می‌یابد (sticky برای بقیهٔ run). |
| پیام خطا | انتهای `ask_ai` | تک-اندپوینت: شیء exception اصلی عیناً (پیام تاریخی حفظ). چند-اندپوینت: `all N configured endpoints failed | url (model): ... || ...` — همهٔ کاندیدها نام‌برده. |
| تست‌ها | `tests/test_self_heal_provider_failover.py` | تقطیر زنجیره از models واقعی کاربر، handover، ارتقای sticky، نام‌بردن همهٔ اندپوینت‌ها در خطا، نُت listener. |

## به‌روزرسانی STATE — STANDARD-CAPS-012: Budget.standard کپ‌دار شد (2026-10-18)

> نویسنده: عامل A · PR: #74 (feat/standard-proposal-caps)

`Budget.standard()` دیگر telemetry-only نیست: `STANDARD_STAGE_LIMITS` (brief: یک کال منطقی/۱۸۰s؛ fill: بی‌سقف کال/۴۲۰s؛ audit: ۱۸۰s؛ repair: ۴۲۰s) و `STANDARD_TOTAL_SECONDS = 1500` — همان قرارداد reserve/charge/note_send حالت quick، این‌بار برای مراحل پروپوزال استاندارد. سقف کال عمداً فقط برای brief بسته است (زخمان واقعی زمانی بودند نه شمارشی) و مراحل بیرون پروپوزال (blueprint/build/...) بی‌سقف می‌مانند: مترشان فقط وقتی ساخته می‌شود که caller بخواهد و در `stage_limits` چیزی نمی‌یابد. ترکیب با failover خودترمیم (ردیف ۵۳): endpoint زنده جایگزین در همان بودجهٔ سقف‌دار می‌ماند و اگر همه مُرده باشند، سند دگریـدشدهٔ کامل تحویل می‌شود نه تعلیق بی‌پایان.

## شمارندهٔ fallbacks + clear — تکمیل اتحاد SELF-HEAL (PR #75، ۲۰۲۶-۱۰-۱۸)

`STATS["fallbacks"]` افزوده شد و هر دست‌دادنِ زنجیره (`index+1 < len(chain)`) علاوه بر `_notify_retry("fallback", ...)` با `_bump("fallbacks")` شمرده می‌شود — صفحهٔ تنظیمات حالا می‌تواند چند بارِ سوییچ واقعی را نشان دهد. `clear_fallbacks()` برای تغییر هویت caller و تست‌ها. نکتهٔ تست: ارتقای sticky پیاده‌سازی #73 در `_settings` سرریز بین‌تستی دارد — فیکسچر `clean_fallbacks` هر دو (زنجیره و primary) را ریست می‌کند.
