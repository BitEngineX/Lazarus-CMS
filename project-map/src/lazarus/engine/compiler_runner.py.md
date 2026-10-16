# مستند کامل فایل `src/lazarus/engine/compiler_runner.py`

> تولیدشده در بازبینی عمیق ۴-عاملی LAZARUS · commit 00c699e · tag v5.13.3 · تاریخ 2026-10-16

## ۱) شناسنامه

| ویژگی | مقدار |
|---|---|
| مسیر کامل | `src/lazarus/engine/compiler_runner.py` |
| تعداد خطوط واقعی | ۳۳۲ خط (خواندن ۳۳۳ سطر با سطر خالی انتهایی) |
| نوع فایل | پایتون — CLI کامپایلر (پوستهٔ `compiler_engine`) |
| جایگاه در پکیج | `src/lazarus/engine/` — پوستهٔ نازک روی `compiler_engine.py` |
| خلاصهٔ یک‌خطی | کامندلاینِ `python -m lazarus.engine.compiler_runner`: کامپایل blueprint به program.json، دیس‌اسمبل، نمایش یک instruction، رندر prompt واقعی (تکی/همه + ذخیرهٔ فایل)، verify مجدد و گزارش — همهٔ حالت‌ها بدون هیچ کال API |

docstring (خطوط ۱–۲۵): «Nothing here calls the API. Compiling is arithmetic over the blueprint… می‌توانید صد بار اجرا کنید وقتی کوئوتا مرده است و دقیقاً ببینید صدویکمین کال چه می‌گفت». راهنمای اجرا با ۱۰ نمونهٔ دستور (خطوط ۱۱–۲۰) و هشدار: «imports نسبت‌اند؛ اجرای مستقیم فایل قبل از رسیدن به کد خودش fail می‌شود» — باید `python -m` از `src/` اجرا شود.

## ۲) جایگاه در معماری

این فایل پوستهٔ CLI مرحلهٔ ۴ پایپ‌لاین (Blueprint→program) است؛ هدفش بازبینی انسانی/دیباگ کامپایل است نه تولید سایت (تولید رسمی از `session.py` می‌گذرد). ابزارهای آن چهار کار را مالکیت می‌کنند: (۱) کامپایل و ذخیرهٔ program.json با انتخاب profile و strict/lenient، (۲) خواندنِ بازِ برنامهٔ ذخیره‌شده (disassemble/show/report)، (۳) رندر prompt نهاییِ روی سیم (`assembler`) به‌صورت تکی یا جدول اندازهٔ کل build — «کل هزینهٔ build، شمردنی و بازرسی‌پذیر قبل از پرداخت یک کال»، (۴) verify مجدد ISA. در زنجیرهٔ مالکیت، این فایل فقط reader/writer است و منطق صفر دارد؛ تست‌های آن آفلاین‌اند (از `reference_rom` استفاده می‌کند نه API).

## ۳) وابستگی‌ها (import ها)

