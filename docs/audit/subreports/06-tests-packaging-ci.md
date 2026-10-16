# ممیزی مستقل ناحیهٔ ۶ — آزمون‌ها، بسته‌بندی و مهندسی تحویل

**دامنه:** `tests/*.py`، `pyproject.toml`، `.github/workflows/ci.yml`، `README.md`، `CONTRIBUTING.md` و مستندات سطح اول `docs/`.

**روش:** کد اجرایی و آزمون‌های فعلی مستقیماً خوانده شدند؛ گزارش‌های پیشین فقط به‌عنوان سرنخ استفاده شدند و هیچ یافته‌ای صرفاً بر مبنای آن‌ها ثبت نشده است. آزمون‌ها با Python 3.12 و یک `HOME` ایزوله اجرا شدند؛ هیچ فایل محصولی تغییر نکرد.

## خلاصهٔ اجرایی

| وضعیت | تعداد | نکتهٔ اصلی |
|---|---:|---|
| Critical | ۰ | — |
| High | ۲ | یک قفل امنیتی پس از رفع با `xfail` غیرسخت عملاً CI را کور می‌کند؛ و تحویل سایت تولیدی در چند مسیر با آزمونِ اجرا نشده «سبز» می‌شود. |
| Medium | ۳ | یک تست چرخهٔ پردازش ناپایدار است؛ ساخت/وابستگی‌ها تکرارپذیر نیستند؛ و CI خودِ artifact قابل‌انتشار را نصب یا smoke-test نمی‌کند. |
| Low | ۱ | نسخه و baseline آزمونِ مستندات با کد/اجرای فعلی هم‌خوان نیست. |

**نتیجه:** کنترل‌های آفلاین و امنیتی متعددی وجود دارد و wheel فعلی سالم ساخته شد، اما «سبزی CI» هنوز معادل **قفل رگرسیون امنیتی** یا **artifact/سایت قابل‌تحویلِ آزموده‌شده** نیست. دو نقص High باید پیش از اتکا به CI برای انتشار یا تحویل سایت AI-generated رفع شوند.

---

## یافته‌های تأییدشده

### TDC-01 — High — قفل regression برای خروج کلید API عملاً fail-open است

**محل دقیق**

- `tests/test_web_security.py:102-106` — تست `test_active_key_never_sent_to_attacker_url` با `@pytest.mark.xfail(..., strict=False)` علامت خورده است.
- `src/lazarus/web/app.py:973-1024`، به‌خصوص `:997-1002` — پیاده‌سازی فعلی قبل از `requests.post` مقصد کلید را با `_key_destination_error` رد می‌کند.
- کنترل مثبت مرتبط: `tests/test_web.py:542-555` برای URL‌ِ HTTP راه‌دور یک آزمون عادی (غیر-`xfail`) دارد.

**شواهد / بازتولید**

دستور زیر روی درخت فعلی اجرا شد:

```bash
python -m pytest -q \
  tests/test_web_security.py::test_active_key_never_sent_to_attacker_url \
  -rXx --disable-warnings
```

خروجی `1 xpassed` بود و **کد خروجی ۰** داشت. `XPASS` نشان می‌دهد که محافظ فعلی واقعاً اعمال شده، اما به سبب `strict=False`، اگر در آینده خط `:1000-1002` حذف یا تضعیف شود، همان تست به `XFAIL` تبدیل می‌شود و CI نیز با کد صفر ادامه می‌دهد. بنابراین آزمون در حالتِ لازم برای کشف regression امنیتی عمداً خطا را نمی‌شکند.

**مسیر اجرایی و پیش‌شرط**

پس از یک regression در اعتبارسنجی مقصد، یک مدیر authenticated می‌تواند `/api/test-model` را با URL کنترل‌شده فراخوانی کند؛ fallback در `app.py:979-981` می‌تواند کلید active را انتخاب کند و سپس `requests.post` در `:1007-1014` آن را ارسال کند. تنها پیش‌شرط نقص، باقی‌ماندن marker غیرسخت در تست است؛ نیازی به خراب بودن فعلی کد نیست.

**اثر**

