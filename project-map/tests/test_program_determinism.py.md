# مستند کامل فایل `tests/test_program_determinism.py`

> تولیدشده در بازبینی عمیق ۴-عاملی LAZARUS · commit 00c699e · tag v5.13.3 · 2026-10-16

## ۱) شناسنامه

| ویژگی | مقدار |
|---|---|
| مسیر | `tests/test_program_determinism.py` |
| تعداد خطوط | 53 (`wc -l`) |
| حجم | 2013 بایت (`stat -c %s`) |
| نوع فایل | پایتون — ماژول تست pytest |
| جایگاه در پکیج | `tests/` — کوچک‌ترین قراردادسنج موتور؛ دروازهٔ خلوت کامپایلر |
| نقش یک‌خطی | اثبات اینکه کامپایلر تابع خالصِ `(blueprint, profile)` است: خروجی ذخیره‌شده ساعتِ دیوار حمل نمی‌کند و دو کامپایلِ همان ورودی، یکسان‌اند |

محتوای تستی: **4 تابع تست** + 1 helper. docstring (1-11) انگیزه را دقیق روایت می‌کند: دو فیلد `compiled_at` (در source) و `checked_at` (در validation) ادعای خلوت را می‌شکستند و self-check آفلاین مجبور بود پیش از مقایسه آن‌ها را null کند — یعنی «چک، فقط modulo همان ناخالصی که برای گرفتنش وجود داشت، هویت را اثبات می‌کرد». ساعت‌ها حذف شده‌اند و این تست‌ها بدون هیچ ماسکی مقایسه می‌کنند؛ «diff بین دو program.json یعنی تغییر واقعی طراحی، همان چیزی که اسناد رویش تکیه دارند».

## ۲) جایگاه در معماری

این فایل انتهای خط تولید کامپایلر را قفل می‌کند: `compiler_engine.compile_blueprint` (کامپایل آفلاین ROM مرجع) → `save_program`/`load_program` (دیسک، نوشتن اتمیک) → `blank_program` (برنامهٔ سفید از BLANK_PATH). چون همهٔ artifacts برنامه (program.json) باید قابل diff و قابل اعتماد بین دو اجرا باشند — پایهٔ مستندسازی و self-check — هر نشت زمان/تصادف به این قرارداد خیانت است. در پایپ‌لاین LAZARUS این فایل هیچ caller‌ای در `src/` ندارد؛ نقشش نگهبانی مستقل است که اگر کسی دوباره فیلد ساعت یا عنصر تصادفی به خروجی کامپایل اضافه کند، بی‌درنگ می‌میرد. هم‌نشینی: `tests/test_isa_contract.py` روی «محتوای قرارداد» و این فایل روی «تکرارپذیری همان محتوا» تمرکز دارند.

## ۳) وابستگی‌ها

| واردشده | از کجا | دقیقاً برای چه |
|---|---|---|
| `json` | stdlib (خط 13) | `json.dumps` در `_canonical` (:21) و در دو assert رشته‌ای (:34-35) |
| `tempfile` | stdlib — **داخل تابع** (:39) | `TemporaryDirectory` برای round-trip دیسکی |
| `Path` | `pathlib` — **داخل تابع** (:40) | ساخت مسیر `program.json` موقت (:44) |
| `compiler_engine as ce` | `lazarus.engine` (خط 15) | `compile_blueprint` (:25، :26، :31، :42)، `save_program` (:45)، `load_program` (:46)، `blank_program` (:51) |
| `reference_rom` | `lazarus.engine` (خط 16) | `blueprint()` (:25، :26، :31، :42 — reference_rom.py:1131) |

## ۴) ثابت‌ها و متغیرهای سطح ماژول

فایل هیچ ثابت سطح ماژولی ندارد. تنها رشته‌ای که قرارداد را نام می‌برد داخل docstring و خودِ assertهاست: `"compiled_at"` و `"checked_at"` (literal در :32، :34، :52-ish و :33، :35، :53) — ممنوعیت‌های متنی، بدون ثابت مشترک.

## ۵) کلاس‌ها و توابع

### ۵.۱) helper

