# مستند کامل فایل `tests/test_retry_visibility.py`

> تولیدشده در بازبینی عمیق ۴-عاملی LAZARUS · commit 00c699e · tag v5.13.3 · 2026-10-16

## ۱) شناسنامه

| ویژگی | مقدار |
|---|---|
| مسیر | `tests/test_retry_visibility.py` |
| حجم | ۳۱۱ خط / ۱۲٬۸۸۰ بایت (wc -l و stat در commit 00c699e) |
| نوع | ماژول تست pytest رگرسیونی (آفلاین؛ HTTP با دوبل `_Response`، خواب‌ها ثبت می‌شوند نه سپری) |
| جایگاه در پکیج | `tests/` — قفل قرارداد «زنده‌بودن در حین انتظارِ retry» در سه درز: `lib.ask_ai`، خط گام Job، و ترجمهٔ فارسی خطا/دکِرید |
| نقش یک‌خطی | اثبات اینکه «چیزی که مالک در حین انتظار یک کال مدل می‌خواند» صادقانه، فارسی و بی‌حرکت‌نکردن شمارنده‌هاست |

docstring فایل (۱–۱۹) گزارش مالکِ علیه 5.13.2 را روایت می‌کند: build دقیقاً روی «`build · 0/26 · 0 INIT_BACKEND bootstrap.backend.app`» دقیقه‌ها بی‌حرکت مانده بود — گیر نکرده بود، منتظر HTTP 429هایی بود که `ask_ai` در سکوت تحمل می‌کرد — و وقتی مرده بود، خطای خام انگلیسی با JSON ارائه‌دهنده به چت رسیده بود. سه درز پین شده: (۱) announce همهٔ خواب‌های retry به listener thread-local، بدون double-sleep بعد از 429 و بدون خواب بعد از تلاش آخر؛ (۲) یادداشت انتظار روی خط گامِ job بدون حرکت شمارنده‌ها و پاک‌شدن با گام بعدی؛ (۳) خطای محدودیت نرخ به‌صورت یک جملهٔ فارسی صادقانه با ساعت داخلش.

## ۲) جایگاه در معماری

این فایل روی مرزِ سه لایه می‌ایستد: `src/lazarus/engine/lib.py` (`ask_ai` 259–408، listener thread-local 200–231، `AIError` 233)، `src/lazarus/modules/jobs.py` (`retry_note` 117–128، `snapshot` 137–154، `Registry._retry_listener` 191–214 و `_run` 273–290) و دو مترجم فارسی (`src/lazarus/web/app.py:_friendly_error` 342–392 و `src/lazarus/modules/session.py:_quick_reason_fa` 1104–1145 + `_short_call_error` 1083–1101). زنجیرهٔ واقعی این‌گونه بسته می‌شود: `Registry._run` روی ترد worker لیسنر ثبت می‌کند (jobs.py:275)، `ask_ai` قبل از هر خواب retry به همان لیسنرِ thread-local خبر می‌دهد (lib:318 و 354)، job یادداشت را روی `now` می‌نشاند و snapshot پلر آن را می‌خواند؛ در مرگِ کال، پیام خام یا از `_friendly_error` ترجمه می‌شود یا در حبابِ degrade نقشهٔ quick با `_quick_reason_fa` فارسی می‌شود. صدا زنندهٔ فایل فقط runner pytest است (`ci.yml` گام `pytest -q`)؛ هیچ importکننده‌ای ندارد. مالکیتش «تجربهٔ خواندنیِ انتظار» است: نه شمارنده‌ها (آن مالک `test_session`/`test_stop_signal`)، نه مکانیکِ retry به‌خودی‌خود، بلکه دیده‌شدنِ آن.

## ۳) وابستگی‌ها

