# مستند کامل فایل `pyproject.toml`

> تولیدشده در بازبینی عمیق ۴-عاملی LAZARUS · commit 00c699e · tag v5.13.3 · تاریخ 2026-10-16

## ۱) شناسنامه

| ویژگی | مقدار |
|---|---|
| مسیر کامل | `pyproject.toml` |
| تعداد خطوط واقعی | ۵۳ خط (پس از فیکس TDC-01: ۴۸ + ۵ خط سیاست XPASS) |
| نوع فایل | TOML — پیکربندی بسته‌بندی، متادیتا و pytest |
| جایگاه در پکیج | ریشهٔ ریپو؛ تعریف رسمی بستهٔ PyPI با نام `lazarus-cms` (منتشرشده: 5.13.3) |
| خلاصهٔ یک‌خطی | تعریف بستهٔ setuptools با نسخهٔ دینامیک از `lazarus.__version__`، وابستگی حداقلی flask+requests، entry point `lazarus`، پیکربندی pytest با `pythonpath=["src"]` و dataهای الزامی wheel (قالب‌ها، فونت‌ها، skills.md، blank JSONها) |

## ۲) جایگاه در معماری

این فایل قرارداد انتشار و اجراست: پایپ‌لاین chat→Proposal→Blueprint→ISA→ASM→executor→website در قالب همین بسته (`lazarus-cms`) با `pip install -e .` برای توسعه و `pip install lazarus-cms` برای مصرف توزیع می‌شود. entry point خط ۲۳ (`lazarus = "lazarus.__main__:main"`) همان دستور README/CONTRIBUTING است. دو تصمیم معماری-ساز در آن قفل شده: (۱) نسخه از `lazarus.__version__` خوانده می‌شود تا «نسخهٔ بسته» و «نسخهٔ گزارش‌شدهٔ app» هرگز ناهمخوان نشوند (کامنت خطوط ۷–۸)، (۲) pytest با `pythonpath=["src"]` عمداً نسخهٔ درخت کاری را تست می‌کند نه نسخهٔ نصب‌شدهٔ قدیمی در site-packages (کامنت خطوط ۲۹–۳۱ — «silently, with everything green»). `[tool.setuptools.package-data]` مرز «چه چیزی با wheel سفر می‌کند» را می‌کشد و به `engine/paths.py` ارجاع می‌دهد.

## ۳) وابستگی‌ها (import ها)

فایل TOML قابل import نیست؛ وابستگی‌های مفهومی/ابزاری آن:

| وابسته | از کجا | دقیقاً برای چه |
|---|---|---|
| `setuptools>=68.0` | PyPI (خط ۲) | build requirement؛ backend خط ۳ `setuptools.build_meta` |
| `flask>=3.0` | PyPI (خط ۱۵) | تنها وابستگی runtime اول؛ وب ادمین/خروجی |
| `requests>=2.31` | PyPI (خط ۱۶) | تنها وابستگی runtime دوم؛ ارتباط با API مدل |
| `pytest>=8.0` | optional `dev` (خط ۲۰) | تست‌ها |
| `tomli>=1.1.0` | optional `dev` (خط ۲۰) با marker `python_version < "3.11"` | خواندن TOML برای تست‌ها در پایتون ۳.۱۰ |
| `lazarus.__version__` | `src/lazarus/__init__.py` (خط ۲۶) | منبع نسخهٔ دینامیک |
| `lazarus.__main__:main` | `src/lazarus/__main__.py` (خط ۲۳) | اجرای CLI |

فایل‌هایی که به pyproject ارجاع می‌دهند: `README.md` (دستور `pip install -e ".[dev]"`)، `CONTRIBUTING.md` (همان دستور)، worklog چرخه‌های انتشار (`python -m build`، twine). فایل‌های ارجاع‌شده توسط آن: `README.md` (خط ۱۱ readme)، `src/lazarus/__init__.py`، `src/lazarus/__main__.py`، `web/templates/*.html`، `web/static/fonts/*`، `skills.md`، `engine/json/*_blank.json`، `engine/paths.py` (کامنت خط ۴۲).

## ۴) ثابت‌ها و متغیرهای سطح ماژول

همهٔ کلیدهای فایل — بدون استثنا:

| خط | کلید/جدول | مقدار | نقش و اثر |
|---|---|---|---|
| ۱–۳ | `[build-system]` requires / build-backend | `setuptools>=68.0` / `setuptools.build_meta` | تعیین ابزار ساخت و حداقل نسخه |
| ۶ | `project.name` | `lazarus-cms` | نام بستهٔ PyPI |
| ۷–۹ | کامنت + `project.dynamic` | `["version"]` | نسخه از کد خوانده می‌شود تا «packaged version و version that app reports هرگز disagree نکنند» |
| ۱۰ | `project.description` | «AI-Powered CMS that builds websites from a chat prompt» | توضیح PyPI |
| ۱۱ | `project.readme` | `README.md` | بدنهٔ صفحهٔ PyPI |
| ۱۲ | `project.requires-python` | `>=3.10` | حداقل پایتون (سازگار با CONTRIBUTING خط ۵۰) |
| ۱۳ | `project.license` | `{ text = "MIT" }` | لایسنس بسته (جفت با LICENSE.md) |
| ۱۴–۱۷ | `project.dependencies` | flask>=3.0، requests>=2.31 | کل وابستگی runtime — عمداً حداقلی |
| ۱۹–۲۰ | `[project.optional-dependencies]` dev | `pytest>=8.0`؛ `tomli>=1.1.0; python_version < "3.11"` | نصب با `.[dev]`؛ tomli فقط زیر 3.11 (tomllib داخلی در 3.11+) |
| ۲۲–۲۳ | `[project.scripts]` | `lazarus = "lazarus.__main__:main"` | CLI رسمی |
| ۲۵–۲۶ | `[tool.setuptools.dynamic]` version | `{ attr = "lazarus.__version__" }` | اجرای resolution نسخه از کد |
| ۲۸–۳۱ | کامنت pytest | توضیح ریشهٔ باگ «تستِ نسخهٔ نصب‌شده به‌جای working tree» | سند تصمیم |
| ۳۲ | `pythonpath` | `["src"]` | درج src/ در sys.path هنگام pytest |
| ۳۳ | `testpaths` | `["tests"]` | مسیر پیش‌فرض تست‌ها |
| ۳۴–۳۸ | کامنت + `xfail_strict` | `true` | **سیاست XPASS=شکست (فیکس TDC-01، تیم گیت):** هر مارکر xfail که از فیکس‌شدنش جا بماند سوت را قرمز می‌کند، نه سبزِ بی‌صدا؛ نگهبان صفر مارکر: `tests/test_qa_gates.py` |
| ۴۰–۴۱ | `[tool.setuptools.packages.find]` where | `["src"]` | کشف پکیج‌ها از src-layout |
| ۴۳–۵۳ | `[tool.setuptools.package-data]` lazarus | `web/templates/*.html`، `web/static/fonts/*`، `skills.md`، `engine/json/*_blank.json` | dataهای الزامی runtime؛ کامنت: «فقط blankها؛ proposal/blueprint پرشده متعلق به یک پروژه است و به workspace نوشته می‌شود — مرز دقیق در engine/paths.py» |

نکته: `[tool.setuptools.package-data]` پوشهٔ `engine/profiles/` را فهرست نمی‌کند — چون پروفایل‌ها ماژول پایتونی‌اند و با `packages.find` به‌طور خودکار داخل wheel می‌روند، پس اشکالی ندارد؛ اما اگر فایل غیر-py به پروفایل‌ها اضافه شود، این جدول باید گسترش یابد.

## ۵) کلاس‌ها و توابع

مربوط نیست (پیکربندی است). «اجزای قابل‌فراخوانی» آن:

| خط | جزء | ورودی/خروجی | رفتار |
|---|---|---|---|
| ۳ | `setuptools.build_meta` | تابع‌های استاندارد build wheel/sdist | چرخهٔ `python -m build` (چرخهٔ انتشار worklog: wheel ~685KB) را تأمین می‌کند |
| ۲۳ | `lazarus.__main__:main` | argv → راه‌اندازی سرورها | تنها entry point؛ اجرای `lazarus` بعد از نصب |
| ۲۶ | `attr = lazarus.__version__` | — → رشتهٔ نسخه | اگر ماژول import پذیر نباشد build خطا می‌دهد (وابستگی build به import‌پذیری `__init__`) |
| ۳۲–۳۳ | pytest ini | — | `pytest -q` از ریشه، فقط tests/ و فقط با src/ در path |

## ۶) پوشش ترتیبی فایل