#### `def _canonical(program: dict) -> str` — خطوط 19-21
- **ورودی/خروجی:** دیکشنری برنامه → متن JSON یکدست با `ensure_ascii=False, sort_keys=True` (21).
- **منطق:** docstring می‌گوید «متن مقایسه‌پذیر با هیچ ماسکی: کلیدهای مرتب، همهٔ فیلدها» — یعنی برخلاف گذشته، هیچ فیلدی پیش از مقایسه پاک یا null نمی‌شود؛ تنها نرمال‌سازیِ مجاز، مرتب‌سازی کلیدهاست.
- **پیامد مهم:** مقایسه محتواست نه ترتیب درج کلیدها؛ ترتیب عناصر لیست‌ها (دستورها، issues) سر جایش محک زده می‌شود چون `json.dumps` ترتیب لیست را حفظ می‌کند.

### ۵.۲) تست‌ها — قالب: «نام | سناریو | گام‌ها | assertهای کلیدی | چه قراردادی قفل می‌شود»

| نام (خط) | سناریو | گام‌ها | assertهای کلیدی | قرارداد قفل‌شده |
|---|---|---|---|---|
| `test_two_compiles_are_byte_identical_with_nothing_masked` (24-27) | دو کامپایل پشت‌سرهم از همان ROM مرجع باید یکسان باشند | دو بار `ce.compile_blueprint(reference_rom.blueprint())` (:25-26)؛ مقایسهٔ `_canonical` هر دو (:27) | `_canonical(program) == _canonical(again)` | خلوت کامپایلر درون-پردازه‌ای: بدون seed/زمان/تکرارشمرده در خروجی |
| `test_the_compiled_program_carries_no_wall_clock` (30-35) | ساعت دیوار به هر شکلی ممنوع | یک کامپایل (:31) | `"compiled_at" not in program["source"]` (:32)؛ `"checked_at" not in program["validation"]` (:33)؛ `"compiled_at" not in json.dumps(program)` (:34)؛ `"checked_at" not in json.dumps(program)` (:35) | حذف تاریخی دو فیلد — حتی در عمیق‌ترین گوشه‌های درخت JSON ردپایی نماند (دو assert آخر تمام متن را می‌گردند) |
| `test_save_and_reload_round_trips_the_exact_bytes` (38-47) | دیسک نباید چیزی کم/زیاد کند | در `TemporaryDirectory` (:43): `Path(tmp)/"program.json"` (:44)؛ `ce.save_program(program, str(path))` (:45)؛ `ce.load_program(str(path))` (:46)؛ مقایسهٔ canonical (:47) | `_canonical(reloaded) == _canonical(program)` | round-trip اتمیک (`atomic_write` در compiler_engine.py:106 با `json.dumps(indent=2, ensure_ascii=False)`) بدون دست‌برداری داده |
| `test_the_blank_contract_hands_out_no_clock_keys` (50-53) | حتی نقطهٔ شروع خالی هم ساعت ندارد | `blank = ce.blank_program()` (:51) | `"compiled_at" not in blank["source"]` (:52)؛ `"checked_at" not in blank["validation"]` (:53) | BLANK_PATH (قابل‌ویرایش کاربر در روند live) هم از همان قرارداد پیروی می‌کند |

**کلاس کمکی وجود ندارد؛ fixture هم وجود ندارد** — هر تست کامپایل خودش را می‌سازد (4 کامپایل تازه در هر اجرا؛ هزینهٔ هرکدام طبق docstring conftest ~0.1s).

## ۶) پوشش ترتیبی فایل

| خطوط | چه چیزی هست | چرا لازم است |
|---|---|---|
| 1-11 | docstring: ادعای خلوت، تاریخچهٔ دو فیلد ساعت، منطق «مقایسهٔ بی‌ماسک» و پیامد docs | شرط خواندن هر چهار تست؛ چرا «بدون ماسک» مهم است |
| 13-16 | importهای سطح ماژول (`json`, `ce`, `reference_rom`) | هستهٔ مشترک تست‌ها؛ import موقت‌ها (tempfile/Path) عمداً داخل تست |
| 19-21 | helper `_canonical` | تنها نقطهٔ نرمال‌سازی مجاز (sort_keys) |
| 24-27 | `test_two_compiles_are_byte_identical_with_nothing_masked` | اثبات تکرارپذیری |
| 30-35 | `test_the_compiled_program_carries_no_wall_clock` | ممنوعیت صریح و سراسری دو کلید ساعت |
| 38-47 | `test_save_and_reload_round_trips_the_exact_bytes` | پایداری از دیسک |
| 50-53 | `test_the_blank_contract_hands_out_no_clock_keys` | پاک بودن برنامهٔ سفید |