| واردشده | از کجا | دقیقاً برای چه |
|---|---|---|
| `argparse` | stdlib (خط ۲۹) | پارسر CLI در `main` |
| `json` | stdlib (خط ۳۰) | چاپ operands در `show_instruction` (۱۳۳) |
| `os` | stdlib (خط ۳۱) | `os.path.isfile` (۱۶۷، ۲۶۴، ۳۰۲)، `os.makedirs`/`os.path.join` در `render_all` (۲۱۸–۲۲۱) |
| `sys` | stdlib (خط ۳۲) | **import بی‌مصرف** — هیچ ارجاعی به `sys` در فایل نیست (بند ۷) |
| `lib` + فراخوانی `lib.utf8_console()` | `engine/lib.py` (خطوط ۳۶–۳۸) | کامنت ۳۴–۳۵: «کنسول ویندوز پیش‌فرض cp1252 است و روی خروجی فارسی می‌میرد؛ helper مشترک قبل از هر چاپ UTF-8 را force می‌کند» |
| `isa` | `engine/isa.py` (خط ۴۰، noqa E402) | `isa.SECTIONS` (۶۷)، `isa.describe` (۱۲۹)، `isa.validate_program` (۲۸۰) |
| `paths` | `engine/paths.py` (خط ۴۱) | `paths.artifact("program.json")` (۵۳) |
| `profiles` | `engine/profiles` (خط ۴۲) | `profiles.DEFAULT` و `profiles.available()` (۲۳۶–۲۳۷) |
| `BLUEPRINT_PATH, load_blueprint` | `engine/blueprint_engine.py` (خط ۴۳) | پیش‌فرض `--blueprint` (۲۳۰) و بارگذاری فایل (۱۶۸، ۳۰۴) |
| `CompileError, compile_blueprint, disassemble, load_program, program_report, save_program` | `engine/compiler_engine.py` (خطوط ۴۴–۵۱) | موتور واقعی کامپایل/خواندن/ذخیره/گزارش |
| `reference_rom` | `engine/reference_rom.py` (داخل تابع، خطوط ۱۶۵ و ۲۹۲) | blueprint داخلیِ تست برای `--reference` و fallback در `_blueprint_for` |
| `validate` | `engine/blueprint_engine.py` (داخل تابع، خط ۲۹۳) | اجرای validation روی reference ROM (۲۹۹) |
| `assembler` | `engine/assembler.py` (داخل تابع، خطوط ۱۷۵ و ۲۰۰) | رندر promptهای واقعی |

الگوی مهم: سه import سنگین/دور (`reference_rom`، `validate`، `assembler`) عمداً داخل توابع‌اند تا مسیرهای گزارشِ ساده هزینهٔ آنها را نپردازند.

## ۴) ثابت‌ها و متغیرهای سطح ماژول

| نام | نوع | مقدار/پیش‌فرض | نقش و اثر |
|---|---|---|---|
| `PROGRAM_PATH` | str | `paths.artifact("program.json")` (۵۳) | پیش‌فرض `--out` — محل program.json artifact |
| `RULE` | str | `"=" * 62` (۵۴) | خط جداکنندهٔ خروجی ترمینال |

هیچ ثابت دیگری در سطح ماژول نیست (بقیهٔ state در `args` و locals است).

## ۵) کلاس‌ها و توابع

### `show_report(program) -> None` (۵۷–۹۹)
- ورودی: program؛ خروجی: چاپ ترمینال؛ raises: ندارد (اگر کلیدهای گزارش غایب باشند `.get`ها پیش‌فرض می‌دهند؛ فقط `report["sections"]` indexing مستقیم دارد).
- گام‌ها: `program_report` (۵۸)؛ سرصفحهٔ `project → profile` (۶۱–۶۲)؛ خط آمار `instructions/files/checks` و `~N tokens` با جداکنندهٔ هزارگان (۶۳–۶۵)؛ خط per-section فقط برای sectionهای موجود به ترتیب `isa.SECTIONS` (۶۷–۷۰)؛ چهار دستهٔ یادداشت (overrides/gaps/cycles/synthesized) با ۶ نمونهٔ اول و «… and N more» (۷۲–۸۱)؛ `todo`: شمار open و چاپ ۸ مورد با `[status] section check` (۸۳–۹۰)؛ validation: status + ۱۰ issue اول (۹۲–۹۸)؛ بستن RULE.

### `_one_line(entry) -> str` (۱۰۲–۱۱۵)
- docstring (۱۰۳–۱۰۷): «هر یک از چهار شکل یادداشت را به یک خط خوانا بچپاند. ترتیب مهم است: override و gap هر دو "where" دارند، پس کلید متمایز override ("was") اول باید تست شود وگرنه هر override به‌عنوان gap چاپ می‌شود».
- گام‌ها: `"was" in entry` → override (`where: was -> now (why)`)؛ `"where" in entry` → gap؛ `"members" in entry` → cycle (`members <-> ... | cut at entry, forward declaring ...`)؛ else → synthesized (`what: why`).