یک آسیب‌پذیری با پیامد افشای credential مدل/API می‌تواند دوباره وارد شود اما CI سبز بماند. این به‌ویژه خطرناک است چون marker هنوز علت قدیمی «فیکس هنوز merge نشده» را نوشته، در حالی که مسیر محافظ فعلی وجود دارد و تست XPASS است.

**راهکار عملی**

1. marker `xfail` را حذف کنید تا آزمون باید PASS شود؛ برای این مورد `strict=True` جایگزین کافی نیست، زیرا marker صریحاً `strict=False` دارد.
2. همان سناریوی fallback کلید active به URL مهاجم را به یک تست اجباری و مستقل نگه دارید؛ تست معمولی `test_web.py` مکمل خوبی است، نه جایگزین این سناریوی دقیق.
3. در CI، XPASS را به‌عنوان شکست policy کنید یا دست‌کم خروجی XPASS را fail کنید تا markerهای منقضی‌شده کشف شوند.

---

### TDC-02 — High — build می‌تواند آزمون‌های سایت تولیدی را اجرا نکرده ولی آن را «موفق» منتشر کند

**محل دقیق**

- `src/lazarus/modules/runtime.py:431-454`
  - `:432-437`: نبود venv یا نبود `backend/tests` را با `Step(..., True, ...)` موفق می‌داند.
  - `:441-454`: اگر `pytest` در venv نباشد و نصب آن ناموفق شود، `Step("tests", True, "pytest could not be installed; skipping the suite")` برمی‌گرداند.
- `src/lazarus/modules/toolchain.py:761-766` — در build استاندارد خروجی `run_tests` به‌عنوان check تحویل ثبت می‌شود.
- `src/lazarus/modules/toolchain.py:789-792` — چون `Step.ok` همچنان `True` است، `publish`، `runtime.start` و `smoke_probe` اجرا می‌شوند.
- `src/lazarus/modules/toolchain.py:431-434,447-465` — در مسیر `quick` خودِ کد این no-op را «for the record» می‌نامد، اما سپس با publish/serve می‌تواند `ok=True` برگرداند.
- شکاف آزمون: تنها ارجاع موجود در suite به `run_tests` در `tests/test_runtime_repair.py:938-953` یک جایگزین ساختگی برای آزمون repair cascade است؛ هیچ تستی برای سه پاسخ fail-open `runtime.run_tests` وجود ندارد.

**شواهد / بازتولید**

یک probe ایزوله، `venv_python` را به یک interpreter ظاهراً موجود و هر دو دستور `pytest --version` و `pip install pytest` را ناموفق کرد. خروجی واقعی تابع چنین بود:

```text
step.ok= True
step.detail= pytest could not be installed; skipping the suite
commands= [<python> -m pytest --version,
           <python> -m pip install --disable-pip-version-check pytest]
```

این همان شاخهٔ `runtime.py:441-454` است، نه یک برداشت از comment. مسیر no-venv نیز مستقل از آن با `ok=True` برمی‌گردد.

**مسیر اجرایی و پیش‌شرط**

- **standard:** backend import می‌شود، اما venv فاقد `pytest` است و PyPI/index/proxy قطع است یا نصب pytest شکست می‌خورد؛ یا درخت تولیدشده اصلاً `backend/tests` ندارد. `converge("tests", ...)` یک Step سبز دریافت می‌کند، `all(s.ok ...)` برقرار می‌ماند و build منتشر/serve می‌شود.
- **quick:** طراحی no-venv همین وضعیت را به no-op تبدیل می‌کند؛ بنابراین حتی وجود آزمون‌های تولیدشده نیز تضمین نمی‌کند که اجرا شده‌اند.

**اثر**

محصولی که ادعا می‌شود endpointهایش به‌وسیلهٔ test suite تولیدی validate شده‌اند، ممکن است اصلاً آن suite را اجرا نکرده باشد. در زمینهٔ کد تولیدشده توسط مدل، این راه فرار می‌تواند اشکالات route، احراز هویت و داده را به سایت live برساند. `import_check` و `GET /` فقط import و یک پاسخ root را کنترل می‌کنند؛ جایگزین آزمون endpointها نیستند.

**راهکار عملی**

