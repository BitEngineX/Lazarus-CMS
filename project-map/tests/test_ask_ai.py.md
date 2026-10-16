# مستند کامل فایل `tests/test_ask_ai.py`

> تولیدشده در بازبینی عمیق ۴-عاملی LAZARUS · commit 00c699e · tag v5.13.3 · 2026-10-16

## ۱) شناسنامه

| ویژگی | مقدار |
|---|---|
| مسیر | `tests/test_ask_ai.py` |
| تعداد خطوط واقعی | ۱۲۵ (خط ۱ تا ۱۲۵) |
| حجم | ۴۵۷۰ بایت |
| نوع فایل | Python — ماژول تست pytest، کاملاً بدون شبکه |
| جایگاه در پکیج | لایهٔ تست هستهٔ lib؛ تنها جای سوت که قرارداد request/response با گیت‌وی مدل **مستقیم** (نه از مسیر web/motor) سنجیده می‌شود |
| نقش یک‌خطی | قفل‌کردن قرارداد retry در `lib.ask_ai`: پاسخ خالیِ ناشی از truncate بودن (finish_reason="length") باید سقف توکن را رشد دهد و تلاش مجدد کند، پاسخ از هر فیلدی که گیت‌وی نوشت خوانده شود (`reasoning`/`reasoning_content`)، و endpoint ساکت نهایتاً fail closed شود |

docstring (۱–۱۵): موتور روی یک مدل استدلالی رایگان می‌چرخد که از همان سهمیهٔ پاسخ، فکر هم می‌کند؛ سهمیهٔ کوچک یعنی پاسخ mid-thought قطع و خالی برمی‌گردد — «همان شکستی که audit پروپوزال را روی مدلی که در واقع کار می‌کرد "empty content" گزارش کرد». این تست‌ها فیکس را پین می‌کنند: رشد بودجه به‌جای ارسال مجدد همان کالِ شکسته، خواندن از فیلد درست، و شکستِ بسته برای endpoint واقعاً لال. «هیچ HTTPای اینجا رخ نمی‌دهد: `lib._session` با یک فیک اسکریپت‌شده جایگزین شده».

## ۲) جایگاه در معماری

این فایل در لایهٔ تست، تابع `lib.ask_ai` (lib.py:259-408) را قفل می‌کند — هستهٔ کالِ همهٔ موتورها (proposal/blueprint/compiler) — با جانشین‌سازی `lib._session` (۲۳۷–۲۴۲) و بی‌اثرکردن `time.sleep`. قراردادهایی که مالکیت می‌کند: (۱) رشد `max_tokens` دوبرابری تا سقف `MAX_OUTPUT_TOKENS=16000` فقط وقتی `finish_reason=="length"` یا نامشخص است (lib.py:393-398)؛ (۲) ترتیب خواندن `content → reasoning_content → reasoning` (۳۷۷–۳۸۵؛ رفع باگ «رشتهٔ خالی موفق شمرده می‌شد»)؛ (۳) fail closed با AIError شامل «empty content» پس از رسیدن به سقف (۴۰۱/۴۰۸)؛ (۴) پاسخ نرمال هیچ تغییری در بودجه نمی‌دهد (۳۲۱ فقط بازنویسی). فراخوان‌شده‌ها: فقط pytest/CI؛ هیچ چیز از src/tests آن را import نمی‌کند (سشن و web فقط رفتاری وابسته‌اند). اجرا آفلاین است: FakeSession هیچ سوکتی باز نمی‌کند و خود endpoint با `lib.configure` استاب می‌شود.

## ۳) وابستگی‌ها

| واردشده | از کجا | دقیقاً برای چه |
|---|---|---|
| `pytest` | pytest (خط ۱۶) | fixture autouse (۶۶) و `pytest.raises` (۱۱۳) |
| `lib` | `lazarus.engine` (خط ۱۸) | `lib.configure`/`lib.reset_stats` (۶۹–۷۰)، `lib.time.sleep` (استاب ۷۱)، `lib._session` (استاب ۷۷)، `lib.ask_ai` (۸۹/۹۸/۱۰۳/۱۱۴/۱۲۴)، `lib.AIError` (۱۱۳)، `lib.MAX_OUTPUT_TOKENS` (۱۱۹) |

## ۴) ثابت‌ها و متغیرهای سطح ماژول

