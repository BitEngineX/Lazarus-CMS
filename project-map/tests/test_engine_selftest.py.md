# مستند کامل فایل `tests/test_engine_selftest.py`

> تولیدشده در بازبینی عمیق ۴-عاملی LAZARUS · commit 00c699e · tag v5.13.3 · 2026-10-16

## ۱) شناسنامه

| ویژگی | مقدار |
|---|---|
| مسیر نسبی | `tests/test_engine_selftest.py` |
| تعداد خطوط واقعی | ۵۴ خط (`wc -l`) / آخرین سطر ۵۴ |
| حجم | ۱۹۶۲ بایت (`stat -c %s`) |
| نوع فایل | Python — ماژول pytest (تست) |
| جایگاه در پکیج | ریشهٔ `tests/`؛ پل pytest به خودآزمایی داخلی موتور (`lazarus.engine.test_runner`) |
| نقش یک‌خطی | ۶ لایهٔ آفلاین هارنس `test_runner` را درون-پروسس اجرا و «صفرِ چکِ ناموفق» را قفل می‌کند تا رگرسیون خودآزمایی موتور هم CI را قرمز کند (تسک T2.1، Issue #14). |

## ۲) جایگاه در معماری

این فایل پاسخ مستندشدهٔ تیم به یافتهٔ C2/MVP-1 گزارش‌های zone-2/zone-2-crosscheck است: هارنس `python -m lazarus.engine.test_runner --offline` («۲۲۱ چک»: JSON extraction، checkpointing بلوپرینت، قطعیت کامپایلر، رندر prompt، محصورسازی editor، گیت intake) تا پیش از این فقط با فراخوانی دستی اجرا می‌شد و CI در هر دو حالت سبز می‌ماند؛ docstring خط ۱–۱۴ همین شکاف و تلهٔ «تقارن فریبندهٔ ۲۲۱==۲۲۱» را توضیح می‌دهد. تستِ این فایل (`test_engine_selftest_layer` پارامتری‌شده روی ۶ لایه) توابع offline هارنس را مستقیماً (`getattr(tr, layer)()`) صدا می‌زند — نه به‌عنوان subprocess — و از خود `tr.results` (فهرست تاپل‌های `(name, ok, detail)` در test_runner.py:46) نتیجه را می‌خواند. صدا زنندهٔ این فایل فقط pytest است (از طریق `pyproject.toml` با testpaths=tests و step مربوطه در `.github/workflows/ci.yml`). مالکیت آن: **قرارداد «هر لایهٔ offline باید حداقل یک چک ثبت کند و هیچ چکی fail نشود»** به‌علاوهٔ ایزوله‌سازی خروجی هارنس به tmp_path.

## ۳) وابستگی‌ها

| واردشده | از کجا | دقیقاً برای چه |
|---|---|---|
| `contextlib` | stdlib | خط ۴۱: `redirect_stdout` برای قفل‌کردن خروجی چاپی هارنس در بافر |
| `io` | stdlib | خط ۴۰: `io.StringIO()` به‌عنوان بافر خروجی |
| `pytest` | pytest | خط ۳۳: `@pytest.mark.parametrize` |
| `lazarus.engine.test_runner as tr` | src | خط ۲۰: دسترسی به `LAYERS` (توابع)، `OUTPUT_DIR`، `results` |

بدون import از conftest و بدون fixture سفارشی؛ از `tmp_path` و `monkeypatch` بومی pytest استفاده می‌کند.

## ۴) ثابت‌ها و متغیرهای سطح ماژول

| نام | نوع | مقدار/پیش‌فرض | نقش و اثر |
|---|---|---|---|
| `LAYERS` | `list[str]` (خط ۲۳–۳۰) | `["test_offline", "test_blueprint_offline", "test_compiler_offline", "test_assembler_offline", "test_editor_offline", "test_intake_offline"]` | همان ۶ لایهٔ آفلاین که `main()` هارنس برای `--offline` به همین ترتیب اجرا می‌کند (کامنت خط ۲۲). ترتیب این لیست = ترتیب پارامتری‌شدن تست‌ها. تعریف توابع: test_runner.py:67 / 360 / 679 / 927 / 1089 / 1256. |

نکته: نام‌های آیتم‌ها با **نام توابع واقعی در `test_runner`** یکسان‌اند؛ `getattr(tr, layer)()` در خط ۴۲ روی همین توابلی می‌خورد که در src وجود دارند.

## ۵) کلاس‌ها و توابع

### ۵.۱) `test_engine_selftest_layer(layer, tmp_path, monkeypatch)` — خط ۳۴–۵۴

| نام | سناریو | گام‌ها | assertهای کلیدی | چه قراردادی قفل می‌شود |
|---|---|---|---|---|
| `test_engine_selftest_layer` (پارامتری روی ۶ مقدار `LAYERS`؛ یعنی ۶ کیس: `test_offline`, `test_blueprint_offline`, `test_compiler_offline`, `test_assembler_offline`, `test_editor_offline`, `test_intake_offline`) | اجرای درون-پروسسِ یک لایهٔ خودآزمایی موتور روی فسفر (scratch) موقت و شکست با نام و جزئیات خودِ هارنس اگر چکی مرد | ۱) `monkeypatch.setattr(tr, "OUTPUT_DIR", str(tmp_path))` — خط ۳۷: هر artifact اسکرچی هارنس (که زیر `OUTPUT_DIR` می‌نویسد؛ پیش‌فرض test_runner.py:44 = `tempdir/lazarus_engine_test_output`) به tmp_path اختصاصی همان تست می‌رود تا داخل `src/` چیزی باقی نماند. ۲) `tr.results.clear()` — خط ۳۹: پاک‌سازی state سراسری هارنس پیش از اجرا. ۳) خط ۴۰–۴۲: بافر `StringIO` + `redirect_stdout` + `getattr(tr, layer)()` — همهٔ چاپ‌های هارنس (از جمله گزارش‌های per-check) به بافر می‌رود و خروجی pytest تمیز می‌ماند. ۴) خط ۴۴: `checks = list(tr.results)` — snapshot چک‌های ثبت‌شده. ۵) خط ۴۵: `tr.results.clear()` دوباره — تمیزکاری برای تست بعدی. ۶) خط ۴۸: ساخت `failures` از تاپل‌های ناموفق با قالب `f"{name}: {detail}"`. | ① خط ۴۷: `assert checks` — لایه باید حداقل یک چک ثبت کند («produced no checks» یعنی هارنس بی‌اثر شده؛ تقارنِ فریبندهٔ «۲۲۱ در هر دو مجموعه» را نمی‌پذیرد). ② خط ۴۹–۵۴: `assert not failures` — هیچ چکی نباید fail شود؛ پیام خطا شامل تعداد (`{len(failures)} of {len(checks)}`)، تک‌تک نام چک‌های مرد با detail، و بخش `--- harness output ---` با محتوای بافر. | ① هر لایهٔ آفلاین `test_runner` درون pytest قابل‌اجرا و بدون خروجی فایل در src است. ② خروجی موفق لایه = ثبت حداقل یک چک در `tr.results` با هیچ `ok=False` ای. ③ `OUTPUT_DIR` متغیر قابل‌تزریق هارنس است (تست روی همین جنبهٔ قابل‌تزریق بودن تکیه دارد). ④ متن شمارنده‌ها و نام چک‌های هارنس، سطح خطای گزارش‌شده به CI است — رگرسیون هارنس با نام خودش دیده می‌شود. |