1. در **standard**، نبود venv، نبود `backend/tests` یا عدم امکان نصب/اجرای pytest باید `Step("tests", False, ...)` باشد و publish را متوقف کند؛ اگر policy صریحاً اجازهٔ bypass می‌دهد، آن را به گزینهٔ explicit اپراتور با banner و result `unverified` تبدیل کنید، نه `ok=True`.
2. pytest را در template/requirements تولیدی به‌صورت pinned بیاورید یا test runner را در محیطی که از پیش provision شده اجرا کنید؛ download-on-delivery کنترل تکرارپذیری نیست.
3. در **quick** حداقل نتیجه را `degraded` و قابل‌دیدن کنید؛ برای ادعای «همهٔ routeها بدون 500» یک probe endpoint واقعی یا runtime-agent اجباری لازم است.
4. آزمون‌های regression اضافه کنید: `no venv`، `no backend/tests`، شکست `pytest --version` و شکست `pip install pytest`؛ هر چهار مورد باید در standard از publish جلوگیری کنند.

---

### TDC-03 — Medium — آزمون توقف runtime ناپایدار است و شاخهٔ SIGKILL را قطعی اثبات نمی‌کند

**محل دقیق**

- `tests/test_runtime_repair.py:432-445` — process با handler برای نادیده گرفتن `SIGTERM` ساخته می‌شود و بلافاصله `runtime.stop()` فراخوانی می‌شود؛ هیچ readiness/handshake ندارد.
- `tests/test_runtime_repair.py:358-362` — helper spawn نیز صرفاً `Popen` برمی‌گرداند.
- `src/lazarus/modules/runtime.py:307-321` — `_is_ours` باید فوراً `cmdline` کودک را بخواند و `serve.py` و token را پیدا کند؛ پیش از `exec` یا مشاهده‌پذیرشدن argv، `False` است.
- `src/lazarus/modules/runtime.py:591-601` — اگر identity در همان لحظه رؤیت نشود، pidfile پاک و `False` بازگردانده می‌شود.

**شواهد / بازتولید**

- اجرای کامل نخست با محیط ایزوله شکست خورد: **`1 failed, 534 passed, 1 xpassed in 28.58s`**. failure دقیقاً `test_stop_escalates_to_sigkill_when_sigterm_is_ignored` در `:445` بود و `runtime.stop(...) is False` برگرداند.
- اجرای همان تست **۴۰ بار** جداگانه بعداً `pass=40 fail=0` بود.
- اجرای کامل دوم: **`535 passed, 1 xpassed in 30.45s`**.

ترکیب «یک failure واقعی در suite کامل» و «۴۰ موفقیت پشت سرهم» با نبود هرگونه انتظار برای آماده‌شدن child، یک flake زمان‌بندی را تأیید می‌کند. افزون بر آن، اگر `SIGTERM` پیش از نصب handler داخل child برسد، process با SIGTERM خاتمه می‌یابد و assertion فعلی (فقط `wait(...) != 0`) همچنان سبز است؛ پس نام آزمون، escalation به `SIGKILL` را قطعی نمی‌سنجد.

**پیش‌شرط و اثر**

در runner شلوغ یا هنگام scheduling متفاوت، والد پیش از تکمیل `exec`/نصب handler توسط کودک به `stop` می‌رسد. این باعث CI قرمز کاذب و فرسایش اعتماد به suite می‌شود؛ و در حالت سبز نیز پوشش واقعی شاخهٔ «SIGTERM ignored → SIGKILL» تضمین نمی‌شود.

**راهکار عملی**

- در test، بعد از `Popen` با deadline کوتاه منتظر شوید تا `_process_identity` شامل `serve.py` و token باشد، و یک signal/pipe readiness جداگانه اضافه کنید که فقط بعد از نصب `SIGTERM` handler set شود.
- پس از `stop`، اثر escalation را دقیق‌تر assert کنید (مثلاً handler نشانه‌ای ثبت کند یا monkeypatch سطح signal برای ترتیب `SIGTERM` سپس `SIGKILL` به‌کار رود).
- timeout و cleanup فعلی را نگه دارید تا childهای orphan باقی نمانند.

---

### TDC-04 — Medium — وابستگی و build غیرتکرارپذیر است؛ build فعلی هم هشدار ناسازگاری آینده می‌دهد

**محل دقیق**

