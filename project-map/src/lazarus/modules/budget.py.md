# مستند کامل فایل `src/lazarus/modules/budget.py`

> تولیدشده در بازبینی عمیق ۴-عاملی LAZARUS · commit 00c699e · tag v5.13.3 · 2026-10-16

## ۱) شناسنامه

| ویژگی | مقدار |
|---|---|
| مسیر کامل | `src/lazarus/modules/budget.py` |
| تعداد خطوط واقعی | ۱۷۶ (`wc -l` راستی‌آزمایی شد) |
| نوع فایل | Python (ماژول کتابخانه‌ای؛ thread-safe) |
| جایگاه در پکیج | `lazarus.modules` — زیرِ `toolchain.py` (مود quick) و `live_edit.py` |
| نقش یک‌خطی | سقف‌های سختِ «تعداد کال + ثانیهٔ دیواری» برای هر مرحله از build/edit در مود quick، با سنجش مصرف thread-safe، سقف‌دارکردن `ask` در سطح شبکه، گزارش degrade و تلمتریِ دقیقاً هم‌شکلِ spec |

قرارداد مبدا: `docs/fast-mode-spec.md` §2 — build ≤8 calls / 720s (سطر ۵)، runtime agent ≤4 calls / 240s (سطر ۶)، یک ویرایش چت ≤2 calls / 120s. اعداد در **این** فایل سخت‌کد نیستند؛ هر مصرف‌کننده خودش عددش را پاس می‌دهد (`toolchain.py:380` و `:325`، `live_edit.py:278`).

## ۲) جایگاه در معماری

این ماژول «کنتور مصرف» ناحیهٔ اجرا (Agent C) است و مکمل کلاس `Budget` موتور (ناحیهٔ Agent A در `engine/lib.py`) می‌باشد؛ مرز مالکیت در docstring (۱۲–۱۷) صریح است: شیء مشترک `Budget` متعلق به A است و تا ادغام FA، این ماژول سنجهٔ مصرفِ ناحیهٔ اجرا را فراهم می‌کند و `_from_engine()` (پیش‌بینی‌شده در docstring) روزی شیء A را تطبیق خواهد داد — «اختلاف قرارداد به issue می‌رود، نه به بازنویسی بی‌صدای فایل A». جایگاه عملیاتی: `_build_quick` یک `StageBudget("build", 8, 720)` می‌سازد و `ask` را با `wrap_ask` سقف‌دار به `Repair` می‌دهد (`toolchain.py:376-385`)؛ `_run_runtime_agent_quick` همین کار را با `(4, 240)` می‌کند (`toolchain.py:325-327`)؛ `live_edit` با `(MAX_CALLS, MAX_SECONDS)` ویرایش چت را می‌بندد (`live_edit.py:47,278-279,409`). فلسفهٔ اجرا (۱۹–۲۳): مرحله‌ای که بودجه‌اش تمام شده **نمی‌تواند** کال دیگری بزند چون `ask` پیچیده‌شده قبل از شبکه رد می‌کند؛ رد شدن با `lib.AIError` است چون repair همان را به‌عنوان «هیچ مدرکی دربارهٔ فایل» می‌شناسد — یعنی اتمام بودجه چیزی را بازنمی‌نشاند و فایلی را مقصر نمی‌کند (قراردادِ تطبیق‌یافته با `repair.py:436-448`). مود quick هیچ‌وقت کامل شکست نمی‌خورد؛ degrade می‌شود و `telemetry()` حسابِ صادقِ UI است (`toolchain.py:484`، `live_edit.py:409`).

## ۳) وابستگی‌ها

| واردشده | از کجا | دقیقاً برای چه |
|---|---|---|
| `annotations` (from __future__) | stdlib (خط ۲۶) | annotation دیرهنگام |
| `threading` | stdlib (خط ۲۸) | `threading.Lock` برای اتمیک‌کردن چک+افزایش مصرف (۵۵، ۹۹، ۱۰۷، ۱۱۷، ۱۵۸) |
| `time` | stdlib (خط ۲۹) | `time.monotonic()` برای ساعت دیواری مرحله (۵۴، ۶۵) — عمداً monotonic، مصون از پرش ساعت سیستم |
| `lib` | `..engine` (خط ۳۱) | فقط `lib.AIError` — نوع استثنای ردِ سقف، تا مصرف‌کنندگان موجود (repair و edit loop) بدون تغییر آن را بشناسند |