- **ورودی/خروجی/raises:** ورودی‌ها: `layer` (str از LAYERS)، fixtureهای `tmp_path` (Path) و `monkeypatch`. خروجی: None (تست). raises: `AttributeError` ضمنی اگر `LAYERS` نامی خارج از توابع `tr` داشته باشد؛ `AssertionError` در دو نقطهٔ ۴۷ و ۴۹.
- **عوارض جانبی:** تغییر موقت `tr.OUTPUT_DIR` (با monkeypatch خودکار بازگردانده می‌شود)، تخلیه/پرکردن/تخلیهٔ `tr.results` سراسری، نوشتن فایل‌های اسکرچ هارنس در tmp_path (پس از تست حذف می‌شود)، مصرف stdout به‌جای ترمینال.

## ۶) پوشش ترتیبی فایل

| خطوط | چه چیزی هست | چرا لازم است |
|---|---|---|
| ۱–۱۴ | docstring ماژول | تبیین انگیزهٔ وجودی: خودآزمایی ۲۲۱چکی که pytest هرگز اجرا نمی‌کرد؛ تلهٔ تقارن ۲۲۱==۲۲۱؛ قول «شکست با نام چک‌های خود هارنس» |
| ۱۵–۲۰ | importها | contextlib/io/pytest و ماژول هارنس `tr` |
| ۲۲–۳۰ | کامنت + `LAYERS` | قفل ترتیب و فهرست ۶ لایهٔ offline |
| ۳۱–۳۲ | سطر خالی | جداکننده |
| ۳۳ | دکوراتور parametrize | ۶ کیس خودکار از لیست |
| ۳۴–۳۷ | امضای تست + monkeypatch OUTPUT_DIR | ایزوله‌سازی فایل‌های اسکرچ |
| ۳۹–۴۵ | پاک‌سازی results / redirect stdout / اجرا / snapshot / پاک‌سازی | اجرای تمیز درون-پروسس |
| ۴۷ | assert non-empty checks | ضد «لایهٔ بی‌اثر» |
| ۴۸–۵۴ | ساخت failures + assert خالی بودن + پیام کامل | شکست آگاه‌کننده با نام چک‌ها و خروجی هارنس |