- `pyproject.toml:1-3` — build backend فقط `setuptools>=68.0` است.
- `pyproject.toml:13-20` — metadata license قدیمی و runtime/dev dependencyهای فقط با lower-bound (`flask>=3.0`، `requests>=2.31`، `pytest>=8.0`) تعریف شده‌اند.
- `.github/workflows/ci.yml:16-22` — actionها به tag متحرک major (`@v4`، `@v5`) ارجاع دارند و `pip install -e ".[dev]"` بدون lock، constraint یا hash اجرا می‌شود.

**شواهد / بازتولید**

- جست‌وجوی `lock`، `constraints*.txt`، `requirements*.txt`، `tox.ini` و `noxfile.py` در درخت پروژه هیچ فایل version-lock یا constraint پیدا نکرد.
- ساخت isolated از یک کپی read-only پروژه، در همان revision، `setuptools==84.0.0` را resolve کرد و برای `pyproject.toml:13` هشدار رسمی داد:

  > `project.license` as a TOML table is deprecated ... By 2027-Feb-18, you need to update your project ... or your builds will no longer be supported.

- build امروز هنوز artifact تولید می‌کند؛ بنابراین گزارش، failure فعلی را جعل نمی‌کند. نقص تأییدشده، نبود ورودی تکرارپذیر و هشدار مهاجرت با deadline است.

**پیش‌شرط و اثر**

هر release/CI با index یا زمان متفاوت می‌تواند Flask، Requests، pytest یا setuptools دیگری resolve کند؛ همان commit در نتیجه آزمایش یا build متفاوت خواهد بود. پس از cut-off اعلام‌شده، metadata فعلی ممکن است build را نامعتبر کند. tagهای mutable action نیز زنجیرهٔ build را بدون تغییر repository قابل‌تغییر می‌گذارند.

**راهکار عملی**

1. برای CI/release یک lock/constraints تولید کنید و نصب را با نسخه‌های دقیق و hashها (`--require-hashes` برای فایل requirements مناسب) انجام دهید؛ به‌روزرسانی dependency باید PR جدا با اجرای matrix باشد.
2. build dependency را به نسخهٔ آزموده‌شده constrain کنید و license را به شکل پیشنهادی ابزار build (مثلاً `license = "MIT"` همراه `license-files` در صورت نیاز) مهاجرت دهید؛ سپس warning را به failure در release job تبدیل کنید.
3. actionها را به full commit SHA pin کنید و update آن‌ها را با Dependabot/Renovate یا فرآیند review مشخص انجام دهید.
4. برای بستهٔ library، بازهٔ support روشن (و policy آزمون latest) تعریف کنید؛ صرفاً `>=`، policy سازگاری آینده نیست.

---

### TDC-05 — Medium — CI artifact قابل‌انتشار را نمی‌سازد/نصب نمی‌کند؛ editable + `pythonpath=src` فقط درخت کار را آزمون می‌کند

**محل دقیق**

- `.github/workflows/ci.yml:21-30` — تنها نصب `pip install -e ".[dev]"`، `pytest -q` و harness وجود دارد؛ هیچ `python -m build`، نصب wheel/sdist در محیط clean یا CLI smoke نیست.
- `pyproject.toml:28-33` — `pythonpath = ["src"]` صریحاً importهای pytest را به source tree هدایت می‌کند.
- `pyproject.toml:38-48` — وجود template/font/json به package-data وابسته است؛ این قرارداد در artifact CI اندازه‌گیری نمی‌شود.

**شواهد / بازتولید**

ساخت دستیِ isolated از یک copy در دایرکتوری audit انجام شد تا خود source اصلی دستکاری نشود:

```text
lazarus_cms-5.13.3-py3-none-any.whl
lazarus_cms-5.13.3.tar.gz
isolated_cli=lazarus-cms 5.13.3
required_present=True
template_count=10; font_count=5
```

یعنی **artifact فعلی سالم است** و missing-data فعلی گزارش نمی‌شود. اما این دقیقاً کنترل غایب را نشان می‌دهد: CI هیچ‌یک از این مراحل را انجام نمی‌دهد. editable install به‌علاوهٔ `pythonpath=src` نمی‌تواند omission در wheel/sdist، entry point، یا دادهٔ package را ببیند.

**پیش‌شرط و اثر**

