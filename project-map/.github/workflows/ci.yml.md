# مستند کامل فایل `.github/workflows/ci.yml`

> تولیدشده در بازبینی عمیق ۴-عاملی LAZARUS · commit 00c699e · tag v5.13.3 · تاریخ 2026-10-16

## ۱) شناسنامه

| مورد | مقدار |
|---|---|
| مسیر نسبی | `.github/workflows/ci.yml` |
| تعداد خطوط واقعی | ۳۵ (پس از فیکس TDC-01: ۳۰ + ۵ خط کامنت سیاست XPASS) |
| نوع فایل | GitHub Actions workflow (YAML) |
| جایگاه در پکیج | زیرساخت CI ریپو؛ خارج از پکیج `lazarus_cms`، ولی مستقیماً `lazarus.engine.test_runner` را اجرا می‌کند |
| خلاصهٔ یک‌خطی نقش | یک job به نام `test` روی دو نسخهٔ پایتون (3.10 و 3.12) برای هر push به main و هر PR: نصب editable با dev deps، اجرای `pytest -q` و سپس selftest آفلاین موتور (۲۲۱ چک بدون کال API) |

## ۲) جایگاه در معماری

این فایل دروازهٔ خودکار کیفیت در لایهٔ فرایند توسعه است و در پایپ‌لاین اجرایی محصول (chat→Proposal→…→website) نقش اجرایی ندارد، اما دومین دروازهٔ آن — `python -m lazarus.engine.test_runner --offline` — مستقیماً هستهٔ خودآزمایی موتور (`src/lazarus/engine/test_runner.py`) را صدا می‌زند. مخاطبانش عامل‌های A/B/C/D هستند که PR می‌دهند: هر push به `main` و هر PR روی هر شاخه این workflow را فعال می‌کند. کامنت انگلیسی خطوط ۲۵–۲۸ تاریخچهٔ فلسفهٔ این فایل را ثبت کرده: selftest ۲۲۱ چکی سابقاً فقط دستی اجرا می‌شد و سبزی pytest آن را نمی‌پوشاند؛ «221» یکسانِ دو طرف (تعداد تست‌های pytest پایه و تعداد چک selftest) این پوشش‌نشدن را پنهان می‌کرد. مالکیت: Agent A (تنظیم CI)؛ مصرف‌کننده: رانر GitHub Actions.

## ۳) وابستگی‌ها (import ها)

فایل YAML است؛ وابستگی‌ها مفهومی/ابزاری‌اند:

| واردشده/ارجاع | از کجا | دقیقاً برای چه |
|---|---|---|
| `actions/checkout@v4` | GitHub Marketplace | چک‌اوت کد ریپو روی رانر |
| `actions/setup-python@v5` | GitHub Marketplace | نصب پایتون نسخهٔ ماتریس + `cache: pip` برای کش وابستگی‌ها |
| `pip install -e ".[dev]"` | `pyproject.toml` ریشهٔ ریپو | نصب editable پکیج با extras توسعه (pytest و …) |
| `pytest -q` | dev extras + پوشهٔ `tests/` | اجرای کل سوئیت واحد |
| `python -m lazarus.engine.test_runner --offline` | `src/lazarus/engine/test_runner.py` | selftest آفلاین ۲۲۱ چکی (parse/checkpoint/gates/prompt rendering) — صفر کال API |

## ۴) ثابت‌ها و متغیرهای سطح ماژول

| نام | نوع | مقدار/پیش‌فرض | نقش و اثر |
|---|---|---|---|
| `name` | رشته | `CI` | نام نمایشی workflow در تب Actions |
| `on.push.branches` | آرایه | `[main]` | فعال‌سازی فقط روی push به main (push به شاخه‌های دیگر CI اجرا نمی‌کند) |
| `on.pull_request` | بدون فیلتر | — (همهٔ شاخه‌ها) | هر PR (باز/همگام‌شده) CI اجرا می‌کند |
| `jobs.<id>` | شناسهٔ job | `test` | تنها job این فایل |
| `runs-on` | رشته | `ubuntu-latest` | رانر لینوکسی |
| `strategy.fail-fast` | بولین | `false` | اگر یک نسخهٔ ماتریس قرمز شود، نسخهٔ دیگر هم ادامه می‌دهد (گزارش کامل) |
| `matrix.python-version` | آرایه | `["3.10", "3.12"]` | دو نسخهٔ پشتیبانی‌شده؛ پرش از 3.11 عمدی/مقیاس‌بندی دو-نقطه‌ای است (حداقل و حداکثر نسخهٔ هدف) |
| `cache` | رشته | `pip` | کش pip در setup-python برای سرعت نصب |
| چک selftest | ثابت ضمنی | ۲۲۱ چک آفلاین | همان عددی که PR template (خط ۱۷) به آن ارجاع می‌دهد |

## ۵) کلاس‌ها و توابع

صادق نیست — YAML اعلانی است. ساختار خط‌به‌خط:

| خطوط | عنصر | شرح وفادار |
|---|---|---|
| ۱ | `name: CI` | نام workflow |
| ۳–۶ | `on:` | دو تریگر: `push` محدود به شاخهٔ `main`، و `pull_request` بدون محدودیت شاخه |
| ۸–۱۴ | `jobs.test` + strategy | job واحد `test`؛ `runs-on: ubuntu-latest`؛ `fail-fast: false`؛ ماتریس دو نسخهٔ پایتون `3.10` و `3.12` (هر push/PR دو اجرای موازی می‌سازد) |
| ۱۶ | step چک‌اوت | `uses: actions/checkout@v4` |
| ۱۷–۲۰ | step پایتون | `uses: actions/setup-python@v5` با `python-version: ${{ matrix.python-version }}` و `cache: pip` |
| ۲۱–۲۲ | step نصب | نام «Install package with dev deps»؛ فرمان `pip install -e ".[dev]"` |
| ۲۳–۲۹ | step تست + کامنت سیاست | نام «Run test suite»؛ فرمان `pytest -q`؛ کامنت TDC-01 (تیم گیت): `xfail_strict=true` در pyproject یعنی XPASS=شکست و نگهبان صفر مارکر `tests/test_qa_gates.py` |
| ۳۰–۳۳ | کامنت انگلیسی | «The engine's own offline harness (221 checks over parsing, checkpointing, gates and prompt rendering) used to run only when someone remembered to invoke it by hand. Green pytest never covered it, and the equal-looking "221" on both sides made that easy to miss.» — مستندسازی ریشهٔ افزودن step بعدی |
| ۳۴–۳۵ | step selftest | نام «Engine self-test (offline, no API calls)»؛ فرمان `python -m lazarus.engine.test_runner --offline` |

## ۶) پوشش ترتیبی فایل (هیچ بازه‌ای جا نیفتد)

| خطوط | چه چیزی هست | چرا لازم است |
|---|---|---|
| ۱ | نام workflow (`CI`) | شناسایی در تب Actions |
| ۲ | خط خالی | — (ساختار YAML) |
| ۳–۶ | تریگرها (push:main + pull_request) | پوشش هر دو سناریوی ادغام و بازبینی |
| ۷–۸ | خط خالی و کلید `jobs:` | آغاز تعریف jobها |
| ۹–۱۴ | job `test`: رانر، strategy، ماتریس پایتون 3.10/3.12 | سازگاری پکیج را روی کف و سقف نسخه‌های پایتون تضمین می‌کند |
| ۱۵–۲۰ | دو step محیطی (checkout + setup-python با کش pip) | آماده‌سازی رانر |
| ۲۱–۲۲ | نصب `pip install -e ".[dev]"` | dev extras (pytest و ابزارها) همراه خود پکیج |
| ۲۳–۲۹ | اجرای `pytest -q` با کامنت سیاست | دروازهٔ اول کیفیت؛ XPASS=failure (TDC-01) |
| ۳۰–۳۳ | کامنت تاریخچهٔ selftest | توضیح چرایی step بعدی — جلوگیری از حذف آینده با پندار «تکرارِ pytest» |
| ۳۴–۳۵ | اجرای `python -m lazarus.engine.test_runner --offline` | دروازهٔ دوم: ۲۲۱ چک آفلاین موتور؛ صفر هزینهٔ API |

## ۷) بازبینی سخت‌گیرانه

- **خط ۲۴ vs خط ۳۰ — هم‌پوشانی عددیِ خطرناک:** کامنت خطوط ۲۵–۲۸ خودش اعتراف می‌کند عدد «221» در دو context (تعداد تست‌های pytest پایه و تعداد چک selftest) یکسان‌به‌نظر می‌رسید و سبز بودن pytest پوشش selftest را پنهان می‌کرد. در تاریخچهٔ واقعی (worklog Task 24–29) تعداد تست‌های pytest تا ۵۳۵ رشد کرد، پس الان تفکیک راحت است، اما selftest هنوز ۲۲۱ چک است و هیچ تستی تعداد چک‌های selftest را قفل نمی‌کند — یعنی اگر `test_runner --offline` در آینده بی‌صدا تعداد چک‌هایش را کم کند، CI ممکن است سبز بماند (آستانهٔ شکست selftest در خود test_runner تعریف می‌شود؛ جزئیات در مستند `test_runner.py.md`).
- **خط ۳–۵ — push به شاخه‌های غیر main بدون CI:** push روی `agent/*` یا `review/*` workflow اجرا نمی‌کند (فقط PRها اجرا می‌شوند)؛ عادت کاری تیم «دروازه روی شاخهٔ عامل» را پوشش نمی‌دهد و به باز کردن PR وابسته است.
- **خط ۱۴ — نبود 3.11 (و 3.13) در ماتریس:** این نسخه‌ها تست نمی‌شوند؛ کاربر نهایی روی آن‌ها پوشش CI ندارد. (ریسک کم، ثبت شدنی)
- **نبود lint/type-check/بیلد wheel در CI:** workflow فقط تست است؛ هیچ `ruff/flake8/mypy` و هیچ `python -m build` ندارد — خطای بسته‌بندی فقط در چرخهٔ انتشار کشف می‌شود. (بدهی فنی)
- **خط ۲۲ — نصب editable به‌جای wheel:** CI هرگز «نصب از آرتیفکت» را نمی‌آزماید؛ خطای include/exclude فایل‌های داده (مثل prompts) در CI دیده نمی‌شود.
- **TODO/FIXME/کد مرده/نشتی امنیتی:** در خود فایل یافت نشد (secrets هم مصرف نمی‌کند).

## ۸) اتصال‌ها

- **چه چیزهایی این فایل را صدا می‌زنند:** رانر GitHub Actions به‌صورت خودکار. جست‌وجوی Grep برای «workflows/ci» در `src/` و `tests/` بی‌نتیجه است.
- **این فایل چه چیزهایی را صدا می‌زند:** `pip` (روی `pyproject.toml` ریشه)، `pytest` (روی `tests/*` — در پروژه‌مپ مستند شده‌اند)، و `python -m lazarus.engine.test_runner --offline` (فایل `src/lazarus/engine/test_runner.py` — سند `project-map/src/lazarus/engine/test_runner.py.md`). عدد ۲۲۱ در `.github/pull_request_template.md` (خط ۱۷) و در کامنت همین فایل (خط ۲۵) تکرار می‌شود.
