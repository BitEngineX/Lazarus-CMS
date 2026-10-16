# مستند کامل فایل `tests/conftest.py`

> تولیدشده در بازبینی عمیق ۴-عاملی LAZARUS · commit 00c699e · tag v5.13.3 · 2026-10-16

## ۱) شناسنامه

| ویژگی | مقدار |
|---|---|
| مسیر نسبی | `tests/conftest.py` |
| تعداد خطوط واقعی | ۱۱۸ خط (`wc -l`) / ۱۱۸ خط آخرین سطر (Read) |
| حجم | ۴۷۰۶ بایت (`stat -c %s`) |
| نوع فایل | Python — پیکربندی pytest (conftest) + ماژول کمکی قابل import |
| جایگاه در پکیج | بیرون از `src/lazarus`؛ در ریشهٔ `tests/` |
| نقش یک‌خطی | تأمین «مدل قلابی» (`StubModel`) و سازندهٔ پاسخ‌های از پیش صحیح (`file_for`) برای تست‌های آفلاین executor، به‌علاوهٔ fixture نشست-سطحی `reference` برای کامپایل reference blueprint. |

نکتهٔ کلیدی معماری (docstring خط ۱–۱۵): این یک **stub** است نه mock؛ روی ورودی‌هایش ادعا (assert) نمی‌کند، بلکه از روی system prompt واقعیِ رندرشدهٔ assembler، نام فایل هدف را می‌خواند و فایلی می‌سازد که خودِ دستورالعمل‌ها (`instruction.test.assertions`) برای آن فایل الزام کرده‌اند — یعنی «تولیدکنندهٔ پاسخ» و «بازرسِ پاسخ» از یک منبع تغذیه می‌شوند و هر دستورالعملِ برنامه را می‌توان بدون حتی یک کال API به وضعیت `complete` رساند.

## ۲) جایگاه در معماری

این فایل پل «دنیای واقعی AI» به «تست‌های آفلاین executor» است. pytest به‌صورت خودکار هر `conftest.py` در پوشهٔ تست را بار می‌کند؛ بنابراین fixtureهای این فایل (فقط `reference`) برای همهٔ تست‌های زیرشاخهٔ `tests/` دیده می‌شوند و توابع سطح ماژول (`target_of`, `assertions_for`, `file_for`, `StubModel`) مستقیماً با `from conftest import ...` به `test_executor.py` وارد می‌شوند (خط ۱۸ آن فایل). جایگاهش در چرخهٔ پایپ‌لاین: بعد از `compiler_engine.compile_blueprint` (خروجی: program حاوی `instructions`) و درست قبل از `executor.Executor` که یک callable با امضای `ask_ai` می‌گیرد. مالکیت آن: **قرارداد شکل پاسخ مدل** — یعنی اینکه پاسخ مدل صرفاً باید یک فایل متنی حاوی زیررشته‌های assertions باشد — و **قرارداد متن system prompt** (الگوی `You write that one file: <target>.` از `assembler.py:957` و `You produce no file` از `assembler.py:941`). هر تغییری در این دو رشته در src، این stub را بی‌صدا از مسیر درست خارج می‌کند (تست قرمز می‌شود — دقیقاً هدف docstring خط ۱۲–۱۴).

## ۳) وابستگی‌ها

| واردشده | از کجا | دقیقاً برای چه |
|---|---|---|
| `json` | stdlib | خط ۵۷: `json.dumps` برای ساخت پاسخ معتبر `.json` |
| `os` | stdlib | خط ۵۲: `os.path.splitext` برای استخراج پسوند target |
| `re` | stdlib | خط ۲۳: کامپایل `_TARGET` |
| `pytest` | pytest | خط ۱۰۷: دکوراتور `@pytest.fixture(scope="session")` |
| `lazarus.engine.compiler_engine` | src (داخل تابع، خط ۱۱۶) | فراخوانی `compile_blueprint(blueprint)` در fixture `reference` |
| `lazarus.engine.reference_rom` | src (داخل تابع، خط ۱۱۶) | فراخوانی `reference_rom.blueprint()` برای گرفتن blueprint مرجع |

