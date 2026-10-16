# گزارش ممیزی مستقل: کامپایلر، ISA، اسمبلر و ویرایشگر فایل

**شناسهٔ حوزه:** 03-compiler-isa-assembler  
**دامنهٔ بررسی:** `compiler_engine.py`، `compiler_runner.py`، `isa.py`، `assembler.py`، `editor.py`، `reference_rom.py`، `test_runner.py`، پروفایل‌ها و قالب‌های JSON مرتبط  
**روش:** بازخوانی مستقیم کد اجرایی و آزمون‌های فعلی، کامپایل/اسمبل آفلاین `reference_rom`، بازتولیدهای کنترل‌شده در دایرکتوری‌های موقت، و اجرای آزمون‌ها. اسناد پیشین به‌عنوان اثبات استفاده نشده‌اند.  
**نتیجهٔ کلی:** دو ایراد **High** و چهار مورد **Medium** تأیید شد. کنترل‌های مهمی برای determinism، محافظت در برابر path traversal معمول و جلوگیری از overwrite وجود دارد، اما یک خروجی استانداردِ frontend ذاتاً فاقد فایل‌های UI لازم است؛ و دو مرز امنیتی ویرایشگر (TOCTOU و journal) قابل دور زدن/اعتماد نادرست هستند.

## دامنه و شواهد اجرایی

### بررسی‌های انجام‌شده

| بررسی | نتیجه |
|---|---|
| `python3 -m py_compile` روی تمام فایل‌های Python تخصیص‌یافته | موفق |
| parse کردن هر سه قالب `engine/json/*.json` | موفق |
| `PYTHONPATH=src python3 -m lazarus.engine.test_runner --offline` | **221/221 PASS**، بدون فراخوانی API |
| آزمون‌های متمرکز موجود (`test_editor`, `test_isa_contract`, `test_runner_hygiene`, `test_program_determinism`, `test_quick_mode`) | **73 PASS** |
| کل suite با محیط مجزای pytest | **535 PASS، 1 XPASS** در 29.24s |
| کامپایل و اسمبل آفلاین `reference_rom.blueprint()` | برنامه معتبر و deterministic؛ بازتولیدهای اختصاصی زیر رفتار معیوب را نشان دادند |

> عبور آزمون‌های موجود به معنی عدم وجود ایراد نیست: موارد زیر یا اصلاً test نشده‌اند یا تنها با fixture مرجعِ خوش‌ساخت پوشش داده شده‌اند.

---

# یافته‌های تأییدشده

## CMP-UI-001 — خروجی استاندارد فایل پیاده‌سازی کامپوننت‌های پایهٔ UI را تولید نمی‌کند

**شدت: High**  
**رده:** صحت کد تولیدشده / نقض قرارداد profile

### محل دقیق

- `src/lazarus/engine/profiles/flask_react_sqlite.py:80` — تنها مسیر UI پایه، `frontend/src/ui/contract.md` است.
- `src/lazarus/engine/profiles/flask_react_sqlite.py:615-630` — `EMIT_UI_CONTRACT` فقط یک **سند Markdown قرارداد** تولید می‌کند، نه کد کامپوننت.
- `src/lazarus/engine/profiles/flask_react_sqlite.py:362-370` — prompt کامپوننت‌ها الزام می‌کند هر کامپوننت پایه از `frontend/src/ui/` import شود.
- `src/lazarus/engine/profiles/flask_react_sqlite.py:372-380` — صفحات باید از کامپوننت‌های پایه/کامپوننت‌های `frontend/src/components/` تشکیل شوند.
- `src/lazarus/engine/profiles/flask_react_sqlite.py:640-647` — 28 نام (از جمله `Button`، `Input`، `Table`، `Pagination`) به‌عنوان `BASE_COMPONENTS` معرفی شده‌اند.
- `src/lazarus/engine/compiler_engine.py:897-903` — selector هر کامپوننتی را که در `BASE_COMPONENTS` باشد صریحاً skip می‌کند.
- `src/lazarus/engine/compiler_engine.py:929-947` و `1123-1134` — صفحات نیز وابستگی فایل یا RAM برای آن کامپوننت‌های skip‌شده دریافت نمی‌کنند.
- `src/lazarus/engine/assembler.py:837-843` — حتی declaration قرارداد به مدل می‌گوید primitiveها را از `frontend/src/ui/` import کند.

### شواهد و مسیر بازتولید

