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
| `setuptools>=77.0` | PyPI (خط ۷) | build requirement؛ کف ۷۷ برای PEP 639 (TDC-04)؛ backend خط ۸ `setuptools.build_meta` |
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
| ۱–۸ | `[build-system]` کامنت + requires / build-backend | `setuptools>=77.0` / `setuptools.build_meta` | TDC-04: کف ۷۷ برای پشتیبانی PEP 639 (فرم SPDX لایسنس)؛ فرم جدولی قدیمی با دِدلاین ۲۰۲۷ deprecate شده است (کامنت ۲–۶ سند تصمیم است) |
| ۶ | `project.name` | `lazarus-cms` | نام بستهٔ PyPI |
| ۱۲–۱۴ | کامنت + `project.dynamic` | `["version"]` | نسخه از کد خوانده می‌شود تا «packaged version و version that app reports هرگز disagree نکنند» |
| ۱۵ | `project.description` | «AI-Powered CMS that builds websites from a chat prompt» | توضیح PyPI |
| ۱۶ | `project.readme` | `README.md` | بدنهٔ صفحهٔ PyPI |
| ۱۷ | `project.requires-python` | `>=3.10` | حداقل پایتون (سازگار با CONTRIBUTING خط ۵۰) |
| ۱۸–۲۱ | `project.license` + `license-files` | `"MIT"` (SPDX expression) + `["LICENSE"]` | TDC-04: مهاجرت از فرم جدولی deprecated به PEP 639؛ در wheel: `License-Expression: MIT` + `License-File: LICENSE` (راستی‌آزمایی‌شده در build لوکال) |
| ۲۲–۲۵ | `project.dependencies` | flask>=3.0، requests>=2.31 | کل وابستگی runtime — عمداً حداقلی؛ نسخه‌های دقیق مصرفی CI در `requirements/ci-constraints.txt` قفل است (TDC-04) |
| ۲۷–۲۸ | `[project.optional-dependencies]` dev | `pytest>=8.0`؛ `tomli>=1.1.0; python_version < "3.11"` | نصب با `.[dev]`؛ tomli فقط زیر 3.11 (tomllib داخلی در 3.11+) |
| ۳۰–۳۱ | `[project.scripts]` | `lazarus = "lazarus.__main__:main"` | CLI رسمی |
| ۳۳–۳۴ | `[tool.setuptools.dynamic]` version | `{ attr = "lazarus.__version__" }` | اجرای resolution نسخه از کد |
| ۳۶–۳۹ | کامنت pytest | توضیح ریشهٔ باگ «تستِ نسخهٔ نصب‌شده به‌جای working tree» | سند تصمیم |
| ۴۰ | `pythonpath` | `["src"]` | درج src/ در sys.path هنگام pytest |
| ۴۱ | `testpaths` | `["tests"]` | مسیر پیش‌فرض تست‌ها |
| ۴۲–۴۶ | کامنت + `xfail_strict` | `true` | **سیاست XPASS=شکست (فیکس TDC-01، تیم گیت):** هر مارکر xfail که از فیکس‌شدنش جا بماند سوت را قرمز می‌کند، نه سبزِ بی‌صدا؛ نگهبان صفر مارکر: `tests/test_qa_gates.py` |
| ۴۸–۴۹ | `[tool.setuptools.packages.find]` where | `["src"]` | کشف پکیج‌ها از src-layout |
| ۵۱–۶۱ | `[tool.setuptools.package-data]` lazarus | `web/templates/*.html`، `web/static/fonts/*`، `skills.md`، `engine/json/*_blank.json` | dataهای الزامی runtime؛ کامنت: «فقط blankها؛ proposal/blueprint پرشده متعلق به یک پروژه است و به workspace نوشته می‌شود — مرز دقیق در engine/paths.py»؛ پوشش wheel اکنون با resource smoke در job `package` CI راستی‌آزمایی می‌شود (TDC-05) |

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
| ۱–۸ | `[build-system]` + کامنت TDC-04 | کف `setuptools>=77` برای PEP 639؛ هر isolated build روی backendی که فرم SPDX را می‌پذیرد |
| ۱۰–۱۴ | `[project]` + کامنت + `project.dynamic` | نام و نسخه از کد خوانده می‌شود تا «packaged version و version that app reports هرگز disagree نکنند» |
| ۱۵–۱۷ | description / readme / requires-python | توضیح PyPI، بدنهٔ صفحه، کف پایتون 3.10 |
| ۱۸–۲۱ | `license` + `license-files` | `"MIT"` (SPDX expression) + `["LICENSE"]` — TDC-04: مهاجرت از فرم جدولی deprecated به PEP 639؛ در wheel: `License-Expression: MIT` + `License-File: LICENSE` |
| ۲۲–۲۵ | `project.dependencies` | flask>=3.0، requests>=2.31 — عمداً حداقلی؛ نسخه‌های دقیق مصرفی CI در `requirements/ci-constraints.txt` قفل است (TDC-04) |
| ۲۷–۲۸ | `[project.optional-dependencies]` dev | `pytest>=8.0`؛ `tomli>=1.1.0; python_version < "3.11"` — tomllib داخلی در 3.11+ |
| ۳۰–۳۱ | `[project.scripts]` | `lazarus = "lazarus.__main__:main"` — CLI رسمی |
| ۳۳–۳۴ | `[tool.setuptools.dynamic]` version | `{ attr = "lazarus.__version__" }` |
| ۳۶–۴۱ | `[tool.pytest.ini_options]` + کامنت | جلوگیری از «تست سبزِ بی‌معنا» روی نسخهٔ قدیمی نصب‌شده؛ `pythonpath=["src"]`، `testpaths=["tests"]` |
| ۴۲–۴۶ | کامنت XPASS + `xfail_strict = true` | **سیاست XPASS=شکست (فیکس TDC-01، تیم گیت):** هر مارکر xfail که از فیکس‌شدنش جا بماند سوت را قرمز می‌کند؛ نگهبان صفر مارکر: `tests/test_qa_gates.py` |
| ۴۸–۴۹ | `[tool.setuptools.packages.find]` where | `["src"]` — کشف پکیج‌ها از src-layout |
| ۵۱–۶۱ | `[tool.setuptools.package-data]` lazarus | `web/templates/*.html`، `web/static/fonts/*`، `skills.md`، `engine/json/*_blank.json`؛ پوشش wheel اکنون با resource smoke در job `package` CI راستی‌آزمایی می‌شود (TDC-05) |