هیچ وابستگی به ماژول‌های هم‌سطح (`toolchain`/`live_edit`) ندارد — جهت وابستگی یک‌طرفه: آن‌ها این را import می‌کنند.

## ۴) ثابت‌ها و متغیرهای سطح ماژول

| نام | نوع | مقدار/پیش‌فرض | نقش و اثر |
|---|---|---|---|
| `NO_LIMIT` | `float` | `float("inf")` (خط ۳۴) | مقدار نگهبان برای مرحله‌های بدون سقف زمانی (بیشتر تست‌ها)؛ به `max_seconds` پیش‌فرض می‌رود؛ در `seconds_left` بدون محاسبه برمی‌گردد و `expired` را همیشه False نگه می‌دارد |
| کامنت ۱۶۹–۱۷۶ | — | (بدون ثابت) | «درز FA در یک جا»: `Budget` آژنت A مالک نهایی اعدادِ سقف و watchdog کل پایپ‌لاین است؛ سازنده‌های این ماژول روزی adapter خواهند شد؛ تا آن زمان اعداد از §2 سند spec است «تصمیم مالک، نه حدس» |

ثابت‌های عددی spec (۸/۷۲۰، ۴/۲۴۰، ۲/۱۲۰) در `toolchain.py` (QUICK_MAX_CALLS/SECONDS، QUICK_AGENT_*) و `live_edit.py` (MAX_CALLS/MAX_SECONDS) زندگی می‌کنند؛ این فایل عمومی است.

## ۵) کلاس‌ها و توابع

### کلاس `StageBudget` (خط ۳۷–۱۶۶)

> سقف‌های کال + ثانیهٔ یک مرحله، با تلمتریِ موردنیاز spec. نمونه‌سازی آن هیچ IO شبکه‌ای ندارد؛ فقط ساعت را شروع می‌کند.

#### صفات نمونه (جدول)

| صفت | نوع | مقدار اولیه | نقش |
|---|---|---|---|
| `stage` | `str` | آرگومان (خط ۴۷) | نام مرحله برای پیام‌های degrade و کلید telemetry |
| `max_calls` | `int` | `int(max_calls)` (۴۸) | سقف کال |
| `max_seconds` | `float` | `float(max_seconds)`، پیش‌فرض `NO_LIMIT` (۴۹) | سقف ثانیهٔ دیواری |
| `calls` | `int` | `0` (۵۰) | شمارندهٔ کال‌های خرج‌شده |
| `retries` | `int` | `0` (۵۱) | شمارندهٔ دورهای retry/repair (فقط گزارش؛ روی سقف اثر ندارد) |
| `_degraded` | `bool` (private) | `False` (۵۲) | آیا مرحله به fallback قاعده‌محور چرخیده |
| `_reasons` | `list[str]` (private) | `[]` (۵۳) | دلایل degrade، یکتا و به‌ترتیب ورود |
| `_started` | `float` | `time.monotonic()` در لحظهٔ ساخت (۵۴) | مبناي ساعت مرحله — **ساخت، نه اولین کال**؛ تأخیر میان ساخت و اولین مصرف هم از بودجه کم می‌شود |
| `_lock` | `threading.Lock` | `Lock()` (۵۵) | نگهبان `calls`/`retries`/`_degraded`/`_reasons` |

#### properties

| عضو | خط | قرارداد | منطق |
|---|---|---|---|
| `calls_left` | ۵۹–۶۱ | `int` | `max(0, max_calls - calls)` — هرگز منفی |
| `elapsed` | ۶۳–۶۵ | `float` | `time.monotonic() - _started` |
| `seconds_left` | ۶۷–۷۱ | `float` | اگر `max_seconds == NO_LIMIT` → همان inf؛ وگرنه `max(0.0, max_seconds - elapsed)` |
| `expired` | ۷۳–۷۵ | `bool` | `seconds_left <= 0.0` — با max_seconds=0 بلافاصله True (مصرف تستی `test_fastmode_fc.py:383`) |
| `exhausted` | ۷۷–۸۰ | `bool` | «هر دو سقف»: `calls_left <= 0 or expired` |
| `degraded` | ۸۲–۸۴ | `bool` | خواندن `_degraded` — بدون قفل (بخش ۷) |
| `reasons` | ۸۶–۸۸ | `list[str]` | کپی تدافعی `list(self._reasons)` — فراخوان نمی‌تواند داخل را جهش دهد |