1. `compile_blueprint(reference_rom.blueprint())` اجرا شد.
2. `reference_rom` در صفحهٔ home صریحاً `Pagination` را نام می‌برد و کامپوننت‌های تولیدشده نیز طبق rules مجاز به استفاده از primitiveهایی مانند `Input`، `Table` و `Button` هستند.
3. تمام `fs:` writes برنامهٔ استاندارد فیلتر شد. تنها خروجی زیر `frontend/src/ui/` این بود:

```text
EMIT_UI_CONTRACT  fs:frontend/src/ui/contract.md
```

4. هیچ فایل `.jsx`/`.js` برای هیچ‌یک از 28 primitive وجود ندارد. جست‌وجوی کل executable tree نیز producer یا asset بسته‌بندی‌شده‌ای برای `frontend/src/ui/` نیافت.
5. هم‌زمان prompt هر `EMIT_COMPONENT` در fixture واقعاً این الزام را دارد: «Every base component it uses comes from `frontend/src/ui/`». بنابراین خروجی منطبق با prompt، importی به مسیری می‌سازد که برنامه هرگز ایجاد نکرده است.

### اثر

ساخت استاندارد React به‌طور سیستماتیک در معرض import-resolution failure است. گزینه‌های مدل هر دو بد هستند: یا قرارداد را رعایت کند و import شکسته تولید شود، یا برای جلوگیری از آن primitive را locally بازسازی/markup خام بنویسد و قرارداد frozen UI را نقض کند. `VERIFY import_sanity` یک prompt مدل و مرحله‌ای پس از تولید است؛ جایگزین producer واقعی یا بررسی deterministic پیش از build نیست.

### پیش‌شرط

هر برنامهٔ `depth="standard"` که صفحه/کامپوننتی از primitiveهای اعلام‌شده استفاده کند؛ این پیش‌شرط در fixture مرجع حاضر است (`Pagination`) و در UI معمول اجتناب‌ناپذیر است.

### اصلاح پیشنهادی

1. یک opcode/مرحلهٔ bootstrap واقعی برای پیاده‌سازی primitiveها اضافه شود (یک فایل برای هر primitive یا یک package/export index) و برای هر فایل `fs:` و `ram:` declaration ثبت گردد.
2. فقط در صورتی از selector حذف شوند که primitiveها **واقعاً** به‌عنوان asset versioned و قابل‌کپی در project وجود داشته باشند؛ در آن حالت compiler باید آن assetها را در manifest writes وارد کند.
3. `EMIT_COMPONENT` و `EMIT_PAGE` باید RAM dependency متناظر با primitiveهای مورد استفاده داشته باشند.
4. آزمون regression: reference program باید producerهای واقعی زیر `frontend/src/ui/` داشته باشد و importهای استخراج‌شده از خروجی‌های UI باید به فایل‌های manifest resolve شوند.

---

## EDT-PATH-002 — بررسی symlink در ویرایشگر دچار TOCTOU است و confinement را دور می‌زند

**شدت: High**  
**رده:** ضعف امنیتی نوشتن فایل / path confinement

### محل دقیق

- `src/lazarus/engine/editor.py:154-171` — `_full()` هر component را با `os.path.islink()` بررسی و سپس فقط با `abspath` containment را چک می‌کند.
- `src/lazarus/engine/editor.py:304-309` — `create()` پس از `_full()` هنوز `_check_room()` و سپس `_put()` را اجرا می‌کند؛ در این فاصله lock یا descriptor امنی نگه نمی‌دارد.
- `src/lazarus/engine/editor.py:288-293` — `_put()` directory را ایجاد و `atomic_write()` را با path متنی فراخوانی می‌کند.
- `src/lazarus/engine/lib.py:578-592` — `atomic_write()` با `os.makedirs`، `mkstemp(dir=...)` و `os.replace` روی همان path عمل می‌کند؛ symlink جدید در parent directory را دنبال می‌کند.

### شواهد و بازتولید کنترل‌شده

در دو `TemporaryDirectory`، یک `Editor(root, journal=False)` ساخته شد. بعد از بازگشت `_full('backend/escaped.txt')` و قبل از `_put()`، دایرکتوری `root/backend` به symlink مقصد بیرونی تعویض شد. سپس:

```python
ed.create('backend/escaped.txt', 'outside\n')
```

خروجی بازتولید:

```text
OUTSIDE_WRITTEN outside
ROOT_PATH_IS_LINK True
```

یعنی `escaped.txt` خارج از root پروژه نوشته شد. این آزمون source محصول را تغییر نداد و تنها زمان‌بندی race را deterministically شبیه‌سازی کرد.

### اثر

فرآیندی که بتواند بین check و write یک parent directory پروژه را rename/symlink کند، می‌تواند خروجی model/executor را با سطح دسترسی process به مسیر دلخواه خارج از root هدایت کند. `overwrite()` این خطر را به overwrite فایل بیرونی نیز گسترش می‌دهد. این با ادعای اصلی module («confined … refused») در تضاد است.

### پیش‌شرط

یک مهاجم/فرآیند concurrent باید امکان تغییر نام یا ساخت symlink در root پروژه را در همان بازهٔ کوتاه داشته باشد. محتوای صرفِ پاسخ مدل به تنهایی symlink نمی‌سازد؛ بنابراین شدت با وجود اثر write-outside-root به **High** محدود شده و نه Critical.

### اصلاح پیشنهادی

- به path string پس از preflight اعتماد نشود. traversal و write با descriptorهای directory انجام شود: `openat`/`dir_fd` همراه `O_NOFOLLOW` برای هر component، و temp file با همان `dir_fd` ایجاد و replace شود.
- در صورت عدم امکان API descriptor-safe، root در محیط اختصاصی/غیرقابل‌نوشتن برای فرایندهای دیگر ایجاد شود و قبل/بعد از write با `lstat` و inode chain کنترل شود؛ این fallback به قدرت راهکار اول نیست.
- برای `create`, `overwrite`, `extend`, `delete` آزمون race با تعویض **parent directory** اضافه شود، نه فقط symlink موجود در زمان preflight.

---

## EDT-JRN-003 — journal معتبر اما متعلق به root دیگر بدون اعتبارسنجی اجرا و فایل‌های پروژهٔ فعلی را حذف می‌کند

**شدت: Medium**  
**رده:** ایمنی rollback / تمامیت داده

### محل دقیق

- `src/lazarus/engine/editor.py:213-227` — `_load_journal()` صرفاً JSON را parse و `entries` را بارگذاری می‌کند؛ فیلد `root` نه مقایسه و نه canonicalize می‌شود و schema entry کنترل نمی‌شود.
- `src/lazarus/engine/editor.py:231-236` — هنگام نوشتن، `root` در journal ثبت می‌شود، اما هیچ‌وقت مصرف نمی‌شود.
- `src/lazarus/engine/editor.py:350-377` — `undo()` entry بارگذاری‌شده را معتبر فرض می‌کند.
- `src/lazarus/engine/editor.py:434-451` — `_reverse()` برای entry با `backup is None` فایل path را حذف می‌کند.

### شواهد و بازتولید

در یک root موقت، ابتدا `victim.txt` با محتوای `keep me` ساخته شد. سپس فایل زیر به شکل **JSON معتبر** در `.lazarus/editor_journal.json` قرار گرفت:

```json
{
  "root": "/unrelated/old/project",
  "entries": [
    {"op":"create", "path":"victim.txt", "backup":null, "at":"x"}
  ]
}
```

سپس `Editor(current_root).undo()` اجرا شد. خروجی:

```text
LOADED_ENTRIES [{'op': 'create', 'path': 'victim.txt', 'backup': None, 'at': 'x'}]
UNDO_RESULT ['victim.txt']
VICTIM_EXISTS_AFTER_UNDO False
```

پس journal کپی‌شده/قدیمی که صراحتاً root دیگری را ثبت کرده بود، فایل جاری را حذف کرد.

### اثر

جابجایی، restore کردن یا بازکردن پروژه‌ای که `.lazarus` آن از build قبلی/پروژه دیگر باقی مانده است می‌تواند rollback/undo را روی فایل‌های نامرتبط root جدید اعمال کند. چون rollback برای recovery پس از failure طراحی شده، این یک مسیر حذف غیرمنتظرهٔ داده است. confinement مانع خروج از root می‌شود، اما از حذف فایل‌های درستِ داخل root فعلی محافظت نمی‌کند.

### پیش‌شرط

وجود journal معتبر ولی stale/copy شده در root هدف، سپس فراخوانی `undo()` یا `rollback()`؛ برای حملهٔ عمدی، journal باید توسط فرد/فایلی خارج از trusted state ساخته شده باشد.