## ۷) بازبینی سخت‌گیرانه

- **~~فرم قدیمی `license`~~ — بسته شد (TDC-04، تیم گیت):** `license = "MIT"` فرم SPDX (PEP 639) جایگزین جدولِ deprecated شد + `license-files = ["LICENSE"]`؛ کف backend به `setuptools>=77.0` رسید تا هر build ایزوله‌ای فرم جدید را بپذیرد. راستی‌آزمایی: `License-Expression: MIT` در METADATA ساخته‌شدهٔ لوکال، بدون هشدار deprecation؛ گیت ساختاری در `tests/test_packaging_gate.py` قفل شده است.
- **خط ۲۶ — وابستگی build به import‌پذیری پکیج:** `attr = "lazarus.__version__"` اگر `src/lazarus/__init__.py` چیزی سبک‌سنگ بکند که در محیط build تمیز import نشود (مثلاً وابستگی به flask هنگام import)، build می‌شکند. الان `__init__.py` فقط نسخه دارد (۵ خط) پس سالم است؛ ریسکِ نگهداری برای بامپ‌های آینده.
- **خط ۲۰ — tomli فقط برای dev زیر 3.11:** درست و دقیق است؛ تنها نکته این است که خود `pyproject.toml` به tomllib/tomli برای تست نیاز دارد و اگر تستی مستقیماً این فایل را بخواند و marker درست باشد، در 3.11 از tomllib داخلی استفاده می‌شود — با `< "3.11"` سازگار است.
- **خط ۳۲ — interplay با نصب editable:** `pythonpath=["src"]` یعنی pytest همیشه سورسِ درخت را می‌بیند حتی وقتی نسخهٔ دیگری (مثلاً 5.13.3 PyPI) در venv نصب است — این همان هدف کامنت است؛ ولی اجرای pytest از داخل بستهٔ نصب‌شده (selftest) مسیر متفاوتی دارد و با این ini کاری ندارد.
- **خط ۴۳–۵۳ — نبود `engine/profiles/` در package-data:** توضیح در بخش ۴؛ تعارض فعلی نیست، تعهد آینده است.
- **خط ۳۸ — `xfail_strict = true` (فیکس TDC-01، تیم گیت):** با صفر شدن مارکرها در ریپو اثر رفتاری فعلی ندارد، اما بازگشت هر مارکر (حتی strict) را XPASS-محور قرمز می‌کند؛ نگهبان صفر مارکر در `tests/test_qa_gates.py` است.
- **TODO/FIXME/کد مرده:** در کامنت‌ها یافت نشد.

## ۸) اتصال‌ها

- **چه چیزی به آن ارجاع می‌دهد:** `README.md` (خط ۲۰: `pip install -e ".[dev]"`)، `CONTRIBUTING.md` (خط ۴۵ همان دستور)، `LICENSE.md` (از دید متادیتا)، و چرخهٔ انتشار در worklog (`python -m build` → twine). کد پایتونی مستقیماً آن را نمی‌خواند (جست‌وجوی `pyproject` در src/: فقط اشارهٔ مستندات).
- **این فایل به چه چیزی ارجاع می‌دهد:** `src/lazarus/__init__.py` (`__version__`)، `src/lazarus/__main__.py` (`main`)، `README.md`، `web/templates/`، `web/static/fonts/`، `skills.md`، `engine/json/*_blank.json` و در کامنت به `engine/paths.py`.