| واردشده | از کجا | دقیقاً برای چه |
|---|---|---|
| `time` (خط ۲۰) | stdlib | `time.time`/`time.monotonic` واقعی داخل دوبل `lib.time` (۸۰) و poll حلقه‌های انتظار job (۱۸۱، ۳۰۳) |
| `SimpleNamespace` (خط ۲۱) | stdlib `types` | ساختن دوبل ماژول `time` با `sleep` ثبت‌کننده (۷۹–۸۰) |
| `pytest` (خط ۲۳) | pytest | `@pytest.fixture` و `pytest.raises` |
| `lib` (خط ۲۵) | `src/lazarus/engine/lib.py` | سوژهٔ گروه ۱: `ask_ai` + نقاط پچ `credentials`/`_session`/`time` + `set_retry_listener`/`clear_retry_listener` |
| `AIError` (خط ۲۶) | همان | نوع استثنای مورد انتظار و ورودی `_friendly_error` |
| `jobs, session as S` (خط ۲۷) | `src/lazarus/modules/` | `jobs.Job`/`jobs.Registry`/`jobs.RUNNING/DONE` و `S._quick_reason_fa` و (در تست آخر) `S.Session`/`S.PROPOSAL_REVIEW`/`S.lib`/`S.proposal_engine`/`S.blueprint_engine` |
| `_friendly_error` (خط ۲۹) | `src/lazarus/web/app.py:342` | سوژهٔ گروه ۳ — import از لایهٔ وب داخل تست موتورِ محض، عمدی: قرارداد در مرزِ کاربر است |

## ۴) ثابت‌ها و متغیرهای سطح ماژول

| نام | نوع | مقدار/پیش‌فرض | نقش و اثر |
|---|---|---|---|
| `RAW_429` (خطوط ۱۹۴–۱۹۵) | str | `'failed after 5 attempts: HTTP 429: {"error":{"message":"Rate limit exceeded","type":"rate_limit_error"}}'` | رکوردِ دقیقِ مرگِ `ask_ai` بعد از MAX_RETRIES=4 (lib:184، پیام lib:408)؛ ورودی مشترک گروه‌های ۳ و ۴ |
| `_Response` (۳۲–۴۲) | کلاس | `__init__(status, text="", payload=None, headers=None)` → `status_code/text/_payload/headers`؛ `json()` در نبود payload `ValueError("no body")` | دوبل `requests.Response` |
| `_FakeSession` (۵۶–۶۴) | کلاس | `post(url, **kwargs)` → `responses.pop(0) if len(responses) > 1 else responses[0]` | «Pops the next scripted response per call; the last one repeats» — آخرین پاسخ تکرار می‌شود تا سناریوی «همهٔ تلاش‌ها 429» بی‌نهایت‌پذیر باشد |
| `FakeConfig` (۲۵۱–۲۵۶) | کلاس | `base_dir`، `output_dir=base/"output"`، `data={"api": {...}}` | همان دوبل `test_stop_signal.py:28` — برای تست sessionِ گروه ۴ |
| (ثابت دیگر) | — | — | یافت نشد — helperهای `_ok`/`_limited` تابع‌اند (بخش ۵) |

## ۵) کلاس‌ها و توابع

۱۲ تابع تست در ۴ گروه + ۳ کلاس دوبل + ۲ helper + ۵ fixture (۳ فراگیر و ۲ انتهای فایل). قالب اجباری: «نام | سناریو | گام‌ها | assertهای کلیدی | چه قراردادی قفل می‌شود».

### ۵.۰) helperها و fixtureها

| نام | خط | شرح کامل |
|---|---|---|
| `_Response` | ۳۲–۴۲ | دوبل پاسخ HTTP (جدول ۴) |
| `_ok(text="ok")` | ۴۵–۴۷ | `_Response(200, payload={"choices":[{"message":{"content":text}}]})` — شکل استاندارد OpenAI-compat |
| `_limited(headers=None)` | ۵۰–۵۳ | `_Response(429, text='{"error":{...rate_limit_error}}', headers=headers)` |
| `_FakeSession` | ۵۶–۶۴ | دوبل `requests.Session` (جدول ۴) |
| `listener` (fixture) | ۶۷–۷۲ | `lib.set_retry_listener(lambda *args: seen.append(args))`؛ `yield seen`؛ teardown همیشه `lib.clear_retry_listener()` — ثبت‌کنندهٔ عریانِ چارچوپل `(kind, try_no, total, wait)` |
| `sleeps` (fixture) | ۷۵–۸۱ | `monkeypatch.setattr(lib, "time", SimpleNamespace(sleep=waits.append, time=time.time, monotonic=time.monotonic))` — خواب‌ها فوری و ثبت‌شده می‌شوند؛ زمان‌سنج واقعی حفظ می‌شود |
| `endpoint` (fixture) | ۸۴–۹۲ | `install(responses)`: `lib.credentials` → `("http://stub/v1/", "key", "model")` و `lib._session` → `_FakeSession(responses)`؛ fake را برمی‌گرداند |
| `config`/`registry` (fixtureها) | ۲۵۹–۲۶۶ | `FakeConfig(tmp_path)` و `jobs.Registry()` خصوصی — فقط برای تست پایانی گروه ۴ |