نکته: import دو ماژول lazarus عمداً **داخل بدنهٔ fixture** است (خط ۱۱۶) تا بارگذاری src فقط وقتی تستی fixture را درخواست کند انجام شود و خودِ conftest برای تست‌هایی که به executor مربوط نیستند هزینهٔ import نداشته باشد.

## ۴) ثابت‌ها و متغیرهای سطح ماژول

| نام | نوع | مقدار/پیش‌فرض | نقش و اثر |
|---|---|---|---|
| `_TARGET` | `re.Pattern` (خط ۲۳) | `re.compile(r"You write that one file: (.+?)\.?\n")` | استخراج نام فایل هدف از system prompt رندرشدهٔ assembler؛ گروه ۱ = نام فایل تا اولین `.` اختیاری یا newline. با رشتهٔ واقعی در `src/lazarus/engine/assembler.py:957` جفت است. |
| (بدون ثابت دیگر) | — | — | فایل هیچ متغیر سطح-ماژول دیگری تعریف نمی‌کند؛ همه‌چیز داخل توابع/کلاس/fixture است. |

## ۵) کلاس‌ها و توابع

### ۵.۱) `target_of(system: str) -> str` — خط ۲۶–۲۹
- **ورودی:** متن system prompt (رشته؛ می‌تواند `None`/خالی باشد چون بدنه `system or ""` می‌گذارد).
- **خروجی:** نام فایل هدف (str)؛ اگر الگو پیدا نشود — یعنی prompt audit باشد — رشتهٔ خالی `""`.
- **منطق گام‌به‌گام:**
  ۱. `_TARGET.search(system or "")` — جستجوی الگوی `You write that one file: X.` در prompt.
  ۲. اگر match: `found.group(1)` برمی‌گردد (نام فایل).
  ۳. وگرنه `""` (قرارداد: `""` یعنی audit؛ با گارد `if target in self.answers` و مسیر تولید فایل در `StubModel.__call__` سازگار است).
- **عوارض جانبی:** هیچ (تابع خالص).

### ۵.۲) `assertions_for(program: dict, target: str) -> list[str]` — خط ۳۲–۴۰
- **ورودی:** `program` — خروجی `compiler_engine.compile_blueprint` (دیکشنری با کلید اختیاری `instructions`)؛ `target` — نام فایل با پسوند.
- **خروجی:** `list[str]` — اتصال (concat) همهٔ `instruction["test"]["assertions"]` برای دستورالعمل‌هایی که آن فایل را می‌نویسند.
- **منطق گام‌به‌گام:**
  ۱. `program.get("instructions") or []` — گارد None/کلید غایب.
  ۲. برای هر instruction: `writes = instruction.get("writes") or []`.
  ۳. اگر `f"fs:{target}"` (مثل `fs:index.html`) در `writes` نبود → skip.
  ۴. وگرنه `wanted += (instruction.get("test") or {}).get("assertions") or []`.
  ۵. برگرداندن `wanted`.
- **عوارض جانبی:** هیچ؛ با `or []` در هر سه سطح (`instructions`, `writes`, `test/assertions`) در برابر شکل‌های ناقص program مقاوم است.