#### متدها

**`__init__(self, stage: str, max_calls: int, max_seconds: float = NO_LIMIT) -> None`** (خط ۴۶–۵۵)
فقط انتساب و شروع ساعت؛ `int()`/`float()` تبدیل اجباری ورودی‌ها. بدون IO؛ raises ندارد (به‌جز TypeError عادی تبدیل).

**`spend(self, calls: int = 1) -> bool`** (خط ۹۲–۱۰۳)
ثبت `calls` خرج‌شده؛ False وقتی سقف اجازه نمی‌دهد. **چک و افزایش زیر یک قفل** هستند (۹۹) تا «مرحله‌ای که ask می‌زند و بعد عمل می‌کند» نتواند با thread دوم از سقف رد شود (docstring ۹۶–۹۸). شرط رد: `self.calls + calls > self.max_calls`. بدون اعتبارسنجی ورودی: `spend(0)` True و بی‌اثر؛ مقدار منفی می‌تواند شمارنده را کم کند (بخش ۷). مصرف‌کنندهٔ اصلی: `wrap_ask` (۱۴۴).

**`retry(self, count: int = 1) -> None`** (خط ۱۰۵–۱۰۸)
ثبت یک retry (یک دور repair، یک تلاش دوبارهٔ بازنویسی). زیر قفل؛ بدون سقف و بدون اعتبارسنجی — فقط تلمتری. مصرف‌کننده: `toolchain.py:296` (`budget.retry(used)` در `_quick_converge`).

**`degrade(self, reason: str) -> None`** (خط ۱۱۰–۱۲۱)
ثبت چرخش مرحله به fallback. زیر قفل: `_degraded = True`؛ متن = `str(reason or "").strip()`؛ فقط اگر غیرخالی **و تکراری نباشد** به `_reasons` اضافه می‌شود (۱۲۰ — dedupe). قرارداد (۱۱۴–۱۱۵): quick هرگز کامل شکست نمی‌خورد؛ «لیست degradations حساب صادقی است که UI نشان می‌دهد». مصرف‌کنندگان: خودِ wrap_ask (۱۳۸، ۱۴۵)، `toolchain.py:351/411/427/456/459`، `live_edit` (via wrapper خودش — ثبت در ۴۰۹ telemetry).

**`wrap_ask(self, ask)`** (خط ۱۲۵–۱۵۲)
یک callable هم‌شکل `ask_ai` که پس از اتمام مرحله رد می‌کند. `budget = self` (بستن در closure). `wrapped(prompt, system="", max_tokens=0, **kwargs)`:
1. **سقف زمان اول** — `budget.expired` → `degrade(f"{stage}: time ceiling ({max_seconds:.0f}s) reached before the call")` و `raise lib.AIError(f"the {stage} stage's {max_seconds:.0f}s ceiling is spent; no further calls")` (۱۳۷–۱۴۳).
2. **سقف کال دوم** — `not budget.spend(1)` → `degrade("...call ceiling (N) reached before the call")` و `AIError` مشابه (۱۴۴–۱۴۹).
3. وگرنه `return ask(prompt, system=system, max_tokens=max_tokens, **kwargs)` — کال زمانی که «زده می‌شود» شارژ شده، پیش از دانستن نتیجه (۱۳۲).
قرارداد رد (۱۲۹–۱۳۱): رد با `lib.AIError` است چون repair و edit loop آن را «کال انجام نشد» می‌گیرند — هیچ فایلی بازنمی‌نشیند و هیچ پروژه‌ای مقصر نمی‌شود. نکتهٔ معنایی: یک `wrapped` می‌تواند زیرش چند کال شبکه‌ای واقعی باشد (`lib.ask_ai` خودش retry با backoff دارد) — سقف این‌جا «کال مرحله» را می‌شمارد نه «درخواست HTTP» را. مصرف‌کنندگان: `toolchain.py:327/385`، `live_edit.py:279`، تست‌های `test_fastmode_fc.py:371/384`.