### ۵.۱) گروه «ask_ai speaks» (خطوط ۹۵–۱۳۹)

| نام | سناریو | گام‌ها | assertهای کلیدی | چه قراردادی قفل می‌شود |
|---|---|---|---|---|
| `test_rate_limit_retries_are_announced` (۱۰۰–۱۱۰) | دو 429 سپس موفقیت؛ هر دو انتظار به لیسنر می‌رسند، دومی با Retry-After ارائه‌دهنده | ۱) `endpoint([_limited({"Retry-After": "7"}), _limited(), _ok()])` ۲) `listener`+`sleeps` فعال ۳) `lib.ask_ai("hello")` | خروجی `== "ok"`؛ `listener == [("rate_limit",2,5,7.0), ("rate_limit",3,5,12.0)]`؛ `sleeps == [7.0, 12.0]` («exactly one sleep per retry, not the generic curve stacked on top») | قرارداد announce (lib:351–356): kind=`rate_limit`، try_no=tلاش بعدی، total=۵ (MAX_RETRIES=4+1، lib:184)، wait=خوابِ واقعی؛ احترام به `Retry-After` (lib:346–348، clamp 60) و فرمول 429 ساده `2^attempt*5+2` (lib:350)؛ «the 429 wait IS the backoff» — فقط یک sleep |
| `test_the_final_attempt_sleeps_for_nothing` (۱۱۳–۱۲۱) | همهٔ تلاش‌ها 429: raise بلافاصله بعد از مرگِ آخر، بدون دقیقهٔ مردهٔ خواب | ۱) `endpoint([_limited()])` (آخرین پاسخ تکرار می‌شود) ۲) `pytest.raises(AIError, match="failed after 5 attempts")` ۳) شمارش sleeps و listener | `AIError` با الگوی «failed after 5 attempts» (lib:408)؛ `len(sleeps) == 4` («attempt five must not wait for a retry that never comes»)؛ همهٔ رکوردهای listener از kind `rate_limit` | گارد `attempt < retries` قبل از sleep (lib:351–356) — «never sleeps after the final attempt»؛ ۵ تلاش، فقط ۴ خواب |
| `test_other_failures_keep_the_generic_backoff` (۱۲۴–۱۳۱) | 5xx ساعت نیست؛ curve عمومی با نام صادقانه `server` | ۱) `endpoint([_Response(500, text="boom"), _ok()])` ۲) `ask_ai` | `== "ok"`؛ `len(listener) == 1`؛ `(kind, try_no, total) == ("server", 2, 5)`؛ `len(sleeps) == 1` | شاخهٔ 5xx (lib:337–339/358) → kind=`server`؛ backoff عمومی `min(2**attempt,20)+jitter` (lib:314–319) — مقدار wait عمداً assert نمی‌شود چون jitter تصادفی است |
| `test_without_a_listener_nothing_changes` (۱۳۴–۱۳۹) | CLI و selftest لیسنر ندارند: رفتار دقیقاً مثل قبل، بدون هزینهٔ telemetry | ۱) `endpoint([_limited(), _ok()])` — بدون fixture `listener` ۲) `ask_ai` | `== "ok"`؛ `sleeps == [7.0]` («the plain-429 backoff (2^0*5+2), once») | مسیر `fn is None → return` در `_notify_retry` (lib:224–226): ثبت‌نکردن لیسنر نه رفتار را عوض می‌کند نه خوابی اضافه می‌سازد |

### ۵.۲) گروه «the job line carries the note» (خطوط ۱۴۲–۱۸۶)