### `show_instruction(program, addr) -> None` (۱۱۸–۱۵۱)
- docstring: «One instruction in full - what would actually be assembled into a prompt».
- گام‌ها: جست‌وجوی instruction با `addr`؛ نبود → `SystemExit(f"No instruction at address {addr}")` (۱۲۲–۱۲۳)؛ چاپ سرصفحهٔ `addr op label`، توضیح opcode با `isa.describe` (۱۲۹)، section/goal/operands (json)/reads/writes/after؛ اگر `forward_declared` → سطر forward (۱۳۸–۱۳۹)؛ فهرست `prompt sections` به ترتیب (۱۴۰–۱۴۲)؛ `must include`/`must not` از plan (۱۴۳–۱۴۵)؛ test: kind + est tokens + هر assertion به‌صورت «must contain» (۱۴۷–۱۵۰).

### `_blueprint_for(program, override) -> dict` (۱۵۴–۱۷۰)
- docstring (۱۵۵–۱۶۲): «ROMی که برنامهٔ ذخیره‌شده از آن کامپایل شده. رندر prompt به blueprint نیاز دارد نه فقط برنامه: برنامه آدرس‌ها را دارد و blueprint محتوا را. `--reference` از fixture داخلی کامپایل می‌کند و pathی ثبت نمی‌کند، پس path گمشده یعنی fixture نه فایل گمشده».
- گام‌ها: `path = override or program.source.blueprint_path` (۱۶۳)؛ خالی → `reference_rom.blueprint()` (۱۶۵–۱۶۶)؛ فایل موجود → `load_blueprint(path)`؛ وگرنه `SystemExit("The blueprint this program was compiled from is gone: ... Pass --blueprint to point at it.")` (۱۶۹–۱۷۰).
- import داخل تابع: `reference_rom` (۱۶۵).

### `render_prompt(program, blueprint, addr) -> None` (۱۷۳–۱۹۱)
- docstring: «One instruction as the exact text that would go on the wire».
- گام‌ها: `from . import assembler` (۱۷۵)؛ یافتن instruction؛ نبود → SystemExit؛ اگر op == "CHECKPOINT" → SystemExit «{addr} is a CHECKPOINT - a barrier for the executor, not a prompt for the model» (۱۸۱–۱۸۳ — چون CHECKPOINT کال ندارد)؛ `assembler.assemble(match, blueprint, program)` (۱۸۵)؛ چاپ سرصفحه (addr/op/label/target_file)، `len(prompt):, chars | ~est_tokens` (۱۸۶–۱۹۰) و متن کامل prompt (۱۹۱).
- عوارض: IO کنسول؛ `len(prompt)` از پروتکل اشیاء prompt (نمایش اندازه).

### `render_all(program, blueprint, out_dir) -> None` (۱۹۴–۲۲۴)
- docstring (۱۹۵–۱۹۹): «هر prompt، به‌عنوان جدول اندازه — و اختیاری به‌عنوان فایل روی دیسک. جدول، نقطهٔ dry run است: کل build هزینه‌گذاری‌شده و بازرسی‌پذیر قبل از پرداخت یک کال».
- گام‌ها: `assembler.assemble_program(blueprint, program)` (۲۰۲)؛ چاپ تعداد و سطر per prompt (`addr op chars target_file`) (۲۰۶–۲۰۸)؛ جمع کل کاراکترها و توکن‌های خروجی و بزرگ‌ترین prompt (۲۱۰–۲۱۵)؛ اگر `out_dir`: mkdir + نوشتن هر prompt در `f"{addr:03d}_{label با /→_}.txt"` (۲۱۷–۲۲۳).
- عوارض: نوشتن فایل‌های متنی (تنها IO دیسکِ این فایل).