**`telemetry(self) -> dict`** (خط ۱۵۶–۱۶۶)
زیر قفل، خروجی: `{"stage": str, "calls": int, "retries": int, "seconds": round(elapsed, 1), "degraded": bool, "degradations": list(_reasons)}` — شکل spec به‌اضافهٔ کلید ششم `degradations`. مصرف‌کنندگان: `toolchain.py:484` (`result["telemetry"]`)، `live_edit.py:409`؛ تست شکل: `test_fastmode_fc.py:392-394` و `:341`.

### بخش پایانی ماژول (خط ۱۶۹–۱۷۶)
کامنت بلوکی «The FA seam, in one place» — نقشهٔ راه ادغام با `Budget` آژنت A: سازنده‌ها adapter می‌شوند؛ اختلاف قرارداد با issue؛ اعداد فعلی = §2 spec. هیچ کد اجرایی ندارد.

## ۶) پوشش ترتیبی فایل

| خطوط | چه چیزی هست | چرا لازم است |
|---|---|---|
| ۱–۱۰ | docstring: دو سقف هر مرحله (کال/ثانیه) + اعداد spec (۸/۷۲۰، ۴/۲۴۰، ۲/۱۲۰) و قاعدهٔ «تمام‌شدن هر کدام → fallback قاعده‌محور، نه شکست build» | قرارداد رفتاری ناحیهٔ اجرا |
| ۱۲–۱۷ | مرز مالکیت با `Budget` آژنت A (`engine/lib.py`) و وعدهٔ `_from_engine()`؛ «اختلاف قرارداد → issue» | حکمرانی دو-ناحیه‌ای؛ جلوگیری از بازنویسی بی‌صدای فایل A |
| ۱۹–۲۳ | فلسفهٔ enforcement صادق: ردِ pre-network با `lib.AIError` تا repair چیزی را بازنشان ندهد | پیوند قراردادی با repair.py:436-448 |
| ۲۶–۲۹ | importها: threading/time | قفل و ساعت |
| ۳۱ | `from ..engine import lib` | فقط `AIError` |
| ۳۳–۳۴ | `NO_LIMIT = inf` | نگهبان مرحله‌های بدون سقف زمان |
| ۳۷–۴۴ | docstring کلاس + ادعای شکل دقیق telemetry | قرارداد UI |
| ۴۶–۵۵ | `__init__` | ست سقف‌ها، صفرکردن شمارنده‌ها، شروع ساعت، قفل |
| ۵۷–۸۸ | هفت property state (calls_left/elapsed/seconds_left/expired/exhausted/degraded/reasons) | خوانش‌های امن و بی‌جهش از وضعیت |
| ۹۰–۱۰۳ | `spend` | اتمیک‌کردن چک+شارژ زیر قفل |
| ۱۰۵–۱۰۸ | `retry` | شمارندهٔ تلمتری دورهای دوباره |
| ۱۱۰–۱۲۱ | `degrade` | ثبت چرخش به fallback با dedupe دلیل |
| ۱۲۳–۱۵۲ | `wrap_ask` | سقف‌دارکردن ask: زمان → کال → اجرا؛ رد با AIError |
| ۱۵۴–۱۶۶ | `telemetry` | خروجی استاندارد گزارش برای UI و result بیلد |
| ۱۶۹–۱۷۶ | کامنت درز FA | نقشهٔ راه ادغام با Budget موتور |

پوشش: خط ۱ تا ۱۷۶، بدون شکاف.

## ۷) بازبینی سخت‌گیرانه