| نام | سناریو | گام‌ها | assertهای کلیدی | چه قراردادی قفل می‌شود |
|---|---|---|---|---|
| `test_retry_note_rides_the_step_line_without_moving_counters` (۱۴۷–۱۶۵) | یادداشت انتظار روی خط گام سوار می‌شود، شمارنده‌ها را تکون نمی‌دهد و گام بعدی پاکش می‌کند | ۱) `jobs.Job("build", label="build")` ۲) `plan(3)` ۳) `step("0 INIT_BACKEND bootstrap.backend.app")` ۴) `retry_note("⏳ محدودیت نرخ API — تلاش 2 از 5 · صبر 12 ثانیه")` ۵) snapshot ۶) `step("1 INIT_MODELS core.models")` ۷) `at(2, "2 VERIFY backend")` + `retry_note("still waiting")` | `snap["now"] == "0 INIT_BACKEND bootstrap.backend.app · ⏳ محدودیت نرخ API — تلاش 2 از 5 · صبر 12 ثانیه"`؛ `snap["done"]==0 and snap["total"]==3` («a wait is not progress»)؛ `"⏳" not in snapshot()["now"]` («the next step clears the note»)؛ `now == "2 VERIFY backend · still waiting"`؛ `done == 2` | قرارداد `retry_note` (jobs.py:117–128): ترکیب در `now` بدون حرکت `done`؛ پاک‌سازی توسط `step`/`at` بعدی (jobs.py:89/109 `_note=""`)؛ کارکرد روی هر دو مسیر شمارش `step()` و `at()` |
| `test_a_registry_job_announces_retries_on_its_line` (۱۶۸–۱۸۶) | سیم‌کشی واقعی: کار روی ترد رجیستری، لیسنر thread-local همان‌جا fire می‌شود و snapshot پلر انتظار را نشان می‌دهد | ۱) `endpoint([_limited({"Retry-After": "9"}), _ok()])` ۲) `registry = jobs.Registry()` ۳) `work(job)` که `{"response": lib.ask_ai("hello"), "status": "done"}` برمی‌گرداند ۴) `registry.start("build", work, label="build")` ۵) poll تا ۵۰۰×۱۰ms | `job.state == jobs.DONE`؛ snapshot `now` شامل «محدودیت نرخ API»، «تلاش 2 از 5» و «صبر 9» | زنجیرهٔ کامل: `Registry._run` لیسنر روی ترد worker ثبت می‌کند (jobs.py:275)؛ `Registry._retry_listener` چارچوپل را به جملهٔ فارسی «⏳ {label} — تلاش {n} از {total} · صبر {w} ثانیه» ترجمه می‌کند (jobs.py:201–213)؛ چون `step()` هرگز صدا نشده، `now` خالی است و یادداشت تنها می‌ایستد (snapshot jobs.py:140–142) — thread-local بودن یعنی ask_aiِ ترد دیگر دست‌نخورده |

### ۵.۳) گروه «the failure speaks one language» (خطوط ۱۸۹–۲۱۲)

| نام | سناریو | گام‌ها | assertهای کلیدی | چه قراردادی قفل می‌شود |
|---|---|---|---|---|
| `test_friendly_error_names_the_rate_limit` (۱۹۸–۲۰۲) | خطای خام 429 (رشته، مثل پیام job شکست‌خورده) به یک جملهٔ فارسی با ساعت ترجمه می‌شود | `_friendly_error(RAW_429)` | «محدودیت نرخ» در خروجی؛ «صبر کنید» در خروجی؛ `"{" not in message` («the provider's JSON dump stays in the log») | شاخهٔ رشته‌ای `_friendly_error` (app.py:385–391): تشخیص `http 429`/`rate limit`/`rate_limit` → جملهٔ ثابت «محدودیت نرخ سرویس هوش مصنوعی (HTTP 429)… صبر کنید… «ادامه» بگویید» |
| `test_friendly_error_names_the_rate_limit_exception` (۲۰۵–۲۰۷) | همان خطا در پوشش `AIError` | `_friendly_error(AIError(RAW_429))` | «محدودیت نرخ» و «429» در خروجی | شاخهٔ استثنایی (app.py:352–362): تشخیص 429 داخل `str(AIError)` قبل از جملهٔ عمومی |
| `test_friendly_error_leaves_other_failures_alone` (۲۱۰–۲۱۲) | خطاهای ناشناخته خرابکاری نمی‌شوند | ۱) `_friendly_error("an ordinary failure")` ۲) `_friendly_error(AIError("connection refused"))` | اولی عیناً به همان رشته برمی‌گردد؛ دومی شامل «دسترس نیست» | قرارداد رفتار بی‌غرض: رشتهٔ معمولی whole (تا سقف برش ۲۰۰ — app.py:392)؛ AIError غیر-429 → جملهٔ عمومی «سرویس هوش مصنوعی در دسترس نیست…» (app.py:361–362) |