### اصلاح پیشنهادی

1. در load، `root` را با root canonical فعلی مقایسه کنید؛ mismatch باید journal را quarantine/reset کند، نه replay.
2. schema سخت‌گیرانه اعمال شود: `entries` فقط list، `op` در allowlist، `path` با `_vet_relative` معتبر، `backup` فقط basename امن و `at` string باشد.
3. journal را با یک run/build identifier و start checkpoint تفکیک کنید تا rollback build تازه، تاریخچهٔ build قبلی را replay نکند.
4. پیش از recovery از کاربر/runner تأیید صریح بگیرید و گزارش دهید کدام run بازیابی می‌شود.
5. regression test برای root mismatch و journal copy/stale اضافه شود.

---

## ISA-PATH-004 — ISA دو آدرس `fs:` متفاوت را معتبر می‌داند، اما Editor آن‌ها را یک فایل می‌داند

**شدت: Medium**  
**رده:** ناسازگاری ISA–runtime / صحت schedule

### محل دقیق

- `src/lazarus/engine/isa.py:70` — regex آدرس، slashهای تکراری در path را می‌پذیرد.
- `src/lazarus/engine/isa.py:81-99` — `parse_address()` فقط `..` و absolute fs path را رد می‌کند؛ canonicalization انجام نمی‌دهد.
- `src/lazarus/engine/isa.py:482-489` — `check_protection()` writerهای فایل را بر اساس string خام می‌شمارد.
- `src/lazarus/engine/editor.py:85-103` — `_vet_relative()` componentهای خالی را حذف و path را با یک slash canonical می‌کند.

### شواهد و بازتولید

یک برنامهٔ کامپایل‌شده و معتبر از fixture مرجع deep-copy شد. write مربوط به `README.md` از `fs:README.md` به `fs:backend//config.py` تغییر کرد، در حالی که write RAM همان instruction حفظ شد. برنامه همچنان یک writer معمولی برای `fs:backend/config.py` داشت.

```text
isa.validate_program(modified_instructions) == []
```

اما اجرای جداگانه در Editor نتیجه داد:

```text
Editor.create('backend//config.py', 'first')  # به backend/config.py normalise شد
Editor.create('backend/config.py', 'second')
# EditorError: already exists: backend/config.py
```

پس verifier ISA برنامه‌ای را legal می‌داند که executor مطابق contract خودش قادر به تکمیل آن نیست.

### اثر

برنامهٔ ذخیره‌شدهٔ دست‌کاری‌شده، یک compiler/profile جایگزین، یا یک bug تولید path می‌تواند از `--verify` عبور کند اما در زمان ساخت، با write-once failure متوقف شود. همچنین جلوگیری compiler از writer تکراری، روی canonical filesystem target اعمال نمی‌شود. کنترل خوب Editor از overwrite جلوگیری می‌کند، اما فقط پس از شروع build و هزینه/آثار قبل از failure.

### پیش‌شرط

آدرس `fs:` غیرcanonical باید به برنامه برسد (مثلاً program JSON خارجی یا profile جدید/معیوب). profileهای فعلی چنین pathی تولید نکردند؛ این یک نقص trust boundary و compatibility است، نه failure مشاهده‌شده در fixture سالم.

### اصلاح پیشنهادی

- یک canonicalizer مشترک و side-effect-free برای `fs:` بین ISA و Editor تعریف کنید.
- در ISA slash خالی و `.` را رد کنید (و در صورت قرارداد cross-platform، قواعد نام فایل Editor را نیز بازاستفاده کنید).
- `check_protection()` writerهای filesystem را با canonical path کلیدگذاری کند.
- آزمون mutation شامل `a//b`, `a/./b` و spellings معادل را اضافه کنید و انتظار داشته باشید `validate_program()` خطا دهد.

---

## EDT-SCALE-005 — journal و هزینهٔ نوشتنش نامحدود است، با وجود سقف backup

**شدت: Medium**  
**رده:** قید پرریسک طراحی / مقیاس‌پذیری و قابلیت اطمینان

### محل دقیق

- `src/lazarus/engine/editor.py:110-115` — `BACKUP_KEEP=200` فقط به backups اشاره دارد.
- `src/lazarus/engine/editor.py:228-237` — هر mutation به `self._entries` افزوده و کل آرایهٔ history با `json.dumps(...)` دوباره نوشته می‌شود.
- `src/lazarus/engine/editor.py:239-254` — `_prune_backups()` فقط فایل backupها را حذف می‌کند؛ خود entries را هرگز compact/prune نمی‌کند.