### ۵.۳) `file_for(target: str, wanted) -> str` — خط ۴۳–۷۵
- **ورودی:** `target` — نام فایل (پسوند ملاک است)؛ `wanted` — لیست/iterable زیررشته‌های الزامی.
- **خروجی:** `str` — محتوای متنی فایل ساختگی که هم برای `executor._STARTERS` (executor.py:90) «شروع‌گر» قابل‌شناسایی دارد، هم هر assertion را داخل خودش دارد (به‌صورت کامنت/کلید/آیتم) و برای `.py`/`.json` واقعاً parse می‌شود.
- **منطق گام‌به‌گام بر اساس پسوند (`os.path.splitext(target)[1].lower()`، خط ۵۲):**
  ۱. `.json` (۵۴–۵۷): دیکشنری `{w.strip('"'): "1"}` → `json.dumps(indent=2) + "\n"`؛ assertion‌ها به‌صورت **کلید با کوتیشن حفظ‌شده** ظاهر می‌شوند و JSON معتبر می‌ماند.
  ۲. `.py`/`.pyi` (۵۸–۶۰): سطر `# <target>`، سپس هر assertion به‌صورت `# <w>`، سپس تابع `_stub()` که `True` برمی‌گرداند — فایل واقعاً سینتکس پایتون دارد.
  ۳. `.js`/`.jsx` (۶۱–۶۴): کامنت‌های `//` + `export default function Stub(){return null}`.
  ۴. `.html` (۶۵–۶۷): doctype + `<html><body>` + assertion‌ها به‌صورت `<!-- w -->`.
  ۵. `.css` (۶۸–۶۹): سطر `/* <target> */` + assertion‌ها به‌صورت `/* w */`.
  ۶. `.sql` (۷۰–۷۱): کامنت `--`.
  ۷. `.md` (۷۲–۷۳): `# <target>` + هر assertion به‌صورت آیتم لیست `- <w>`.
  ۸. هر چیز دیگر (مسیر `.txt` در کامنت خط ۷۴ — یعنی `requirements.txt`): هر assertion یک سطر مستقل (بدون کامنت) و اگر `wanted` خالی باشد پیش‌فرض `"Flask\n"` (خط ۷۵).
- **عوارض جانبی:** هیچ (خالص، بدون IO).

### ۵.۴) کلاس `StubModel` — خط ۷۸–۱۰۴
- **نقش:** callable با امضای `ask_ai` که شمارش می‌کند چه از آن خواسته شده؛ پاسخ تولیدی را می‌توان برای یک target خاص با `answers` بازنویسی کرد تا «شکست مشخص» شبیه‌سازی شود (docstring خط ۸۰–۸۵).
- **صفات کلاس/نمونه:**

| صفت | نوع | مقداردهی | نقش |
|---|---|---|---|
| `self.program` | dict | خط ۸۹ (پارامتر `__init__`) | مرجع برای `assertions_for` در مسیر پاسخ پیش‌فرض |
| `self.answers` | dict | خط ۹۰ — `dict(answers or {})` | بازنویسی پاسخ برای targetهای خاص؛ مقدار می‌تواند `str` یا `callable` باشد |
| `self.calls` | int | خط ۹۱ — `0` | شمارش کل فراخوانی‌ها (هم audit هم تولید) |
| `self.audits` | int | خط ۹۲ — `0` | شمارش فراخوانی‌های audit (پاسخ `{"findings": []}`) |
| `self.targets` | list[str] | خط ۹۳ — `[]` | ترتیب targetهای درخواست‌شده (برای شمارش تکرار با `.count`) |

- **`__init__(self, program, answers=None)` — خط ۸۷–۹۳:** مقداردهی صفات جدول بالا؛ `answers=None` → دیکشنری خالی.
- **`__call__(self, prompt, system="", max_tokens=0, **_)` — خط ۹۴–۱۰۴:**
  ۱. `self.calls += 1`.
  ۲. اگر `"You produce no file"` در `system` بود → `self.audits += 1` و برگرداندن `'{"findings": []}'` (قرارداد audit از assembler.py:941؛ پاسخ JSON خالی یعنی «هیچ یافته‌ای»).
  ۳. `target = target_of(system)` و append به `self.targets`.
  ۴. اگر `target` در `self.answers`: اگر مقدار callable باشد با «تعداد دفعات دیده‌شدن همین target تا این لحظه» صدا زده می‌شود — `reply(self.targets.count(target))` (خط ۱۰۳) — وگرنه خود رشته برگردانده می‌شود. این مکانیزم به تست اجازه می‌دهد پاسخ‌های متفاوت در تلاش‌های اول/دوم بدهد (مثلاً اول خراب، بعد سالم).
  ۵. در غیر این صورت: `return file_for(target, assertions_for(self.program, target))` — پاسخ پیش‌فرضِ «همیشه سالم».