### ۵.۴) گروه «the quick blueprint's degrade ledger, in one language» (خطوط ۲۱۵–۳۱۱)

| نام | سناریو | گام‌ها | assertهای کلیدی | چه قراردادی قفل می‌شود |
|---|---|---|---|---|
| `test_quick_reason_patterns_translate` (۲۲۰–۲۳۵) | هر الگوی دفترچهٔ degrade موتور، به فارسیِ خواندنی | شش فراخوانی `S._quick_reason_fa` روی رکوردهای کانونی انگلیسی موتور | «بودجهٔ 420 ثانیه‌ای تمام شد»؛ «سهمیهٔ 3 فراخوانی تمام شد»؛ «محدودیت نرخ گرفت»؛ «به درخواست شما متوقف شد»؛ «دروازهٔ سریع با 2 خطا»؛ «3 صفحه بیش از سقف بود» | جدول ترجمهٔ `session._quick_reason_fa` (src: 1104–1145): seconds budget / call budget / rate limiting / stopped by request / quick gate failed / pages dropped — هر الگوی تولیدشده در `blueprint_engine.py:535/540` و خانواده پوشش دارد |
| `test_the_call_error_inside_a_reason_is_summarized` (۲۳۸–۲۴۸) | خطای کالِ تو در تو داخل یک reason باید یک عبارت فارسی کوتاه شود | ۱) `fa("no usable map after 2 call(s): " + RAW_429)` ۲) `fa("no usable map after 1 call(s): request timed out")` ۳) `fa("some future reason the engine invented")` | «پس از 2 فراخوانی نقشهٔ قابل‌استفاده نیامد» + «محدودیت نرخ API (429)»؛ `"{" not in out` («the JSON dump never reaches a chat bubble»)؛ «پایان مهلت پاسخ»؛ ناشناخته عیناً بازمی‌گردد («travels as-is, not mangled») | ترکیب `_quick_reason_fa` (src: 1128–1131) با `_short_call_error` (src: 1083–1101): 429→«محدودیت نرخ API (429)»، timed out→«پایان مهلت پاسخ»، HTTP nnn→«خطای HTTP nnn»، unknown→برش ۸۰ کاراکتر؛ شاخهٔ fallback «unknown travels as-is» (src: 1145) |
| `test_the_degraded_quick_message_is_one_language` (۲۶۹–۳۱۱) | «چت مالک، کلمه‌به‌کلمه»: جملهٔ فارسی که خط لاگ انگلیسی داخلش نبود | ۱) `quick_outcome` استاب با `degraded=True` و دو reason (seconds budget + no usable map با RAW_429) ۲) `projects.get/set_current` ۳) پچ `S.lib.has_key`/`load_proposal`/`S.blueprint_engine.quick_blueprint` ۴) `Session(config, registry=registry)` با `state=PROPOSAL_REVIEW` ۵) `handle("بله")` (مسیر quick چون build_depth تنظیم نشده → پیش‌فرض quick، session.py:660–662) ۶) poll تا پایان job | `job.state == jobs.DONE`؛ response شامل «بودجهٔ 420 ثانیه‌ای تمام شد» و «محدودیت نرخ API (429)»؛ `"filled from the templates" not in response`؛ `"{" not in response`؛ `job.snapshot()["error"] == ""` | پیام `blueprint_quick_degraded` (src: 154–158: «نقشهٔ فنی آماده شد، اما با تکمیل قاعده‌محور از قالب‌های پیش‌فرض: {pages} صفحه — چون {reasons}…») + پیوستن فارسیِ reasons با «؛ » (src: 741–744) + degrade = طراحی است نه خطا (`error==""`، `DONE` نه `FAILED`؛ src: 726–753) — دِیگرِ دو-زبانه بودن حباب چت (باگ گزارش‌شدهٔ مالک) بسته است |

## ۶) پوشش ترتیبی فایل