### `main() -> None` (۲۲۷–۳۲۸)
- گام‌ها: (۱) پارسر با ۱۲ گزینه: `--blueprint` (پیش‌فرض BLUEPRINT_PATH)، `--reference`، `--out` (پیش‌فرض PROGRAM_PATH)، `--profile` (choices=`profiles.available()`)، `--lenient` (help: «کامپایل حتی وقتی validation ذخیره‌شدهٔ blueprint خطا دارد؛ در کد تولیدشده ظاهر می‌شوند به‌جای اینجا»)، `--disassemble`، `--verbose`، `--show ADDR`، `--render ADDR`، `--report`، `--verify`، `--render-all`، `--out-dir` (۲۲۸–۲۵۹).
- (۲) شاخهٔ «خواننده‌های برنامهٔ موجود» (۲۶۱–۲۸۹): اگر هر یک از disassemble/show/report/verify/render/render_all → فایل `args.out` نبود → SystemExit «No program at {out} - compile one first»؛ `load_program`؛ سپس dispatch به ترتیب: render → `_blueprint_for` با override شرطی (`args.blueprint != BLUEPRINT_PATH` یعنی فقط اگر کاربر صریحاً داده) (۲۶۹–۲۷۰)؛ render_all (۲۷۱–۲۷۳)؛ show (۲۷۴–۲۷۵)؛ disassemble با verbose (۲۷۶–۲۷۸)؛ verify: `isa.validate_program` + چاپ تا ۴۰ مشکل + `SystemExit(1 if problems else 0)` (۲۷۹–۲۸۶)؛ else → `show_report` (۲۸۷–۲۸۸). return (۲۸۹).
- (۳) شاخهٔ کامپایل (۲۹۱–۳۲۸): اگر `--reference` → `reference_rom.blueprint()` + `validate(blueprint)` با کامنت ۲۹۶–۲۹۸: «fixture با validation اجرا‌نشده سفر می‌کند، چون "status": "ok" دست‌نویس ادعا است نه نتیجه؛ اینجا اجرا می‌شود تا reference ROM از همان گیت بقیهٔ blueprintها بگذرد»؛ `origin="reference_rom.py"`؛ وگرنه گارد `os.path.isfile` → SystemExit «No blueprint at …»؛ `load_blueprint`؛ `origin=args.blueprint`. سپس چاپ هشدار اگر `blueprint.validation.status != "ok"`: «compiling it anyway, but the program inherits its holes» (۳۰۷–۳۱۰). سرصفحهٔ COMPILING با from/to/for (۳۱۲–۳۱۷). `try: compile_blueprint(blueprint, profile_name=args.profile, strict=not args.lenient, blueprint_path=None if args.reference else args.blueprint)`؛ `except CompileError` → چاپ «Could not compile: {exc}» + SystemExit(1) (۳۱۹–۳۲۵). `save_program(program, args.out)` + `show_report(program)` (۳۲۷–۳۲۸).
- عوارض: IO کنسول + نوشتن program.json؛ exit codeها: 0 موفق، 1 روی CompileError و روی verify با مشکل.

### `if __name__ == "__main__": main()` (۳۳۱–۳۳۲)
ورود ماژولی.

## ۶) پوشش ترتیبی فایل

| خطوط | چه چیزی هست | چرا لازم است |
|---|---|---|
| ۱–۲۵ | docstring ماژول | ۱۰ دستور نمونه + هشدار اجرای `python -m` + قرارداد بی‌API |
| ۲۷–۳۸ | imports + `lib.utf8_console()` | ابزار CLI + force UTF-8 (ویندوز) |
| ۴۰–۵۱ | imports موتور (noqa E402) | isa/paths/profiles/blueprint_engine/compiler_engine |
| ۵۳–۵۴ | `PROGRAM_PATH`/`RULE` | پیش‌فرض خروجی و جداکننده |
| ۵۷–۹۹ | `show_report` | گزارش کامل برنامه در ترمینال |
| ۱۰۲–۱۱۵ | `_one_line` | فلت‌کردن ۴ شکل یادداشت |
| ۱۱۸–۱۵۱ | `show_instruction` | نمای کامل یک instruction |
| ۱۵۴–۱۷۰ | `_blueprint_for` | یافتن ROM مبدأ (فایل/fixture) |
| ۱۷۳–۱۹۱ | `render_prompt` | متن دقیق یک prompt روی سیم |
| ۱۹۴–۲۲۴ | `render_all` | جدول اندازهٔ همهٔ promptها + ذخیرهٔ اختیاری |
| ۲۲۷–۲۸۹ | `main` نیمهٔ اول | پارسر + شاخهٔ خواننده‌های برنامهٔ موجود |
| ۲۹۱–۳۲۸ | `main` نیمهٔ دوم | کامپایل (reference/فایل) با هشدار validation و ذخیره |
| ۳۳۱–۳۳۲ | `__main__` گارد | ورود اجرای ماژولی |