| نام | نوع | مقدار/پیش‌فرض | نقش و اثر |
|---|---|---|---|
| (متغیر ماژولی) | — | — | **هیچ** — هیچ انتسابی در سطح ماژول نیست؛ دو کلاس جانشین، یک helper، یک fixture و پنج تابع تست. پین‌های عددی (۲۰۰۰/۴۰۰۰/۸۰۰۰/۱۶۰۰۰) داخل بدنهٔ تست‌ها هستند |

## ۵) کلاس‌ها و توابع

### ۵.۱ کلاس‌ها و helperها (fixture کامل)

| نام (خط) | امضا | نقش و جزئیات |
|---|---|---|
| `FakeResponse` (۲۱–۲۸) | `(payload, status_code=200)` | جانشین `requests.Response`: صفت‌های `_payload`، `status_code`، `text = str(payload)` (برای مسیرهای خطای متنی lib)؛ متد `json()` همان payload |
| `FakeSession` (۳۱–۴۹) | `(script)` | «فهرست پاسخ‌های اسکریپت‌شده را پخش می‌کند و بدنهٔ هر request را ثبت می‌کند»: `_script=list(script)`، `requests=[]` |
| `FakeSession.post` (۳۸–۴۵) | `(url, headers, json, timeout)` | **snapshot** بدنه با `dict(json)` (کامنت ۳۹–۴۲: ask_ai یک دیکشنری payload را بازمی‌استفاده و `max_tokens` را درجا بازنویسی می‌کند — نگهداشتن مرجع همهٔ requestها را با مقدار نهایی نشان می‌داد؛ requests دیکشنری را لحظهٔ کال serialize می‌کند پس کپی همان چیزی است که روی سیم رفت)؛ سپس `assert self._script` با پیام «more requests than scripted responses» و `return self._script.pop(0)` |
| `FakeSession.budgets` (property، ۴۷–۴۹) | `-> list[int]` | `[r["max_tokens"] for r in self.requests]` — قرائت سقف هر تلاش |
| `_reply` (۵۲–۶۳) | `(content=None, reasoning=None, reasoning_content=None, finish_reason="stop")` | سازندهٔ پاسخ OpenAI-مانند: message فقط با فیلدهای داده‌شده؛ خروجی `FakeResponse({"choices":[{"message":..., "finish_reason":...}]})` |
| `_endpoint` (fixture، autouse، ۶۶–۷۲) | `(monkeypatch)` | «کلیدی که گارد ask_ai را رد کند و بدون خواب واقعی بین تلاش‌ها»: `lib.configure(url="http://stub/v1", key="test-key", model="stub")`؛ `lib.reset_stats()`؛ `monkeypatch.setattr(lib.time, "sleep", lambda *_: None)`؛ سپس yield (teardown خودکار monkeypatch) |
| `_script` (۷۵–۷۸) | `(monkeypatch, *replies) -> FakeSession` | session می‌سازد و `lib._session → lambda: session` می‌بندد؛ همان session را برمی‌گرداند تا تست‌ها `budgets` بخوانند |

### ۵.۲ تست‌ها