### شواهد

در یک root موقت، یک create و 250 overwrite انجام شد. خروجی:

```text
ENTRY_COUNT 251
BACKUP_COUNT 200
JOURNAL_BYTES 31415
```

بنابراین cap مستند backup اعمال شد، ولی ledger همچنان بدون bound رشد می‌کند. با هر mutation، serialization و نوشتن کامل journal نیز متناسب با همهٔ mutationهای تاریخی است؛ هزینهٔ تجمعی برای sequence طولانی، quadratic می‌شود.

### اثر

در repair loopهای طولانی، پروژه‌های persistent، یا سرویس‌هایی که فایل‌ها را چندبار بازنویسی می‌کنند، latency، disk I/O و اندازهٔ journal بدون حد افزایش می‌یابد؛ در نهایت می‌تواند منجر به پر شدن disk یا کندی/timeout شود. `BACKUP_KEEP` ظاهراً یک bound القا می‌کند اما bound کامل durability state نیست.

### پیش‌شرط

تعداد mutationها باید از عمر یک build مرجع بیشتر شود؛ این به‌ویژه در retry/repairهای طولانی یا reuse همان project root محتمل است.

### اصلاح پیشنهادی

- journal را run-scoped کنید و در checkpoint موفق، compact snapshot بسازید یا history کامل را archive/delete کنید.
- سقف صریح برای entries/bytes تعریف و رفتار recovery پس از آن را مستند کنید.
- به جای rewrite کامل در هر mutation از append-only WAL با fsync مناسب و snapshot دوره‌ای استفاده کنید.
- آزمون performance/size برای هزاران mutation و assertion روی bound journal اضافه شود.

---

## CMP-INP-006 — حالت `--lenient` روی containerهای malformed با exception داخلی می‌ریزد، نه `CompileError`

**شدت: Medium**  
**رده:** اعتبارسنجی ورودی / قابلیت اطمینان CLI/API

### محل دقیق

- `src/lazarus/engine/compiler_engine.py:149-174` — `build_symbols()` برای `enums` و `use_cases` مستقیماً `.get()` روی هر item می‌زند.
- `src/lazarus/engine/compiler_engine.py:184-201` — `_modules`, `_tables`, `_screens`, `_endpoints` فرض می‌کنند parent container یک dict است.
- `src/lazarus/engine/compiler_engine.py:1713-1720` — با `strict=False` errorهای validator gate نمی‌شوند.
- `src/lazarus/engine/compiler_runner.py:239-242` و `319-325` — `--lenient` رسماً یک مسیر CLI عرضه‌شده است، اما فقط `CompileError` را مدیریت می‌کند.

### شواهد و بازتولید

روی `reference_rom.blueprint()` سه mutation و سپس `compile_blueprint(..., strict=False)` اجرا شد:

| mutation | نتیجهٔ واقعی |
|---|---|
| `enums = ["not-an-object"]` | `TypeError: string indices must be integers, not 'str'` |
| `architecture = "not-an-object"` | `AttributeError: 'str' object has no attribute 'get'` |
| `use_cases = ["not-an-object"]` | `AttributeError: 'str' object has no attribute 'get'` |

این‌ها `CompileError` نیستند؛ در CLI به traceback خام منتهی می‌شوند. با strict پیش‌فرض، failure معمولاً زودتر gate می‌شود، اما `--lenient` دقیقاً برای عبور از validation errors ارائه شده است.

### اثر

پاسخ ناقص/بدشکل مدل یا blueprint ویرایش‌شده در حالت advertised lenient، pipeline را با خطای داخلی و بدون diagnostic قابل‌استفاده متوقف می‌کند. این رفتار با help متناظر (`compile even when ... validation reports errors`) سازگار نیست و recovery را دشوار می‌کند.

### پیش‌شرط

کاربر/API از `strict=False` یا CLI `--lenient` استفاده کند و container بدشکل در blueprint حاضر باشد.

### اصلاح پیشنهادی

- قبل از selection، یک structural gate مستقل ایجاد کنید که dict/list بودن همهٔ containerها را بررسی و `CompileError` حاوی JSON Pointer/field path برگرداند.
- یا accessorها را total و defensive کنید، اما دادهٔ حذف‌شده را به‌جای silently skip شدن به validation issue تبدیل کنید.
- CLI باید exceptionهای expected parsing/shape را به پیام کنترل‌شده تبدیل کند.
- regression tests جدول بالا را در هر دو strict mode اضافه کنند.