- **عوارض جانبی:** افزایش شمارنده‌ها و append به `self.targets` — state دار؛ thread-safe نیست (تست‌ها تک‌نخشی مصرفش می‌کنند). کال API واقعی ندارد.

### ۵.۵) fixture `reference` (session-scope) — خط ۱۰۷–۱۱۸
- **امضا:** `@pytest.fixture(scope="session")` + `def reference():`
- **خروجی:** تاپل `(blueprint, program)` — `blueprint` خروجی `reference_rom.blueprint()` و `program` خروجی `compiler_engine.compile_blueprint(blueprint)`.
- **منطق گام‌به‌گام:**
  ۱. خط ۱۱۶: import داخل تابع از `lazarus.engine` برای `compiler_engine` و `reference_rom`.
  ۲. خط ۱۱۷: `blueprint = reference_rom.blueprint()`.
  ۳. خط ۱۱۸: return تاپل blueprint و کامپایل آن.
- **نکتهٔ docstring (خط ۱۰۹–۱۱۵):** کامپایل آفلاین و حدوداً یک‌دهم ثانیه است ولی همیشه همان program را می‌دهد؛ پس یک‌بار در سطح session محاسبه و در هر تست deep-copy می‌شود (همان الگوی `test_executor.py:38–44` که fixtureهای `program` و `blueprint` را با `copy.deepcopy(reference[...])` روی این سوار می‌کنند).
- **عوارض جانبی/IO:** import اولیهٔ ماژول‌های src (ممکن است اثرات import-time src مثل خواندن config داشته باشد)؛ بدون IO دیسک در خود fixture. اجرای pytest/موتور در بازبینی جاری ممنوع بود و صرفاً به‌صورت ایستا تحلیل شد.

## ۶) پوشش ترتیبی فایل

| خطوط | چه چیزی هست | چرا لازم است |
|---|---|---|
| ۱–۱۵ | docstring ماژول | تبیین فلسفهٔ stub-vs-mock و ترفند «تولید و بازرسی از یک منبع» |
| ۱۶–۲۰ | importها | json/os/re/pytest |
| ۲۲–۲۳ | کامنت + `_TARGET` | قفل regex روی شکل system prompt assembler |
| ۲۶–۲۹ | `target_of` | استخراج target از prompt؛ قرارداد `""` برای audit |
| ۳۲–۴۰ | `assertions_for` | استخراج الزامات هر فایل از program |
| ۴۳–۷۵ | `file_for` | تولید فایل معتبر به ازای هر پسوند شناخته‌شده + fallback requirements |
| ۷۸–۱۰۴ | `StubModel` | مدل قلابی stateدار با مسیر override و شمارش audit |
| ۱۰۷–۱۱۸ | fixture `reference` | کامپایل یک‌بارهٔ reference blueprint در سطح session |

(خط ۲۱، ۲۴–۲۵، ۳۰–۳۱، ۴۱–۴۲، ۷۶–۷۷، ۱۰۵–۱۰۶: سطرهای خالی جداکننده — بدون محتوا.)

## ۷) بازبینی سخت‌گیرانه

1. **`file_for` خط ۷۵ — تفاوت `.py` با پسوندهای غیر شناخته‌شدهٔ «پایتون‌مانند»:**

   پسوندهایی مثل `.cfg`/`.ini`/`.toml`/`.yaml` به شاخهٔ fallback می‌روند و assertionها به‌صورت **سطر خام بدون کامنت** تزریق می‌شوند؛ برای فایل‌های config ساخت‌یافته، assertions ممکن است به‌عنوان مقدار به هر شکلی که parser بعدی بپذیرد بنشینند. عمدی است (`.txt = requirements.txt`) ولی برای پسوندهای آیندهٔ `executor._STARTERS` ساکت‌ترین شاخه است.