| نام (خط) | سناریو | گام‌ها | assertهای کلیدی | چه قراردادی قفل می‌شود |
|---|---|---|---|---|
| `test_empty_from_truncation_grows_the_budget_and_succeeds` (۸۱) | شکست گزارش‌شده: خالی + finish_reason "length" نباید فقط همان را دوباره بفرستد | اسکریپت دو پاسخ: `_reply(content="", finish_reason="length")` سپس `_reply(content='{"contradictions": []}', finish_reason="stop")`؛ `lib.ask_ai("audit this", max_tokens=2000)` | خروجی دقیق `'{"contradictions": []}'`؛ `session.budgets == [2000, 4000]` («تلاش دوم با سقف بزرگ‌تر رفت، نه همان سقفِ شکسته») | رشد دوبرابری بودجه روی truncate (lib.py:395-398) و بازنویسی in-place در تلاش بعد (۳۲۱) — قرارداد «رشد، نه تکرار» |
| `test_reasoning_field_is_read_when_content_is_empty` (۹۶) | گیت‌وی‌هایی که فقط `reasoning` می‌فرستند | اسکریپت `_reply(content="", reasoning="the verdict")`؛ `lib.ask_ai("hi")` | خروجی `"the verdict"` | زنجیرهٔ خواندن `content → reasoning_content → reasoning` (lib.py:382-385) — باگ قدیمی: مقایسه با None، رشتهٔ خالی موفق شمرده می‌شد (کامنت ۳۷۸–۳۸۱) |
| `test_reasoning_content_field_is_read_when_content_is_empty` (۱۰۱) | گیت‌وی‌هایی که فقط `reasoning_content` می‌فرستند | همان با `reasoning_content="the verdict"` | خروجی `"the verdict"` | نیمهٔ دیگر زنجیره: نام فیلد per-gateway است و هر دو پیش از تسلیم امتحان می‌شوند |
| `test_a_mute_endpoint_fails_closed_after_growing_to_the_ceiling` (۱۰۶) | مدلی که با هر سقفی جواب نمی‌دهد باز هم خطاست | اسکریپت ۵ پاسخ خالی/length؛ `pytest.raises(lib.AIError)` دور `lib.ask_ai("hi", max_tokens=2000, retries=4)` | `"empty content" in str(caught.value)`؛ `session.budgets == [2000, 4000, 8000, 16000, 16000]` («۲۰۰۰→۴۰۰۰→۸۰۰۰→۱۶۰۰۰، سپس تلاش آخر سقف را نگه می‌دارد»)؛ `session.budgets[-1] == lib.MAX_OUTPUT_TOKENS` | fail closed (lib.py:400-401/407-408) و شرط توقف رشد (`token_budget < MAX_OUTPUT_TOKENS`) — ۵ تلاش برای retries=4 (range(retries+1)، خط ۳۱۱)؛ پیام نهایی در سقف بدون پسوند «grew budget» (۴۰۱) |
| `test_a_normal_answer_never_touches_the_budget` (۱۲۲) | پاسخ سالم هیچ رشدی نمی‌خواهد | اسکریپت `_reply(content="hello")`؛ `lib.ask_ai("hi", max_tokens=4096)` | خروجی `"hello"`؛ `session.budgets == [4096]` | مسیر خوش: فقط یک کال، بودجهٔ caller دست‌نخورده — «Captured in a local so a grow does not leak into the caller's value» (lib.py:290-292) |

## ۶) پوشش ترتیبی فایل

| خطوط | چه چیزی هست | چرا لازم است |
|---|---|---|
| ۱–۱۵ | docstring ماژول | داستان مدل استدلالی رایگان + قید «هیچ HTTPای اینجا رخ نمی‌دهد» |
| ۱۶ | `import pytest` | fixture و raises |
| ۱۸ | `import lib` | تنها هدف آزمون |
| ۲۱–۲۸ | `FakeResponse` | جانشین پاسخ با text و json |
| ۳۱–۴۹ | `FakeSession` + property `budgets` | پخش اسکریپت + snapshot بدنه + قرائت سقف‌ها |
| ۵۲–۶۳ | `_reply` | سازندهٔ پاسخ با فیلدهای اختیاری |
| ۶۶–۷۲ | fixture autouse `_endpoint` | configure استاب + reset_stats + بی‌خوابی |
| ۷۵–۷۸ | `_script` | نصب session ساختگی روی lib._session |
| ۸۱–۹۳ | تست رشد و موفقیت | [2000, 4000] + خروجی درست |
| ۹۶–۹۸ | تست فیلد reasoning | نیمهٔ اول زنجیرهٔ خواندن |
| ۱۰۱–۱۰۳ | تست فیلد reasoning_content | نیمهٔ دوم زنجیره |
| ۱۰۶–۱۱۹ | تست fail closed | منحنی رشد تا سقف + پیام خطا |
| ۱۲۲–۱۲۵ | تست پاسخ نرمال | تک‌کال با بودجهٔ دست‌نخورده |

پوشش ۱ تا ۱۲۵ بدون شکاف.

## ۷) بازبینی سخت‌گیرانه