پوشش: خط ۱ تا ۳۳۲ کامل.

## ۷) بازبینی سخت‌گیرانه

- **خط ۳۲ — `import sys` بی‌مصرف:** هیچ ارجاعی به `sys` در فایل نیست (SystemExit مستقل است). کد مرده؛ حذف بی‌خطر.
- **خط ۹۴ — استخراج `issues` قبل از شرط:** `validation.get("issues")` همیشه خوانده می‌شود حتی اگر گزارش به آن نیاز نداشته باشد — بی‌ضرر، فقط نکتهٔ سبک.
- **خطوط ۲۶۹ و ۲۷۲ — تفکیک override با مقایسهٔ رشته‌ای:** `args.blueprint != BLUEPRINT_PATH` یعنی اگر کاربر دقیقاً همان مسیر پیش‌فرض را صریحاً بنویسد، به‌عنوان override تشخیص داده نمی‌شود و به `program.source.blueprint_path` رجوع می‌شود. لبهٔ خیلی باریک؛ در عمل بی‌اثر چون پیش‌فرض همان مسیر است.
- **خط ۲۸۶ — exit code verify:** `SystemExit(1 if problems else 0)` — برای اسکریپت‌پذیری درست است؛ اما سقف چاپ ۴۰ مشکل (۲۸۲) با `_ISSUE_CAP=200` موتور فرق دارد؛ آمار کامل در فایل می‌ماند.
- **خط ۳۲۲ — `strict=not args.lenient`:** مسیر lenient عمداً شکست‌های blueprint را به کد تولیدی می‌کارد (help گزینه همین را می‌گوید) — سند قرارداد خوبی است ولی هیچ تستی رفتار lenient را قفل نکرده (جست‌وجو در tests/ نشانه‌ای از `--lenient` ندارد؛ ریسک فرسایش بی‌سروصدا).
- **خط ۳۲۷ — ذخیرهٔ برنامهٔ verify-شده؟** برنامهٔ کامپایل‌شده بدون اجرای مجدد validate_program ذخیره می‌شود؛ موتور خودش روی مشکل، error.program می‌دهد پس ذخیره فقط برای programهای سالم رخ می‌دهد — سازگار.
- **تعامل با quick/demo:** CLI هیچ پرچم depth ندارد؛ depth پیش‌فرض `"standard"` موتور می‌ماند — برای بازتولید program.json یک پروژهٔ quick از این CLI نتیجهٔ متفاوت با session می‌گیرد. ناسازگاری ظریف ابزار-در-مقابل-پایپ‌لاین (بند درست در session است).
- **TODO/FIXME/ریسک امنیتی:** یافت نشد (خروجی promptها حاوی هیچ سِر سیستمی نیست؛ فایل‌های رندر فقط متن promptاند).

## ۸) اتصال‌ها

- **چه چیزی آن را import/فراخوانی می‌کند (Grep):** هیچ ماژول پایتونی آن را import نمی‌کند (فایل اجرایی مستقل است)؛ فقط از طریق `python -m lazarus.engine.compiler_runner` اجرا می‌شود (docstring و مستندات/تست‌های CLI مانند `tests/test_compiler_cli*`/selftest در صورت وجود). selftest موتور (221 تست) بخشی از سناریوهای runner را می‌پوشاند.
- **این فایل چه چیزی را فراخوانی می‌کند:** `lib.utf8_console`، `isa.SECTIONS/describe/validate_program`، `paths.artifact`، `profiles.DEFAULT/available`، `blueprint_engine.BLUEPRINT_PATH/load_blueprint/validate`، `compiler_engine` (۶ نماد)، `reference_rom.blueprint`، `assembler.assemble/assemble_program` — یعنی تقریباً تمام زنجیرهٔ engine را در یک CLI جمع می‌کند.