یک تغییر آینده در include/package-data، build backend، layout `src/` یا entry point می‌تواند همهٔ آزمون‌های source را سبز بگذارد اما نصب کاربر از PyPI/archive را خراب کند یا templateهای runtime را جا بیندازد.

**راهکار عملی**

job مستقل `package` در CI اضافه کنید که:

1. `python -m build` هر دو wheel و sdist را بسازد؛ `twine check dist/*` نیز اجرا شود.
2. wheel و سپس sdist را در venvهای **fresh** و از working directory خارج repository نصب کند (بدون `PYTHONPATH`).
3. `lazarus --version`، import package، `create_app()` و دسترسی به resourceهای حیاتی (`templates`، fonts، `skills.md` و `*_blank.json`) را smoke-test کند.
4. این job را required check branch protection قرار دهد.

---

### TDC-06 — Low — مستندات release/test baseline با کد فعلی ناسازگار است

**محل دقیق**

- `README.md:41-45` وضعیت را «نسخهٔ ۵٫۱۰٫۳» می‌نامد، ولی `src/lazarus/__init__.py:3` مقدار runtime/package واقعی را `5.13.3` تعریف می‌کند.
- `CONTRIBUTING.md:42-47` می‌گوید `pytest -q` برابر «۲۲۱ تست» است.
- `docs/AGENT_WORKFLOW.md:90-92` نیز «۲۲۱ pytest + خودآزمایی» را معیار سبزی می‌داند؛ در حالی که CI در `ci.yml:25-30` خودآزمایی ۲۲۱-check را جدا از pytest اجرا می‌کند.
- `docs/T8.2_LIVE_BUILD_PLAYBOOK.md:26-31` baseline دیگری (`429 passed + 1 xpassed`) ارائه می‌کند.

**شواهد / بازتولید**

`pytest --collect-only -q` در revision فعلی **`536 tests collected`** گزارش کرد. اجرای کامل دوم **`535 passed, 1 xpassed`** بود؛ اجرای کامل نخست به علت TDC-03 یک failure ناپایدار داشت. harness مستقل نیز **`Checks: 221, Passed: 221, Failed: 0`** گزارش کرد. بنابراین عدد ۲۲۱ به harness تعلق دارد، نه pytest فعلی.

**اثر و پیش‌شرط**

هر developer یا reviewer که طبق سند نتیجه را triage کند، نسخهٔ نصب‌شده و baseline CI را غلط تفسیر می‌کند؛ همچنین رشد/حذف ناخواستهٔ tests ممکن است پنهان بماند. پیش‌شرط صرفاً اتکا به مستندات فعلی است.

**راهکار عملی**

- README را با نسخهٔ 5.13.3 (یا لینک/فرآیند release که آن را خودکار به‌روز می‌کند) هم‌راستا کنید.
- عددهای ثابت test-count را از CONTRIBUTING/AGENT_WORKFLOW حذف کنید یا دقیقاً جدا کنید: «pytest collected N» در برابر «engine harness = 221 checks».
- baseline T8.2 را تاریخ‌دار/تاریخی برچسب بزنید یا از خروجی artifact CI تولید کنید.

---

## کنترل‌های مثبتِ مشاهده‌شده (برای کالیبراسیون شدت)

| کنترل مثبت | شواهد |
|---|---|
| نسخهٔ package و runtime از یک منبع می‌آید | `pyproject.toml:7-9,25-26` از `lazarus.__version__` استفاده می‌کند؛ `tests/test_web.py:427-441` نیز قرارداد dynamic version را می‌آزماید. |
| دادهٔ package فعلی واقعاً build شده است | wheel/sdist ایزولهٔ 5.13.3 ساخته شد؛ CLI در venv پاک `lazarus-cms 5.13.3` گفت؛ ۱۰ template و ۵ font به‌علاوهٔ resourceهای لازم موجود بودند. این کنترل فقط در audit اجرا شد، نه CI. |
| CI صرفاً pytest نیست | `.github/workflows/ci.yml:25-30` harness offline را جداگانه اجرا می‌کند؛ اجرای audit آن **221/221** بود. |
| مسیر فعلی خروج کلید محافظت دارد | `app.py:997-1002` پیش از outbound request مقصد را validate می‌کند؛ XPASS در TDC-01 نشان می‌دهد رفتار فعلی امن است. ضعف، قفل regression است نه ادعای وجود exploit فعلی. |
| ایزوله‌سازی suite عمدتاً خوب است | بسیاری از fixtureها از `tmp_path`/`monkeypatch` استفاده می‌کنند؛ نمونه‌ها `tests/test_config.py:9-12`، `tests/test_artifacts.py:21-25` و `tests/test_engine_selftest.py:33-45` هستند. |