| خطوط | چه چیزی هست | چرا لازم است |
|---|---|---|
| ۱–۳ | `[build-system]` | پیش‌نیاز build و backend |
| ۵–۱۷ | `[project]` هسته | نام، نسخهٔ دینامیک (با کامنت)، توضیح، readme، پایتون، لایسنس، deps |
| ۱۹–۲۰ | optional `dev` | وابستگی‌های تست با marker پایتون |
| ۲۲–۲۳ | `[project.scripts]` | ساخت دستور `lazarus` |
| ۲۵–۲۶ | `[tool.setuptools.dynamic]` | اتصال نسخه به `lazarus.__version__` |
| ۲۸–۳۳ | `[tool.pytest.ini_options]` + کامنت | جلوگیری از «تست سبزِ بی‌معنا» روی نسخهٔ قدیمی نصب‌شده |
| ۳۴–۳۸ | کامنت XPASS + `xfail_strict = true` | سیاست TDC-01: قفل رگرسیون هرگز به حالت fail-open برنمی‌گردد |
| ۴۰–۴۱ | `[tool.setuptools.packages.find]` | src-layout کشف پکیج |
| ۴۳–۵۳ | `[tool.setuptools.package-data]` + کامنت | dataهای همراه wheel و مرز blank/runtime |

پوشش: خط ۱ تا ۵۳ کامل — هیچ کلیدی حذف نشده است.

## ۷) بازبینی سخت‌گیرانه

- **خط ۱۳ — فرم قدیمی `license` بر حسب SPDX:** `{ text = "MIT" }` فرم جدول است؛ PEP 639 فرم رشته‌ای `license = "MIT"` را ترجیح می‌دهد و setuptoolsهای جدید هشدار deprecation می‌دهند. کارکردی نیست ولی چرخهٔ build آینده را نویز می‌کند.
- **خط ۱۳ — نبود `license-files`:** فایل `LICENSE` صراحتاً به wheel/sdist معرفی نشده؛ setuptools از نام استاندارد حدس می‌زند. با PEP 639 می‌شد `license-files = ["LICENSE"]` نوشت.
- **خط ۲۶ — وابستگی build به import‌پذیری پکیج:** `attr = "lazarus.__version__"` اگر `src/lazarus/__init__.py` چیزی سبک‌سنگ بکند که در محیط build تمیز import نشود (مثلاً وابستگی به flask هنگام import)، build می‌شکند. الان `__init__.py` فقط نسخه دارد (۵ خط) پس سالم است؛ ریسکِ نگهداری برای بامپ‌های آینده.
- **خط ۲۰ — tomli فقط برای dev زیر 3.11:** درست و دقیق است؛ تنها نکته این است که خود `pyproject.toml` به tomllib/tomli برای تست نیاز دارد و اگر تستی مستقیماً این فایل را بخواند و marker درست باشد، در 3.11 از tomllib داخلی استفاده می‌شود — با `< "3.11"` سازگار است.
- **خط ۳۲ — interplay با نصب editable:** `pythonpath=["src"]` یعنی pytest همیشه سورسِ درخت را می‌بیند حتی وقتی نسخهٔ دیگری (مثلاً 5.13.3 PyPI) در venv نصب است — این همان هدف کامنت است؛ ولی اجرای pytest از داخل بستهٔ نصب‌شده (selftest) مسیر متفاوتی دارد و با این ini کاری ندارد.
- **خط ۴۳–۵۳ — نبود `engine/profiles/` در package-data:** توضیح در بخش ۴؛ تعارض فعلی نیست، تعهد آینده است.
- **خط ۳۸ — `xfail_strict = true` (فیکس TDC-01، تیم گیت):** با صفر شدن مارکرها در ریپو اثر رفتاری فعلی ندارد، اما بازگشت هر مارکر (حتی strict) را XPASS-محور قرمز می‌کند؛ نگهبان صفر مارکر در `tests/test_qa_gates.py` است.
- **TODO/FIXME/کد مرده:** در کامنت‌ها یافت نشد.

## ۸) اتصال‌ها

- **چه چیزی به آن ارجاع می‌دهد:** `README.md` (خط ۲۰: `pip install -e ".[dev]"`)، `CONTRIBUTING.md` (خط ۴۵ همان دستور)، `LICENSE.md` (از دید متادیتا)، و چرخهٔ انتشار در worklog (`python -m build` → twine). کد پایتونی مستقیماً آن را نمی‌خواند (جست‌وجوی `pyproject` در src/: فقط اشارهٔ مستندات).
- **این فایل به چه چیزی ارجاع می‌دهد:** `src/lazarus/__init__.py` (`__version__`)، `src/lazarus/__main__.py` (`main`)، `README.md`، `web/templates/`، `web/static/fonts/`، `skills.md`، `engine/json/*_blank.json` و در کامنت به `engine/paths.py`.