| خطوط | چه چیزی هست | چرا لازم است |
|---|---|---|
| ۱–۱۹ | docstring: روایت 5.13.2 («build · 0/26 …» بی‌حرکت) و سه درزِ پین‌شده | منشأ چهار گروه تست |
| ۲۰–۲۳ | importهای `time`/`SimpleNamespace`/`pytest` | دوبل ماژول زمان و ابزار تست |
| ۲۵–۲۹ | importهای `lib`/`AIError`/`jobs`/`session`/`_friendly_error` | سوژه‌های سه لایه |
| ۳۲–۴۲ | کلاس `_Response` | دوبل پاسخ HTTP بدون شبکه |
| ۴۵–۴۷ | `_ok` | پاسخ موفق استاندارد |
| ۵۰–۵۳ | `_limited` | پاسخ 429 با بدنهٔ JSON ارائه‌دهنده |
| ۵۶–۶۴ | `_FakeSession` | اسکریپت پاسخ‌های متوالی؛ آخرین تکرار |
| ۶۷–۷۲ | fixture `listener` | ثبت/پاک‌سازی لیسنر thread-local |
| ۷۵–۸۱ | fixture `sleeps` | تبدیل خواب به رکورد |
| ۸۴–۹۲ | fixture `endpoint` | سیم‌کشی credentials/session ساختگی |
| ۹۵–۹۷ | کامنت عنوان گروه «ask_ai speaks» | سرفصل |
| ۱۰۰–۱۱۰ | تست announce با Retry-After | یک sleep در هر retry + چارچوپل کامل |
| ۱۱۳–۱۲۱ | تست بی‌خوابیِ تلاش آخر | گارد attempt<retries |
| ۱۲۴–۱۳۱ | تست backoff عمومی برای 5xx | kind=`server` با curve عمومی |
| ۱۳۴–۱۳۹ | تست بی‌لیسنر | رفتار خنثی CLI/selftest |
| ۱۴۲–۱۴۴ | کامنت عنوان گروه «the job line carries the note» | سرفصل |
| ۱۴۷–۱۶۵ | تست retry_note روی Job مستقیم | ترکیب/پاک‌سازی/عدم حرکت شمارنده |
| ۱۶۸–۱۸۶ | تست زنجیرهٔ کامل Registry→ask_ai→snapshot | thread-local روی ترد worker + ترجمهٔ فارسی |
| ۱۸۹–۱۹۱ | کامنت عنوان گروه «the failure speaks one language» | سرفصل |
| ۱۹۴–۱۹۵ | ثابت `RAW_429` | رکورد مشترک مرگ ask_ai |
| ۱۹۸–۲۰۲ | `_friendly_error` رشتهٔ 429 | حذف JSON از حباب |
| ۲۰۵–۲۰۷ | `_friendly_error` استثنای AIError | شاخهٔ استثنایی |
| ۲۱۰–۲۱۲ | `_friendly_error` خطاهای دیگر | عدم خرابکاری |
| ۲۱۵–۲۱۷ | کامنت عنوان گروه «the quick blueprint's degrade ledger…» | سرفصل |
| ۲۲۰–۲۳۵ | ترجمهٔ ۶ الگوی ledger | هر رکورد دکِرید موتور |
| ۲۳۸–۲۴۸ | خلاصهٔ خطای تو‌درتو + ناشناخته | `_short_call_error` + fallback |
| ۲۵۱–۲۵۶ | کلاس `FakeConfig` | دوبل config برای تست session |
| ۲۵۹–۲۶۶ | fixtureهای `config`/`registry` | بستر تست پایانی |
| ۲۶۹–۳۱۱ | تست پیام degrade یک‌زبانه | زنجیرهٔ کامل session→quick→حباب فارسی |

پوشش ۱→۳۱۱ کامل و بدون شکاف است.

## ۷) بازبینی سخت‌گیرانه