---

## EDT-JRN-007 — JSON صحیح ولی با root type نامعتبر، recovery ویرایشگر را crash می‌کند

**شدت: Low**  
**رده:** قابلیت اطمینان recovery

### محل دقیق

- `src/lazarus/engine/editor.py:216-227` — exception handler فقط `OSError` و `ValueError` را می‌گیرد؛ بعد از parse، `data.get(...)` بدون اطمینان از dict بودن اجرا می‌شود.

### شواهد

فایل journal حاوی JSON کاملاً معتبر `[]` قرار داده شد. `Editor(root)` به جای reset امن، نتیجه زیر را داد:

```text
AttributeError: 'list' object has no attribute 'get'
```

این با توضیح کد که journal «corrupt» نباید build را متوقف کند، تناقض دارد. test موجود فقط JSON syntax-invalid (`{not json at all`) را پوشش می‌دهد، نه JSON valid با schema/type غلط.

### اثر و پیش‌شرط

یک journal truncate/دست‌کاری‌شده که هنوز JSON معتبر است، restart/recovery را متوقف می‌کند. اثر مستقیم DoS محلی است؛ حذف/نوشتن فایل در این بازتولید رخ نداد.

### اصلاح پیشنهادی

پس از parse، `isinstance(data, dict)` و `isinstance(entries, list)` را الزام کنید و schema هر entry را validate کنید؛ هر خطا باید journal را quarantine/reset و علت را ثبت کند. آزمون‌های `[]`, `{}`, `{"entries": "x"}` و entries غیر-dict را اضافه کنید.

---

## ISA-VAL-008 — validator ISA فیلد هزینه را validate نمی‌کند و برای لیست mixed-type به جای گزارش مشکل crash می‌کند

**شدت: Low**  
**رده:** اعتبارسنجی instruction / قابلیت اطمینان verifier

### محل دقیق

- `src/lazarus/engine/isa.py:280-282` — `est_tokens` required است.
- `src/lazarus/engine/isa.py:309-388` — هیچ type/range validation برای `est_tokens` وجود ندارد.
- `src/lazarus/engine/isa.py:326-341` — پیش از validate کردن نوع تک‌تک عناصر address، `sorted(values)` اجرا می‌شود.

### شواهد

از یک instruction معتبر fixture استفاده و فقط یک فیلد تغییر داده شد:

```text
est_tokens = -7       -> validate_instruction(...) == []
est_tokens = True     -> validate_instruction(...) == []
reads = ['rom:context', 7]
                     -> TypeError: '<' not supported between instances of 'int' and 'str'
```

در نتیجه verifier که باید «فهرست همهٔ مشکلات» را برگرداند، برای program JSON بدشکل crash می‌کند؛ و estimate نامعتبر را legal می‌پذیرد.

### اثر و پیش‌شرط

Program JSON خارجی/خراب می‌تواند `--verify` یا callerهای validator را با traceback متوقف کند، یا گزارش هزینه را منفی/boolean کند. compiler فعلی خودش integer مثبت تولید می‌کند، لذا این finding مربوط به trust boundary validation است.

### اصلاح پیشنهادی

قبل از set/sort، type هر element `reads` و `writes` را string کنید/رد کنید؛ سپس فقط strings را sort/parse کنید. برای `est_tokens`، integer غیر-bool و `>= 0` (یا `> 0` برای emitterها) الزام شود. برای این سه mutation test regression اضافه کنید.

---

# کنترل‌های مثبت و مواردی که false-positive تشخیص داده نشدند

برای کالیبره کردن شدت‌ها، کنترل‌های زیر در کد فعلی واقعاً وجود دارند و در آزمون‌های اجراشده نیز شکست نخوردند:

1. **Determinism واقعی:** `test_program_determinism.py` و self-test، دو compile را byte-identical مقایسه می‌کنند؛ `reference_rom` کامپایل و اسمبل تکرارپذیر بود.
2. **Dependency scheduling:** compiler writerها، cycle breaking و topological schedule را تولید می‌کند؛ `reference_rom` با cycleهای عمدی Post/Comment و Serviceها compile معتبر شد.
3. **محافظت پایهٔ path:** Editor absolute path، `..`، device nameهای Windows، کاراکترهای ممنوع، `.lazarus` و symlinkهای موجود در زمان check را رد می‌کند. finding EDT-PATH-002 فقط race **پس از** این check است.
4. **Atomic replacement در حالت عادی:** `atomic_write()` از temp+`os.replace` استفاده می‌کند؛ آزمون existing برای failure write، byteهای قبلی فایل را حفظ کرد.
5. **Write-once runtime:** در ISA alias reproduction، Editor write دوم را رد کرد؛ بنابراین finding ISA-PATH-004 به overwrite خارج از کنترل منجر نشد، بلکه یک build failure دیرهنگام است.
6. **EXTENDهای متعدد false positive نیستند:** `check_protection()` parent continuation و filename آن را بررسی می‌کند و split chain کامپایل‌شدهٔ fixture معتبر بود.
7. **Validation report truncation:** cap 200 issue همراه با `issue_count` و `truncated` گزارش می‌شود؛ test اختصاصی آن pass شد.

---

# شکاف‌های مادی آزمون

| شکاف | ارتباط |
|---|---|
| هیچ testی نبود که standard program را از نظر وجود producer واقعی برای `BASE_COMPONENTS` یا resolve شدن importهای `frontend/src/ui` بررسی کند. | CMP-UI-001 |
| تنها symlink از پیش‌موجود test شده؛ race بین `_full()` و `_put()` برای parent directory test نشده است. | EDT-PATH-002 |
| test «corrupt journal» صرفاً syntax-invalid JSON را می‌پوشاند؛ JSON معتبر با schema غلط، root mismatch و stale copied journal پوشش ندارد. | EDT-JRN-003, EDT-JRN-007 |
| تست ISA برای `fs` spellingهای معادل (`//`, `./`) و ناسازگاری normalizer Editor وجود ندارد. | ISA-PATH-004 |
| `--lenient` با malformed containers و validator ISA با mixed-type addresses/invalid `est_tokens` تست نشده‌اند. | CMP-INP-006, ISA-VAL-008 |
| هیچ budget/performance test برای تعداد زیاد journal entry یا bound اندازهٔ journal وجود ندارد. | EDT-SCALE-005 |

---

# ریسک‌های تأییدنشده / خارج از شمارش severity

## RISK-U-01 — enforce شدن VERIFY/CHECKPOINT در executor مستقل قابل اثبات نبود

در فایل‌های تخصیص‌یافته، `VERIFY` فقط به prompt JSON و `CHECKPOINT` فقط به instruction barrier تبدیل می‌شود (`assembler.py:937-945`, `1168-1186`). Executor واقعی که پاسخ VERIFY را parse کند، `todo` را ببندد و از عبور checkpoint با finding باز جلوگیری کند، در این حوزه موجود نبود. بنابراین **تأیید نشده** که failureهای audit واقعاً build را متوقف می‌کنند؛ این مورد به‌عنوان defect قطعی شمرده نشده است. باید یک E2E test با پاسخ VERIFY ناموفق اضافه شود که عدم اجرای instruction بعد از checkpoint را اثبات کند.

## RISK-U-02 — قرارداد quick profile و depth نیازمند آزمون E2E خروجی اجرایی است

`profiles/quick.py` بیان می‌کند quick mode با rendering server-side کار می‌کند، در حالی که `compiler_engine.py:1746-1757` برای `depth="quick"` تمام writes `frontend/` را حذف می‌کند. وجود `quickbuild` در بخش‌های خارج از حوزه احتمالاً این شکاف را جبران می‌کند، اما در این ممیزی end-to-end آن مسیر را اثبات نکردم؛ لذا finding تأییدشده محسوب نشده است. یک test باید تضمین کند profile/depth انتخاب‌شده دقیقاً به artifactهای قابل اجرا و dependencyهای toolchain متناظر منتهی می‌شود.

---

## اولویت اصلاح

1. **فوری:** CMP-UI-001 و EDT-PATH-002 — تولید source UI واقعی و write confinement descriptor-safe.
2. **کوتاه‌مدت:** EDT-JRN-003، ISA-PATH-004، CMP-INP-006 — journal/schema/root validation، canonical filesystem address، و CompileError کنترل‌شده.
3. **پایداری:** EDT-SCALE-005، EDT-JRN-007، ISA-VAL-008 — compaction، recovery مقاوم و validator total/non-throwing.