پوشش از خط 1 تا 53 بدون شکاف.

## ۷) بازبینی سخت‌گیرانه

1. **:19-21 ↔ compiler_engine.py:104-106 — شکاف بین ادعای docstring و مکانیزم.** docstring می‌گوید «compare the raw bytes»، اما `_canonical` با `sort_keys=True` ترتیب درج کلیدها را ماسک می‌کند و `save_program` هم `json.dumps(..., indent=2)` **بدون** `sort_keys` می‌نویسد. نتیجه: دو کامپایل با محتوای یکسان ولی ترتیب کلیدِ متفاوت از این تست‌ها می‌گذرند در حالی که فایل‌های روی دیسکشان بایت‌به‌بایت فرق دارد — تست «تکرارپذیری محتوا» را قفل می‌کند، نه «تکرارپذیری بایت فایل». مقایسهٔ مستقیم بایت فایل (یا `sort_keys` در save) این شکاف را می‌بندد.
2. **:24-27 — دامنهٔ تک‌پردازه‌ای.** هر دو کامپایل در همان فرایند و همان interpreter اجرا می‌شوند؛ `PYTHONHASHSEED` و وابستگی به نسخه/پلتفرم آزموده نمی‌شود. البته sort_keys اثر hash-seed را روی مقایسه خنثی می‌کند، پس گیت فعلی از ناپایداری key-order عبور می‌کند و فقط ناپایداری محتوایی (از جمله ترتیب لیست‌ها) را می‌گیرد — محدودیت آگاهانه اما نامستند.
3. **:34-35 — `json.dumps` بدون `sort_keys` برای جست‌وجوی رشته.** دو assert پایانی روی رشتهٔ ترتیب‌دار-به-درج می‌گردند؛ برای تست «غیبت زیررشته» بی‌ضرر است (غیبت، مستقل از ترتیب است)، فقط اگر روزی کلید ساعت داخل یک مقدارِ رشته‌ای تو در تو باشد باز هم گرفته می‌شود — یعنی این دو assert قوی‌تر از دوی اول‌اند و خوب است که هست.
4. **:39-40 — import داخلی `tempfile`/`Path`.** سبکِ ناسازگار با :13-16؛ دلیلی (کاهش هزینهٔ import) قابل‌دفاع است ولی چون فقط یک تست مصرفش می‌کند، خوانایی را کمی می‌شکند.
5. **هیچ fixture/session-reuse‌ای.** چهار کامپایل کامل تازه در هر اجرا؛ هم‌الگوی `test_isa_contract.py:30-31` و برخلاف fixture جلسه‌ای `reference` در conftest — بدهی کم‌اثر الگویی، نه باگ.
6. **«یافت نشد» در سایر سنجه‌ها:** TODO/کد مرده/ریسک امنیتی در این فایل یافت نشد؛ فایل هیچ IO بیرون از tmp و هیچ شبیه‌سازی زمانی ندارد.

## ۸) اتصال‌ها

**این فایل چه می‌خواند/فرا می‌خواند:**
- `lazarus.engine.compiler_engine` — `compile_blueprint` (:1692)، `save_program` (:104-106؛ نوشتن اتمیک `indent=2` بدون `sort_keys`)، `load_program` (:96-101؛ `CompileError` اگر dict بدون `instructions`)، `blank_program` (:91-93؛ خواندن BLANK_PATH).
- `lazarus.engine.reference_rom` — `blueprint()` (:1131) به‌عنوان تنها منبع ورودی.
- `tests/conftest.py` — هم‌نشینی الگویی؛ fixture `reference` آن استفاده نمی‌شود.

**چه کسانی این فایل را مصرف می‌کنند:**
- در `src/` و `tests/`: هیچ import یا فراخوانی‌ای به این فایل وجود ندارد (نگهبان مستقل).
- ارجاع متنی: فقط اسناد همین بازبینی — `project-map/src/lazarus/engine/reference_rom.py.md`، `project-map/src/lazarus/engine/isa.py.md`، `project-map/src/lazarus/engine/assembler.py.md`، `project-map/src/lazarus/modules/projects.py.md`. اجرا از مسیر جمع‌کنندهٔ pytest/CI است.