2. **`StubModel.__call__` خط ۹۶ — تشخیص audit با «جستجوی زیررشته» در system:**

   اگر متن prompt تولیدی دیگری (غیر audit) اتفاقاً عبارت `You produce no file` را داشته باشد، فراخوانی به‌اشتباه audit شمرده و پاسخ JSON برمی‌گردد. امروز تنها محل این رشته `assembler.py:941` است؛ این جفت-رشته یک قرارداد متنی شکنجه‌پذیر (brittle string contract) است، نه شمارشی.

3. **`file_for` خط ۵۷ — `.json` با کلیدهای assertion حذف‌شدهٔ کوتیشن:**

   `w.strip('"')` یعنی اگر یک assertion خودش `"` نداشته باشد عیناً کلید می‌شود ولی اگر کوتیشن داشته باشد حذف می‌شود؛ دو assertion متفاوت که فقط در کوتیشن فرق کنند برهم می‌لغزند و دیکشنری دومی را بازنویسی می‌کند (برخلاف شاخه‌های کامنتی که تکرار مشکلی ایجاد نمی‌کند). اثر: تعداد کلیدهای JSON ممکن است کمتر از `len(wanted)` باشد.

4. **`target_of` خط ۲۳ — regex non-greedy تا اولین `.` یا newline:**

   الگو `(.+?)\.?\n` به اولین نقطهٔ ممکن ختم می‌کند؛ نام فایلی که خودش نقطهٔ داخلی دارد (مثل `app.min.js` یا `styles.main.css`) به `app` و `styles` بریده می‌شود — چون non-greedy است و `\.?` اختیاری، regex در اولین `.` توقف می‌کند و `.min.js` را نمی‌گیرد. سپس `file_for` با پسوند خالی/نادرست به شاخهٔ fallback می‌رود و پاسخ دیگر شکل فایل JS را ندارد. در حال حاضر assembler هدف‌ها را چگونه می‌سازد تعیین می‌کند که آیا این لبه فعال می‌شود یا نه؛ برای نام‌های تک‌نقطه‌ای سالم است (خط ۹۵۷ assembler: `{target_file or 'as specified below'}` — حالت `'as specified below'` هم بدون نقطه است و به fallback می‌رود که همان رفتار audit-مانند بدون فایل است).

5. **(fixture `reference` خط ۱۱۸ — خروجی تاپل بدون type-hint/درست‌نمایی:** مصرف‌کننده باید بداند `reference[0]` = blueprint و `reference[1]` = program؛ اگر تستی ترتیب را برعکس فرض کند خطا در زمان اجرای تست ظاهر می‌شود نه در fixture. قرارداد shape فقط در docstring است — هزینهٔ خوانایی پایین، باگ‌پذیری بالاتر.)

## ۸) اتصال‌ها

**چه کسانی این فایل را مصرف می‌کنند (Grep در tests/):**
- `tests/test_executor.py:18` → `from conftest import StubModel, file_for`
  - `:49` `StubModel(program, answers)`؛ `:149` `StubModel(program)`؛ `:317`/`:323` `StubModel({})`
  - `:225` و `:348` `file_for(target, wanted)`؛ `:348` با assertions دستی `["def create_app", "CORS", "register_blueprints"]`
  - کلاس‌های مشتق: `:269` `_DeafAuditor(StubModel)` و `:326` `_Recording(StubModel)`
- fixture `reference` → به‌طور غیرمستقیم از طریق fixtureهای خود `test_executor.py:38` (`def program(reference)`) و `:44` (`def blueprint(reference)`) مصرف می‌شود (الگوی deep-copy).

**این فایل چه چیزهایی را مصرف می‌کند:**
- `src/lazarus/engine/compiler_engine.compile_blueprint` (خط ۱۱۸)
- `src/lazarus/engine/reference_rom.blueprint` (خط ۱۱۷)
- رشته‌های قراردادی src: `assembler.py:957` (`You write that one file: `) و `assembler.py:941` (`You produce no file`) و `executor.py:90` (`_STARTERS` — به‌صورت مفهومی، بدون import)

**برعکس، در src/** هیچ اشاره‌ای به conftest وجود ندارد (لازم هم ندارد؛ conftest فقط جهان تست است).