## ریسک‌ها / فرضیه‌های بررسی‌نشده (یافتهٔ قطعی نیستند)

1. **پوشش live AI/dependency delivery:** `tests/conftest.py:4-10,78-104` عمداً پاسخ stub را از assertionهای همان program می‌سازد. این برای آزمون pipeline آفلاین مفید است، اما کیفیت پاسخ provider واقعی، نصب dependencyهای تولیدشده و build زنده را اثبات نمی‌کند. `README.md:43-46` و `docs/T8.2_LIVE_BUILD_PLAYBOOK.md:5,23-31` نیز صراحتاً تثبیت‌نشدن live build را می‌گویند. چون API key واقعی/اجرای زنده در این audit مجاز یا انجام‌شده نبود، این را exploit یا defect قطعی ثبت نمی‌کنم. پیشنهاد: یک nightly/manual release-gate با provider sandbox، سقف هزینه، artifact retention و معیار smoke قابل تکرار.
2. **Node برای تنها اجرای واقعی JavaScript صریحاً provision نشده است:** `tests/test_fast_mode_ui.py:417-435` اگر `node` روی PATH نباشد تنها harness اجرایی UI را skip می‌کند، اما `.github/workflows/ci.yml:16-24` Node را نصب یا نسخه‌اش را pin نمی‌کند. روی محیط audit Node حاضر بود؛ وضعیت image جاری GitHub Actions و میزان skip در CI مشاهده نشد. پیشنهاد: `actions/setup-node` با نسخهٔ pin‌شده و fail-if-skipped، یا انتقال harness به dependency کنترل‌شده.
3. **branch protection قابل راستی‌آزمایی نبود:** `CONTRIBUTING.md:62-67` آن را «تنظیم پیشنهادی» معرفی می‌کند و `docs/TASKS.md:35-37` هنوز T0.3 را unchecked نشان می‌دهد. snapshot موجود metadata git/تنظیمات GitHub نداشت، پس فعال/غیرفعال بودن آن ادعا نشده است. باید در خود GitHub بررسی شود که jobهای `test` و job جدید `package` required هستند.

## آزمون‌ها و بررسی‌های اجراشده

| بررسی | نتیجه |
|---|---|
| AST/static map تمام `tests/*.py` و جست‌وجوی side effect/skip/external runtime | تکمیل شد؛ Node harness optional و چند مسیر subprocess بررسی شد. |
| `pytest --collect-only -q` | `536 tests collected`. |
| اجرای کامل pytest، نوبت اول | `1 failed, 534 passed, 1 xpassed in 28.58s`؛ failure ناپایدار TDC-03. |
| اجرای همان تست flaky، ۴۰ بار | `pass=40, fail=0`؛ ناپایداری timing تأیید شد. |
| اجرای کامل pytest، نوبت دوم | `535 passed, 1 xpassed in 30.45s`، exit 0. |
| `python -m lazarus.engine.test_runner --offline` | `221 passed / 221`, بدون API call. |
| تست هدفمند xfail امنیتی با `-rXx` | `1 xpassed` و exit 0. |
| probe کنترل‌شدهٔ شکست نصب pytest در `runtime.run_tests` | `Step.ok=True` و `pytest could not be installed; skipping the suite`. |
| ساخت isolated wheel+sdist و نصب wheel در venv پاک | موفق؛ artifactهای 5.13.3 و CLI/resource smoke مثبت. |

## جمع‌بندی اولویت رفع

1. **فوری:** حذف `xfail(strict=False)` از TDC-01 و سبزشدن آن به عنوان آزمون عادی.
2. **فوری:** fail-closed کردن verify tests برای standard build (و نمایش صریح `unverified/degraded` در quick).
3. **پیش از انتشار بعدی:** CI artifact job + lock/constraint/hash policy و مهاجرت metadata license.
4. **سپس:** پایدارسازی handshake تست runtime و تصحیح همه baselineهای مستند.