## ۷) بازبینی سخت‌گیرانه

1. **خط ۳۹/۴۵ — پاک‌سازی `tr.results` سراسری بدون نشست‌بندی:** اگر در آینده تست‌هایی موازی (`pytest-xdist`) یا تست‌های دیگری که `tr.results` را پر می‌کنند اضافه شوند، دو فراخوانی هم‌زمان روی یک list سراسری رقابت می‌کنند؛ این فایل خودش می‌تواند نتایج تست دیگری را تخلیه کند (هر دو `clear` در خط ۳۹ و ۴۵ بی‌قید کل لیست را می‌ریزند). امروز `tr.results` مصرف دیگری در tests ندارد، پس یافت نشدن خرابی فعلی است نه تضمین.

2. **خط ۴۲ — اجرای لایه‌ها مستقل از `main()` هارنس:** فهرست `LAYERS` دستی از `main()` کپی شده (کامنت خط ۲۲ «same six … in the same order»)؛ اگر لایهٔ هفتمی به `main()` اضافه شود این فایل **بی‌صدا از آن غافل می‌ماند** — هیچ assertی نمی‌تواند «فهرست LAYERS = لایه‌های main» را نگه دارد. تست برای خودش «تعداد چک» هم چکی نمی‌گذارد (بر خلاف روح docstring که تقارن فریبنده را نقد می‌کند).

3. **خط ۳۷ — تزریق رشته به‌جای Path:** `str(tmp_path)` جایگزین مقدار پیش‌فرض رشته‌ای `OUTPUT_DIR` می‌شود؛ سازگار با مصرف `os.path.join` در هارنس، ولی اگر هارنس روزی انتظار `Path` داشته باشد (و `.mkdir` صدا بزند) می‌شکند — جفت‌سازی نوع، قرارداد ضمنی است.

4. **خط ۴۱ — `redirect_stdout` فقط stdout را می‌گیرد؛** هر چک که به stderr چاپ کند یا `logging` تنظیم‌شده هارنس مستقیم به لاگ pytest می‌رود — مشکلی نیست ولی پیام خطای ۴۹–۵۴ فقط stdout را در اختیار می‌گذارد؛ اگر علت شکست در stderr باشد در گزارش CI دیده نمی‌شود.

5. **عدم محدودسازی زمان اجرا:** `test_compiler_offline` (test_runner.py:679) سنگین‌ترین لایه است؛ timeout ندارد — یک loop بی‌پایان آینده در هارنس، کل pytest session را می‌گیرد (CI بدون timeout مربوطه).

## ۸) اتصال‌ها

**چه کسانی این فایل را مصرف می‌کنند:** فقط runner pytest (غیرمستقیم از طریق `pyproject.toml` و `.github/workflows/ci.yml`). ارجاع‌های متنی: `prompts/agent-B.md:35` (T2.1 ✅)، `docs/TASKS.md:79` و `project-map/docs/TASKS.md.md:76/188`، `docs/reviews/zone-2-crosscheck.md:128/161`، و سه md موجود در project-map (`blueprint_stages.py.md:341`، `isa.py.md:243`، `assembler.py.md:383`).

**این فایل چه چیزهایی را مصرف می‌کند (Grep در src/):**
- `src/lazarus/engine/test_runner.py:44` — `OUTPUT_DIR` (تزریق‌شده در خط ۳۷)
- `src/lazarus/engine/test_runner.py:46` — `results` (پاک‌سازی/خواندن در ۳۹/۴۴/۴۵)
- `src/lazarus/engine/test_runner.py:50` — `results.append(...)` نقطهٔ تولید داده‌ای که این تست می‌خواند
- توابع لایه‌ها: `test_runner.py:67` (`test_offline`)، `:360` (`test_blueprint_offline`)، `:679` (`test_compiler_offline`)، `:927` (`test_assembler_offline`)، `:1089` (`test_editor_offline`)، `:1256` (`test_intake_offline`)

**جهت برعکس (src → این فایل):** صفر — src چیزی از tests نمی‌شناسد (بازتاب یافتهٔ C2 که حل‌شدهٔ آن همین فایل است).