1. **budget.py:۱۴ — ارجاع docstring به تابعی که وجود ندارد:** `_from_engine()` («adapts A's object when it is importable») در هیچ‌جای این فایل (و کل ریپو) تعریف نشده است؛ کامنت ۱۶۹–۱۷۶ هم فقط از «سازنده‌ها adapter می‌شوند» می‌گوید. ادعای سازوکار ادغامِ ادغام‌نشده — کد مردهٔ مستنداتی؛ روز ادغام FA این docstring گمراه می‌کند.
2. **budget.py:۱۴۴–۱۵۰ — کالِ شکسته هم شارژ می‌شود:** `spend(1)` قبل از `ask(...)` انجام می‌شود؛ اگر `ask` استثنا بدهد (شبکه/کوتا — حتی اگر lib.ask_ai از قبل backoff زده باشد)، بودجه پس گرفته نمی‌شود؛ docstring عبارت «the call itself is charged when it is made» همین را می‌گوید اما معنایش «بدون refund در شکست» فقط ضمنی است. با سیگنال stop هم refund نداریم (برخلاف Budget موتور که refund دارد: `tests/test_stop_signal.py:106` «cancelled units must be refunded»). انتخاب طراحی قابل‌دفاع، اما ناهم‌گون با ناحیهٔ A.
3. **budget.py:۴۱–۴۳ و ۱۵۷ در برابر ۱۶۵ — شکل telemetry «دقیقاً» نیست:** docstring دو جا می‌گوید خروجی دقیقاً `{stage, calls, retries, seconds, degraded}` است؛ بدنه کلید ششم `degradations` را هم می‌دهد. تست‌ها با `>= set(...)` می‌سنجند (`test_fastmode_fc.py:341,394`) پس نمی‌شکنند، اما قراردادِ «exactly the shape the spec names» با واقعیت کد نمی‌خواند؛ مصرف‌کننده‌ای که سخت بسنجد می‌شکند.
4. **budget.py:۸۲–۸۴ — خوانش `_degraded` بدون قفل:** بقیهٔ خوانش‌های حساس یا زیر قفل‌اند (`telemetry`، `spend`) یا تدافعی کپی می‌شوند (`reasons`)؛ `degraded` بدون قفل می‌خواند. در CPython خواندن bool اتمیک است و اثر عملی ندارد، ولی نقض دیسیپلین خود فایل است. جزئی.
5. **budget.py:۹۲–۱۰۳ — `spend` بدون اعتبارسنجی:** `spend(0)` True و بی‌اثر؛ `spend(-n)` شمارنده را کم می‌کند و سقف را دور می‌زند (فراخوان داخلی فقط `spend(1)` می‌زند، پس امروز بی‌خطر — گیت نه‌گانه‌ی API برای فراخوان آینده). جزئی/قراردادی.
6. **budget.py:۵۴ — ساعت از لحظهٔ ساخت شروع می‌شود نه اولین مصرف:** فاصلهٔ ساخت StageBudget تا اولین کال (مثلاً SSR و publishهای قبل در `_build_quick`) از بودجهٔ ۷۲۰ ثانیه‌ای کم می‌شود. شاید عمدی («wall-clock مرحله»)، اما در هیچ‌جای فایل مستند نشده — نامشخص.
7. **budget.py:۱۳۶ — امضای wrapped: `max_tokens=0` پیش‌فرض:** اگر `ask` زیرین معنای 0 را «بدون سقف» نداند و 0 را literal بفرستد، رفتار به پیاده‌سازی `lib.ask_ai` وابسته است؛ همچنین kwargs اضافی بی‌صدا عبور می‌کنند. قرارداد شکل ask در این فایل مستند نشده. ملاحظاتی.
8. **budget.py:۱۰۵–۱۰۸ — `retries` بدون سقف:** فقط برای گزارش است اما می‌تواند بی‌مرز رشد کند (لیست `_reasons` هم بی‌سقف است، با dedupe). در طولانی‌ترین مرحله‌ها جزیی. جزئی.
9. **هم‌نامی مفهومی با `lib.Budget`:** دو سیستم سنجش موازی در ریپو وجود دارد (`Budget` موتور با meter/snapshot/watchdog در `tests/test_quick_mode.py` و `StageBudget` این فایل)؛ واسط‌ها متفاوت‌اند (`charge`/`snapshot` در برابر `spend`/`telemetry`) و فقط واژهٔ degrade مشترک است (`intake.py:669` و `proposal_engine.py:1189` meter خودشان را degrade می‌کنند). ریسک سردرگمی نگهداری — خود docstring مرز را توضیح می‌دهد اما دو API زنده می‌ماند. بدهی فنی ثبت‌شده.
10. **TODO/FIXME در کد:** یافت نشد.

## ۸) اتصال‌ها

**چه کسانی این فایل را مصرف می‌کنند** (Grep در `src/` و `tests/`):
- `src/lazarus/modules/toolchain.py:296` — `budget.retry(used)` در `_quick_converge` (شمارش دور repair).
- `src/lazarus/modules/toolchain.py:317,325-327,351` — `_run_runtime_agent_quick`: import موضعی `from . import budget as budget_module`، `StageBudget("runtime_agent", QUICK_AGENT_MAX_CALLS, QUICK_AGENT_MAX_SECONDS)`، `capped_ask = stage.wrap_ask(ask)`، `stage.degrade(...)` در خطای عامل.
- `src/lazarus/modules/toolchain.py:376-385` — `_build_quick`: `StageBudget("build", QUICK_MAX_CALLS, QUICK_MAX_SECONDS)`؛ `Repair(project, ask=budget.wrap_ask(ask), job=job, ...)` — سقفِ سختِ همهٔ کال‌های repairِ quick همین‌جا بسته می‌شود.
- `src/lazarus/modules/toolchain.py:411,427,456,459` — degradeهای مسیر quick (SSR، import، smoke، استارت سرور).
- `src/lazarus/modules/toolchain.py:484` — `"telemetry": budget.telemetry()` در خروجی build quick.
- `src/lazarus/modules/live_edit.py:47,278-279,409` — ویرایش چت: `StageBudget("edit", MAX_CALLS, MAX_SECONDS)` + `wrap_ask` + `telemetry()`.
- هم‌پوشانی واژگانی (نه import): `engine/intake.py:669` و `engine/proposal_engine.py:1189` — `meter.degrade(...)` از `lib.Budget` ناحیهٔ A با همین فعل.
- `tests/test_fastmode_fc.py:26` (import ماژول)، `:364-394` — سه تست مستقیم: رد بعد از سقف کال (۳۶۷–۳۷۷)، رد بعد از سقف زمان با `max_seconds=0.0` (۳۸۰–۳۸۹)، شکل telemetry (۳۹۲–۳۹۴)؛ `:334-341` تلمتری build واقعی quick؛ `:456/:507` سقف‌های live_edit.
- `tests/test_quick_mode.py` — پوشش `lib.Budget` موتور (سیستم مکمل، نه این فایل)؛ `tests/test_quick_stage_notes.py:68-116` — `_FakeBudget` جایگزین lib.Budget (قرارداد duck-type موتور).
- `tests/test_fast_mode_ui.py` — مصرف UI از telemetry/degraded (مثلاً ۱۷۹–۱۸۶ پیام «سقف repair پر شد»).
- سند مبدا: `docs/fast-mode-spec.md` §2 (سطرهای ۵، ۶ و edit loop) — اعداد سقف‌ها.

**این فایل چه چیزهایی را مصرف می‌کند** (باز):
- `engine.lib.AIError` (خط ۳۱؛ تنها نماد مصرفی) — قراردادِ «ردِ سقف = همان استثنای AI» که `repair.py:436-448` و حلقهٔ edit به آن تکیه دارند.

---

## به‌روزرسانی STATE — کارت ۰: ادغام در قرارداد موتور (2026-10-16)

> نویسنده: عامل STATE (تیم بیرونی ۲) · PR: agent/state/budget-contract

`StageBudget` دیگر سیستم موازی نیست؛ adapter نازک روی `engine.lib.Budget`/`StageMeter` است (یافته‌های CORE-PERSIST-005/006). سطح عمومی کلاس عوض نشد (`spend`/`retry`/`degrade`/`wrap_ask`/`telemetry`/properties) — `toolchain` و `live_edit` جابه‌جا نشدند. تغییرات درونی: `spend()` به `lib.Budget.reserve_call()` تفویض می‌شود (False = BudgetExceeded خورده شده)، `degrade`/`reasons`/`degraded`/`calls`/`retries` از متر موتور خوانده می‌شوند، `wrap_ask()` پس از رزرو، `lib.set_call_reservation()` را روی thread می‌گذارد تا تلاش‌های فیزیکی ask_ai متر و گیت شوند و timeout HTTP به ثانیه‌های باقی‌ماندهٔ stage محدود شود. `telemetry()` کلید `attempts` (sendهای فیزیکی) را افزودنی اضافه کرد؛ شکل spec دست‌نخورده. تفاوت ظریف: elapsed اکنون از `_meter.start()` هنگام ساخت می‌آید (قبلاً `_started` محلی).