- **تست ۶ (۱۶۸–۱۸۶) به بقای `_note` بعد از `_finish` تکیه می‌کند:** `_finish` (jobs.py:161–177) فقط `now` را خالی می‌کند و `_note` را پاک نمی‌کند؛ snapshotِ job تمام‌شده بنابراین هنوز «⏳ …» را در `now` دارد و assertهای ۱۸۵–۱۸۶ دقیقاً از همین رفتار پس از DONE تغذیه می‌کنند. اگر کسی «تمیزکاری» کند و `_note` را در `_finish` خالی کند، این تست می‌شکند؛ اگر نه، snapshotِ jobهای تمام‌شده تا ابد یادداشت انتظارِ کهنه را نمایش می‌دهند (UI فعلاً `now` را برای job تمام‌شده نادیده می‌گیرد) — یک وابستگی ضمنی دو-جهته بین تست و job که هیچ‌کدام صریحش نکرده‌اند.
- **خط ۱۱۹–۱۲۰ — continuation داخل رشتهٔ پیام:** `"...for a retry that \` + newline + `never comes"` کل whitespace تورفتگی خط بعد را داخل متنِ پیامِ assert نگه می‌دارد (پیام شکست فقط کثیف می‌شود، نه fail نادرست). nit تمیزکاری.
- **خط ۱۳۴ — پارامتر `monkeypatch` بی‌مصرف:** در امضای `test_without_a_listener_nothing_changes` آمده ولی بدنه استفاده نمی‌کند (به `sleeps` fixture داخلی است که monkeypatch می‌کند). nit.
- **خط ۲۷۷ — re-import تابعی:** `from lazarus.modules import projects, session as S` داخل `test_the_degraded_quick_message_is_one_language` در حالی که `session as S` سر-فایل (۲۷) وارد شده — سایه‌زنی بی‌ضرر ولی مرده.
- **تست ۳ (۱۲۴–۱۳۱) مقدار خواب `server` را اصلاً قفل نمی‌کند:** به‌خاطر jitter تصادفی (lib:317) قابل‌assert قطعی نیست، ولی این یعنی curve عمومی (`min(2**attempt,20)`) هیچ تست مستقیمی ندارد؛ فقط وجودِ یک sleep و نام kind قفل شده.
- **پوشش‌نیافتگی‌های ask_ai:** clamp `Retry-After`>60 (lib:348)، `Retry-After` غیر-رقمی (lib:347→فرمول)، رشد `token_budget` روی پاسخ خالی (lib:395–402)، خطای 4xx غیر-429 که فوری raise می‌شود (lib:360–363)، و شاخهٔ «لیسنر معیوب نباید کال را بشکند» (lib:227–230) — همه بی‌تست. تست‌های این فایل فقط شاخه‌های 429/5xx/موفق را می‌زنند.
- **وابستگی متنی:** assertهای فارسی («محدودیت نرخ»، «تلاش 2 از 5»، «صبر 9») به رشته‌های exact در jobs.py:201–213 و app.py:385–391 بسته‌اند — تغییر لحن فارسی تست‌ها را می‌شکند؛ deliberate (خودِ قرارداد «چه چیزی خوانده می‌شود» این رشته‌هاست) ولی شکنندگی متنیِ آگاهانه است.
- **کد مرده / ریسک امنیتی / رفلاک:** کد مرده واقعی یافت نشد (موارد فوق nit استایل‌اند). poll حلقه‌های ۱۷۸–۱۸۱ و ۳۰۰–۳۰۳ با سقف ۵ ثانیه و poll ۱۰ms ریسک flake عملاً ناچیز ولی صفر نیست (CI بسیار کند → assert `state == DONE` می‌شود).

## ۸) اتصال‌ها

**چه فایل‌هایی این فایل را مصرف می‌کنند:** هیچ importکننده‌ای در src/ و tests/ ندارد (Grep «test_retry_visibility» خارج از خودش خالی است)؛ مصرف‌کنندهٔ واقعی runner pytest است (`ci.yml` گام `pytest -q`). در worklog پروژه‌مپ، این فایل هم‌خانوادهٔ قفل‌های تجربهٔ کاربر (session/stop/web) است.

**این فایل چه چیزهایی را مصرف می‌کند:** `src/lazarus/engine/lib.py` (`ask_ai` 259–408 با شاخه‌های 429/5xx/timeout/network/empty؛ `set_retry_listener`/`clear_retry_listener`/`_notify_retry` 200–231؛ `AIError` 233؛ نقاط پچ `credentials` 160 و `_session` 237 و ماژول `time`؛ ثابت `MAX_RETRIES=4` 184)، `src/lazarus/modules/jobs.py` (`Job.retry_note` 117، `snapshot` 137، `step/at` 83–109، `Registry.start/_run/_retry_listener` 191–290، ثابت‌های state 43–46)، `src/lazarus/web/app.py` (`_friendly_error` 342–392)، `src/lazarus/modules/session.py` (`_quick_reason_fa` 1104–1145، `_short_call_error` 1083–1101، `_run_blueprint` مسیر quick 691–753، `_MESSAGES.blueprint_quick_degraded` 154–158، `Session.handle` 378) و `src/lazarus/modules/projects.py` (`get`/`set_current`). خواهران مرتبط: `tests/test_stop_signal.py` (سیم‌کشی `should_stop`/`registry` خصوصی با همان الگو) و `tests/test_session.py` (رفتار عمومی session).