1. **خط ۷۱ (پچ سراسری ضمنی):** `monkeypatch.setattr(lib.time, "sleep", ...)` روی خودِ ماژول سراسری `time` می‌نویسد (lib.time همان time است، نه ماژول محلی) — در طول هر تست، هر `time.sleep` دیگری در پروسه (حتی از threadهای دیگر) هم بی‌اثر می‌شود. محدوده با monkeypatch بازمی‌گردد، اما اگر تست‌ها روزی موازی شوند یا کد دیگری هم‌زمان sleep بخواهد، این پچ پهن‌تر از قصد است.
2. **خط ۱۱۰ (شرط رشد، پوشش ناقص):** فقط شاخهٔ `finish == "length"` تست شده؛ دو شاخهٔ دیگرِ همان شرط — `finish` خالی/غایب (رشد می‌کند) و `finish == "stop"` با محتوای خالی (رشد نمی‌کند و فوراً به پیام «empty content» بدون رشد می‌رسد) — بی‌تست‌اند؛ یک endpoint ساکتِ با finish="stop" منحنی بودجهٔ متفاوتی دارد که قفل نشده.
3. **خط ۴۴–۴۵ (نیمهٔ گم‌شدهٔ گارد اسکریپت):** «بیشتر از پاسخ‌های اسکریپت‌شده» گرفته می‌شود اما «کمتر» نه — اگر ask_ai در یک سناریو زودتر از اسکریپت تسلیم شود، پاسخ‌های مصرف‌نشده بی‌سروصدا می‌مانند و تنها assertهای budgets جلویشان را می‌گیرند (که در تست فعلی هست، ولی گارد کلی نیست).
4. **خطوط ۸۱–۹۳ و ۱۰۶–۱۱۹ (پین‌های عددی بدون ثابت مشترک):** منحنی [2000,4000,8000,16000,16000] و ضریب ۲ هم‌زمان به دو ثابت lib (`MAX_OUTPUT_TOKENS` و منطق `min(*2)`) گره است؛ فقط سقف با `lib.MAX_OUTPUT_TOKENS` مقایسه می‌شود و ثابت شروع (2000) هر بار دستی تکرار شده — تغییر فرمول رشد (مثلاً ×۳) هر دو assert را می‌شکند (عمداً، اما دو-جای تعریف‌شده).
5. **خطوط ۸۹/۱۲۴ (بازگشت بدون strip در assert):** خروجی دقیق رشته مقایسه می‌شود؛ اگر lib روزی پیش‌فرض دیگری برای strip/نرمال‌سازی بگذارد، رشتهٔ `{"contradictions": []}` با فاصلهٔ داخلی سالم است اما این تست نرمال‌سازی را هم‌زمان قفل می‌کند بدون آنکه قراردادش باشد (lib.py:385 strip می‌کند).
6. **خط ۶۹ (حالت دائمی configure):** `lib.configure` وضعیت سراسری ماژول lib را برای همهٔ تست‌های بعدی در همان پروسه می‌گذارد؛ reset_stats هست اما reset وضعیت endpoint نیست — برای ماژول‌های تست دیگر بی‌اثر است چون هر کدام خودش configure می‌کند، ولی ترتیب‌وابستگی پنهان در سطح پروسه باقی است.
7. TODO / کد مرده / ریسک امنیتی: **یافت نشد** (FakeSession شبکه‌ای باز نمی‌کند؛ `http://stub/v1` فقط رشته است).

## ۸) اتصال‌ها

**چه چیزهایی این فایل را مصرف می‌کنند؟** با Grep در `src/` و `tests/`: هیچ فایلی `test_ask_ai` را import یا ارجاع نمی‌کند؛ اجرا از طریق pytest/CI (رفتارش در `session.py.md` به‌عنوان تست غیرمستقیم لایهٔ سشن ذکر شده — ارجاع متنی، نه import).

**این فایل چه چیزهایی را مصرف می‌کند؟**
- `src/lazarus/engine/lib.py` — `ask_ai` (۲۵۹–۴۰۸؛ حلقهٔ ۳۱۱، رشد ۳۹۵–۳۹۸، زنجیرهٔ فیلد ۳۸۲–۳۸۵، fail ۴۰۱/۴۰۷–۴۰۸)، `_session` (۲۳۷–۲۴۲؛ هدف استاب)، `AIError` (۲۳۳)، `MAX_OUTPUT_TOKENS` (۱۹۱)، `MAX_RETRIES` (۱۸۴؛ پیش‌فرض که تست با retries=4 صریح از آن عبور می‌کند)، `configure`/`credentials`، `reset_stats`/`STATS` (۱۹۴)، `time` (هدف پچ ۷۱).
- هم‌خانوادهٔ تست: `test_retry_visibility.py` (منحنی backoff و لیسنر retry — مکمل این فایل از سمت 429/timeout) و `test_runner_hygiene.py` (برچسب AI-DEPENDENT نمرهٔ مدل‌محور).
- مصرف‌کنندگان رفتاری `ask_ai`: هر سه موتور (proposal/blueprint/compiler) و از آن‌ها سشن/وب — هر تغییر این قرارداد تمام زنجیره را لمس می‌کند؛ به همین دلیل این فایل «تنها جای بازرسی مستقیم قرارداد request/response» است.
