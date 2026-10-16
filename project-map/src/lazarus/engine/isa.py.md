# مستند کامل فایل `src/lazarus/engine/isa.py`

> تولیدشده در بازبینی عمیق ۴-عاملی LAZARUS · commit 00c699e · tag v5.13.3 · 2026-10-16

## ۱) شناسنامه

| ویژگی | مقدار |
|---|---|
| مسیر | `src/lazarus/engine/isa.py` |
| تعداد خطوط واقعی | ۵۷۲ (`wc -l`؛ حجم ۲۶٬۱۹۷ بایت) |
| نوع فایل | Python ماژول «مشخصهٔ محض» (فقط stdlib `re` + `typing.NamedTuple`؛ بدون IO، بدون شبکه، بدون ترد) |
| جایگاه در پکیج | سطح ۱ از ۴ سطح انتزال docstring (۱۰–۱۳): «The blueprint is level 0 (ROM), this file is level 1 (the ISA), `compiler_engine` schedules for it at level 2, and the website the instructions build is level 3» |
| نقش یک‌خطی | مالکیت سه پرسش: «آدرس چیست» (۴ segment حافظه + parse/protection)، «opcode چیست» (۲۷ opcode در ۶ section با budget توکن)، «چه چیزی یک دستور/برنامه را legal می‌کند» (validate_instruction + سه چک سطح برنامه) |

Docstring (۱۵–۱۹) قانون بنیادی را از معماری load/store پترسون-هنسی وام می‌گیرد: «an instruction touches memory ONLY through its declared `reads` and `writes`. Nothing is implicit. That is what makes the dependency graph derivable rather than hand-written».

## ۲) جایگاه در معماری

این فایل قرارداد مشترک نیمهٔ پایین‌دستی pipeline است: `compiler_engine` برای همین ISA زمان‌بندی می‌کند — `OPCODES` (کامپایلر:342)، `SECTIONS` (ترتیب بخش‌ها در :1283/:1505/:1804)، `CHECKS` (ساخت VERIFYها در :1296-1299)، `PRELOADED` (:1381/:1654)، `SPLIT_THRESHOLD` (تصمیم EMIT/EXTEND در :1603/:1606) و گیت نهایی `validate_program` (:1781) که خروجی `program.json` را قبل از نوشتن تأیید می‌کند. `assembler` فقط `isa.describe` را برای اعلامیهٔ fallback دستورهای بدون رندر اختصاصی مصرف می‌کند (assembler.py:719/:859) و `compiler_runner` برای نمایش/بازاعتبارسنجی CLI (compiler_runner.py:67/:129/:280). قانون حیاتی docstring (۳۱–۳۵): سگمنت `const` «bookkeeping نیست؛ مکانیزمی است که جلوی بازنویسی design-system توسط زبان مدل را می‌گیرد» — `check_protection` برنامه‌ای که این را نقض کند emit نمی‌شود. `test_runner.py:691/:906` هم برنامهٔ بازخوانده‌شده را دوباره با همین ماژول اعتبارسنجی می‌کند. یعنی هرچه بعد از blueprint اجرا می‌شود (کامپایل → دستور → اسمبل → پروژه) بر سه پرسش همین فایل سوار است؛ هیچ‌کس در پکیج به‌جز کامپایلر/اسمبلر/راننده‌ها آن را import نمی‌کند و خودش هیچ هم‌بسته‌ای را import نمی‌کند (عمداً — ISA نباید به هیچ پیاده‌سازی‌ای وابسته باشد).

## ۳) وابستگی‌ها

| واردشده | از کجا | دقیقاً برای چه |
|---|---|---|
| `annotations` (from `__future__`) | stdlib، خط ۳۸ | annotationهای دیرهنگام (`str \| None` و ...) |
| `re` | stdlib، خط ۴۰ | کامپایل `_ADDRESS_RE` (۷۰) و `_LABEL_RE` (۲۷۸) — دو regex ساختاری |
| `NamedTuple` | `typing`، خط ۴۱ | کلاس‌های دادهٔ `Address` (۷۳) و `Op` (۱۳۰) |

فقط همین. **هیچ import از هم‌بسته** — docstring «pure specification» در سطح وابستگی هم صادق است؛ هیچ import درون تابع نیز وجود ندارد. فایل هیچ خواندن/نوشتن فایل، هیچ کلاک و هیچ فراخوانی خارجی ندارد؛ سه تابع اعتبارسنجش فقط لیست رشتهٔ «مشکلات» برمی‌گردانند (design عمدی: خط ۲۸۹–۲۹۰ — «Returns problems instead of raising so a caller can report all of them at once»).

## ۴) ثابت‌ها و متغیرهای سطح ماژول

| نام | نوع | مقدار/پیش‌فرض | نقش و اثر |
|---|---|---|---|
| `SEGMENTS` | `tuple[str, ...]` | `("rom", "const", "ram", "fs")` (۵۲) | چهار سگمنت حافظه با قواعد حفاظت docstring (۲۱–۲۹): rom فقط‌خواندنی، const یک‌بار‌نوشتنی، ram جدول نماد، fs write-once/EXTEND. در کد فقط مستندات؛ مقایسه‌ها لفظی انجام می‌شود |
| `READ_ONLY` | `tuple` | `("rom",)` (۵۶) | «Written by nobody» — کامنت ۵۴–۵۵: دستوری که بتواند مشخصهٔ خودش را ویرایش کند معنای «done» را بازتعریف می‌کند. مصرف در `is_writable` (:۱۰۹) |
| `PRELOADED` | `tuple` | `("const:profile",)` (۶۱) | آدرس‌هایی که کامپایلر قبل از اجرا پر می‌کند (پروفایل هدف)؛ هیچ دستوری مالکشان نیست. مصرف: `is_writable` (۱۰۹)، `check_order` (۵۳۹، ۵۴۸)، `compiler_engine.py:1381/:1654` |
| `CONST_OWNER` | `dict[str, str]` | `{"const:tokens": "EMIT_TOKENS", "const:ui_contract": "EMIT_UI_CONTRACT"}` (۶۵–۶۸) | تنها opcode مجاز به نوشتن هر آدرس const، و فقط یک‌بار. مصرف: `validate_instruction` (۳۴۹–۳۵۱)، `check_protection` (۴۹۱–۴۹۶، ۵۲۱) |
| `_ADDRESS_RE` | `re.Pattern` | `^(rom\|const\|ram\|fs):([A-Za-z0-9_][A-Za-z0-9_./-]*)$` (۷۰) | گرامر آدرس: segment شناخته‌شده + path که با حرف/رقم/زیرخط شروع شود و نقطه/اسلش/خط تیره بپذیرد |
| `SECTIONS` | `tuple[str, ...]` | `("bootstrap", "data", "backend", "frontend", "admin", "release")` (۱۲۰) | ترتیب انcoarse بخش‌ها — کامنت ۱۱۶–۱۱۹: «nothing in `backend` is scheduled before everything in `data` ... the single most common way these generations fall apart». قفل‌شده در `tests/test_shared_tools.py:67-70` |
| `EFFECTS` | `tuple[str, ...]` | `("file", "memory", "check", "barrier")` (۱۲۷) | چهار نوع اثر دستور و نحوهٔ verify شدنشان (کامنت ۱۲۲–۱۲۶) |
| `OPCODES` | `dict[str, Op]` | ۲۷ عضو (۱۴۲–۲۲۰) | کاتالوگ کامل opcodeها — جدول کامل در بخش ۵ |
| `EMITTERS` | `tuple[str, ...]` | opcodeهای effect=="file" به‌جز EXTEND، مرتب (۲۲۴–۲۲۷) = ۱۹ عضو | «opcodes whose output is a file a model must write» — در src/tests مصرف‌کننده‌ای ندارد (یافتهٔ بخش ۷) |
| `SPLIT_THRESHOLD` | `int` | ۲۰۰۰ (۲۳۱) | «Past this many estimated output tokens a single reply is unlikely to arrive whole» → کامپایلر دستور را به زنجیرهٔ EMIT/EXTEND می‌شکند؛ مصرف `compiler_engine.py:1603/:1606` |
| `CHECKS` | `dict[str, str]` | ۸ عضو (۲۴۱–۲۶۴) | کاتالوگ گیت‌های کیفیت VERIFY — جدول در بخش ۵ |
| `TEST_KINDS` | `tuple[str, ...]` | `("static", "wiring", "contract", "manual")` (۲۶۶) | چهار kind مجاز بلاک test؛ مصرف در `_validate_test` (۴۳۷–۴۳۸) |
| `_LABEL_RE` | `re.Pattern` | `^[a-z][a-z0-9_]*(\.[A-Za-z0-9_][A-Za-z0-9_.-]*)+$` (۲۷۸) | گرامر برچسب `section.kind.Name` — کامنت ۲۷۳–۲۷۷: بخش آخر عمداً case اصلی را نگه می‌دارد تا دو کلاس متفاوت در فهرست ۲۰۰ خطی یکسان دیده نشوند |
| `REQUIRED_FIELDS` | `tuple[str, ...]` | `("addr","op","label","section","operands","reads","writes","depends_on","prompt_plan","test","est_tokens","status")` (۲۸۰–۲۸۲؛ ۱۲ فیلد) | حداقلِ دستور قانونی؛ `est_tokens` به‌عنوان فیلد الزامی قفل تست است (`test_isa_contract.py:38-39` — قبلاً بیرون از این tuple بود و validator قبول می‌کرد) |

## ۵) کلاس‌ها و توابع

### `class ISAError(Exception)` — خطوط ۴۴–۴۵
تنها exception ماژول: «An instruction, address or program violates the architecture». در `parse_address`/`is_writable` پرتاب و در `validate_instruction`/`check_protection`/`check_order` گرفته می‌شود تا به «مشکلِ گزارش‌پذیر» تبدیل شود.

### `class Address(NamedTuple)` — خطوط ۷۳–۷۸

| صفت | نوع | معنا |
|---|---|---|
| `segment` | `str` | یکی از `rom/const/ram/fs` |
| `path` | `str` | باقی آدرس بعد از `:` (بدون خود `:`) |

- **`__str__(self) -> str` — ۷۷–۷۸:** `f"{self.segment}:{self.path}"` — بازسازی کانونی آدرس؛ مبنای مقایسه‌های رشته‌ای در `is_writable`/`check_order`.

### `parse_address(text: object) -> Address` — خطوط ۸۱–۹۹
- **ورودی/خروجی/raises:** هر شیء / `Address` / `ISAError` با یکی از چهار پیام.
- **docstring (۸۲–۸۸):** «Raises rather than returning None: an unparseable address is a compiler bug, and letting it through as a silent no-match would produce a program with a missing dependency edge — which is worse than not compiling.»
- **منطق گام‌به‌گام:** ۸۹–۹۰: غیر-str → `ISAError("address must be a string, got ...")`؛ ۹۱–۹۳: `match` روی `text.strip()` با `_ADDRESS_RE` → `ISAError("malformed address: ...")`؛ ۹۵–۹۶: path شامل `".."` → `ISAError("address may not traverse upwards")` (گارد path-traversal)؛ ۹۷–۹۸: segment `fs` با path مطلق (`/...`) → `ISAError("fs address must be project-relative")`؛ ۹۹: بازگشت `Address(segment, path)`.

### `segment_of(text: str) -> str` — خطوط ۱۰۲–۱۰۳
- `parse_address(text).segment` — one-liner؛ مصرف `check_protection` (۴۷۸).

### `is_writable(text: str) -> bool` — خطوط ۱۰۶–۱۰۹
- **docstring:** «False for anything no instruction may ever write.»
- `address.segment not in READ_ONLY and str(address) not in PRELOADED` — یعنی rom ممنوع همیشه، `const:profile` ممنوع همیشه؛ بقیهٔ const فقط با شرط مالک (در `validate_instruction` ۳۴۹–۳۵۱ جداگانه چک می‌شود). `ISAError` آدرس بد را بالا می‌فرستد (گیرنده در ۳۴۷).

### جدول `OPCODES` (۲۷ عضو) — خطوط ۱۴۲–۲۲۰

`Op` (۱۳۰–۱۳۵) پنج فیلد دارد: `name`, `section` (None = کامپایلر تخصیص می‌دهد), `effect`, `summary`, `tokens` («rough output budget, used to decide splitting»). سازندهٔ کمکی `_op(name, section, effect, summary, tokens=1200)` (۱۳۸–۱۳۹).

| # | name | section | effect | tokens | summary (وفادار) |
|---|---|---|---|---|---|
| ۱ | `INIT_REPO` | bootstrap | file | ۹۰۰ | repository layout, .gitignore, README |
| ۲ | `INIT_BACKEND` | bootstrap | file | ۱۴۰۰ | backend application factory and configuration |
| ۳ | `INIT_DB` | bootstrap | file | ۱۰۰۰ | database engine, session and declarative base |
| ۴ | `INIT_FRONTEND` | bootstrap | file | ۱۲۰۰ | frontend scaffold, build config, dev proxy |
| ۵ | `EMIT_TOKENS` | bootstrap | file | ۱۶۰۰ | design tokens - the single source of visual truth |
| ۶ | `EMIT_UI_CONTRACT` | bootstrap | file | ۱۸۰۰ | the prop contract every base component must honour |
| ۷ | `EMIT_SCHEMA` | data | file | ۱۰۰۰ | physical schema for one table |
| ۸ | `EMIT_MIGRATION` | data | file | ۹۰۰ | one ordered migration |
| ۹ | `EMIT_MODEL` | data | file | ۱۲۰۰ | the persistence model for one entity class |
| ۱۰ | `EMIT_SEED` | data | file | ۱۰۰۰ | seed data for a first run |
| ۱۱ | `EMIT_REPOSITORY` | backend | file | ۱۶۰۰ | one repository class |
| ۱۲ | `EMIT_SERVICE` | backend | file | ۲۲۰۰ | one service class carrying the business rules |
| ۱۳ | `EMIT_DTO` | backend | file | ۱۲۰۰ | one serializer / data transfer object |
| ۱۴ | `EMIT_UTIL` | backend | file | ۱۲۰۰ | one shared helper, value object or enum module |
| ۱۵ | `EMIT_ROUTE` | backend | file | ۲۴۰۰ | the HTTP routes of one module |
| ۱۶ | `EMIT_MIDDLEWARE` | backend | file | ۱۶۰۰ | authentication, error handling, CORS policy |
| ۱۷ | `REGISTER_ROUTE` | backend | file | ۹۰۰ | wire every route module into the application |
| ۱۸ | `EMIT_API_CLIENT` | frontend | file | ۱۴۰۰ | the typed client for one backend module |
| ۱۹ | `EMIT_COMPONENT` | frontend | file | ۱۶۰۰ | one presentational component |
| ۲۰ | `EMIT_PAGE` | frontend | file | ۲۴۰۰ | one routed page |
| ۲۱ | `EMIT_ROUTER` | release | file | ۱۲۰۰ | the route table |
| ۲۲ | `EMIT_TEST` | release | file | ۲۴۰۰ | pytest tests for one backend module |
| ۲۳ | `EMIT_ADMIN_SHELL` | admin | file | ۲۰۰۰ | admin layout, navigation and auth guard |
| ۲۴ | `EMIT_ADMIN_PAGE` | admin | file | ۲۶۰۰ | the full CRUD screen for one entity |
| ۲۵ | `EXTEND` | **None** | file | ۲۰۰۰ | continue a file an earlier instruction started |
| ۲۶ | `VERIFY` | **None** | check | ۸۰۰ | one quality gate; failing it files a TODO |
| ۲۷ | `CHECKPOINT` | **None** | barrier | ۰ | stop until everything before this is green |

کامنت‌های معنایی مهم داخل جدول: `EMIT_ROUTER` در release نه frontend چون باید routeهای admin را هم نام ببرد و «admin بعد از frontend زمان‌بندی می‌شود» (۱۹۲–۱۹۵)؛ `EMIT_TEST` در release چون «a test is the only instruction whose subject is the finished tree» و «A generated project shipping with no tests at all is the gap this closes -- Lazarus has 197 of its own and handed over projects with zero» (۱۹۸–۲۰۳).

### جدول `CHECKS` (۸ گیت) — خطوط ۲۴۱–۲۶۴

| کلید | پرسشی که پروژهٔ تولیدشده باید «بله» جواب دهد |
|---|---|
| `schema_parity` | هر جدول blueprint با ستون/کلید/اینکس تعیین‌شده در دیتابیس هست؟ |
| `contract_conformance` | هر متدِ تولیدشده همان inputs/return/exceptions قرارداد blueprint را دارد؟ |
| `wiring_backend` | هر endpoint قابل‌رسیدن است و هر route module روی application ثبت شده؟ |
| `wiring_frontend` | هر page مسیر دارد و هر call کلاینت به endpoint موجود می‌خورد؟ |
| `gui_integrity` | هیچ فایل بیرون از design-system رنگ/فاصله/تایپ خودش را تعریف نمی‌کند و قرارداد token/component دست‌نخورده است؟ |
| `admin_coverage` | هر entity قابل‌نوشتن، صفحهٔ admin کارا برای list/create/edit/delete دارد؟ |
| `usecase_executable` | هر step از main_flow هر یوزکیس به کد موجود نگاشت می‌شود؟ |
| `import_sanity` | هیچ importی به فایلی که هرگز تولید نشده ارجاع نمی‌دهد؟ |

کامنت ۲۳۸–۲۴۰: «a no becomes a TODO rather than a silent pass, which is the whole point of having the gates at all». مصرف: `validate_instruction` (۳۸۲–۳۸۳) و `compiler_engine.py:1296/:1299` (متن check → goal و assertion دستور VERIFY).

### `validate_instruction(inst: object) -> list[str]` — خطوط ۲۸۵–۳۸۸
- **docstring (۲۸۶–۲۹۲):** «Every way one instruction can be malformed, as a list of English problems... An empty list means the instruction is legal on its own terms; it says nothing about whether the surrounding program is — that is `check_protection`'s job.»
- **منطق گام‌به‌گام:**
  1. ۲۹۴–۲۹۶: غیر-dict → `[f"instruction must be an object, got {type}"]`.
  2. ۲۹۸–۳۰۲: هر فیلد از `REQUIRED_FIELDS` غایب → «missing field»؛ اگر هر مشکلی بود همین‌جا return (دسترسی‌های بعدی ایمن).
  3. ۳۰۴–۳۰۷: `op = OPCODES.get(inst["op"])`؛ ناشناخته → `[f"unknown opcode {name!r}"]`.
  4. ۳۰۹–۳۱۱: `addr` باید intِ غیر-منفی و **غیر-bool** باشد (`isinstance(inst["addr"], bool)` صریحاً رد — چون bool زیرکلاس int است).
  5. ۳۱۳–۳۱۵: `label` باید str و match `_LABEL_RE` باشد («section.kind.Name»).
  6. ۳۱۷–۳۲۱: `section` باید عضو `SECTIONS` باشد؛ اگر op.section تخصیص‌شده است، باید دقیقاً همان باشد.
  7. ۳۲۳–۳۲۴: `operands` باید dict باشد.
  8. ۳۲۶–۳۴۱: برای `reads` و `writes`: list بودن؛ بدون تکرار (`len(set) != len` → «repeats an address»، ۳۳۱–۳۳۲)؛ **مرتب** بودن (۳۳۳–۳۳۶ — کامنت: «Sorted addresses are what makes two compilations of the same blueprint byte-identical»)؛ هر عضو از `parse_address` بگذرد (۳۳۷–۳۴۱، پیام ISAError عیناً append می‌شود).
  9. ۳۴۳–۳۵۱: برای هر `writes` معتبر: `is_writable` نبودن → «writes ..., which is read-only»؛ `CONST_OWNER[value]` موجود و ≠ name → «only {owner} may write {value}».
  10. ۳۵۳–۳۵۶: effect==file → دقیقاً یک write با پیشوند `fs:` («must write exactly one file»).
  11. ۳۵۷–۳۶۶: effect==barrier → `writes` باید دقیقاً `[f"ram:checkpoint.{inst['section']}"]` باشد — کامنت ۳۵۸–۳۶۳: barrier اثرArtifact ندارد ولی باید ردپا بگذارد تا «every instruction in the next section reads it» و مرز section لبهٔ واقعی گراف شود نه «a convention the scheduler is trusted to remember».
  12. ۳۶۸–۳۷۲: `depends_on` باید list از intِ غیر-bool باشد و مرتب.
  13. ۳۷۴–۳۷۵: delegate به `_validate_prompt_plan(inst, op)` و `_validate_test(inst.get("test"))`.
  14. ۳۷۷–۳۷۸: `status` ∈ `("pending","running","done","failed","skipped")`.
  15. ۳۸۰–۳۸۳: اگر op==VERIFY → `operands["check"]` باید در `CHECKS` باشد.
  16. ۳۸۴–۳۸۶: اگر op==EXTEND → `operands["continues"]` باید int باشد.
  17. ۳۸۸: بازگشت لیست مشکلات (خالی = قانونی به‌تنهایی).

### `_validate_prompt_plan(inst: dict, op: Op) -> list[str]` — خطوط ۳۹۱–۴۳۰
- **docstring (۳۹۲–۳۹۸):** «A prompt plan is a recipe, not a prompt. The rendering happens at execution time and is mechanical, so everything that decides *what the model is told* has to be settled here... A plan missing its goal would render to a prompt with no instruction in it.»
- **منطق:** ۴۰۰–۴۰۳: plan غیر-dict → `["prompt_plan must be an object"]`؛ ۴۰۵–۴۰۷: `goal` خالی/غیر-str → «prompt_plan.goal is empty»؛ ۴۰۹–۴۱۵: `sections` خالی یا حاوی entry خالی → مشکل؛ ۴۱۷–۴۱۹: `must_include`/`forbid` باید list باشند؛ ۴۲۱–۴۲۸: **قانون حافظه** — کامنت: «a model that cannot see the parent class cannot honour the inheritance»؛ برای effect==file، هر read با پیشوند `rom:` باید عیناً (به‌صورت str) در `sections` نقل شده باشد، وگرنه «{address} is read but never reaches the prompt». barrier/check «read nothing they need to quote».

### `_validate_test(test: object) -> list[str]` — خطوط ۴۳۳–۴۴۴
- غیر-dict → «test must be an object»؛ `kind` خارج از `TEST_KINDS` → پیام با فهرست؛ `assertions` باید list باشد؛ **به‌جز kind=="manual"**، test بدون assertion → «a {kind} test with no assertions verifies nothing» (۴۴۲–۴۴۳).

### `check_protection(instructions: list[dict]) -> list[str]` — خطوط ۴۵۲–۵۲۵
- **docstring (۴۵۳–۴۶۰):** «The rules no single instruction can violate on its own. This is where the promise about the GUI is actually kept. An individual instruction looks innocent; the damage is done by the second one to touch the same file, or by a page that quietly claims ownership of the design tokens. Both are visible only from above, so both are checked here, before a program is ever written to disk.»
- **منطق چهار فاز:**
  1. ۴۶۲–۴۶۵: `file_writers: dict[str,int]`، `const_writers: dict[str,int]`، `by_addr: dict[int,dict]`.
  2. ۴۶۷–۴۷۱: addr تکراری → «two instructions share address {addr}» (آخرین برندهٔ `by_addr`).
  3. ۴۷۳–۴۹۶: برای هر write: `segment_of` (خطای آدرس → skip، چون validate_instruction جداگانه گزارش می‌کند ۴۷۹–۴۸۰). **fs:** اگر EXTEND → legal by construction (۴۸۳–۴۸۴)؛ نوشتهٔ دومِ همان فایل → «{target} is written twice, at {first} and {addr} - a second pass must be an EXTEND» (۴۸۵–۴۸۸). **const:** نوشتهٔ دوم → «{target} is frozen after {first} but {addr} writes it again» (۴۹۱–۴۹۶).
  4. ۴۹۸–۵۱۲: زنجیرهٔ EXTEND: `parent = operands["continues"]`؛ والد ناموجود → «extends ..., which does not exist»؛ `parent >= addr` → «extends ..., which comes later»؛ مجموعهٔ writeهای fs والد و فرزند باید **دقیقاً برابر** باشند، وگرنه «extends {parent} but writes a different file» (۵۰۹–۵۱۲).
  5. ۵۱۴–۵۲۳: **قانون GUI** — کامنت: «Every UI instruction has to be able to see the frozen contracts, or it will invent its own. Reading them is the price of writing a screen.»؛ هر op از `("EMIT_PAGE","EMIT_COMPONENT","EMIT_ADMIN_PAGE","EMIT_ADMIN_SHELL")` باید هر دو آدرس `CONST_OWNER` (یعنی `const:tokens` و `const:ui_contract`) را در `reads` داشته باشد، وگرنه «{addr} builds UI without reading {frozen}».
  6. ۵۲۵: بازگشت مشکلات.

### `check_order(instructions: list[dict]) -> list[str]` — خطوط ۵۲۸–۵۵۵
- **docstring (۵۲۹–۵۳۵):** «No instruction may run before something it depends on... the entire value of the compiler is the claim that following the list in order works, and a schedule that quietly violates its own graph would break that claim at execution time, one expensive API call at a time.»
- **منطق:** ۵۳۷–۵۳۹: `seen: set[int]` و `produced: set[str] = set(PRELOADED)` (یعنی `const:profile` از قبل موجود است)؛ برای هر دستور به‌ترتیب: ۵۴۱–۵۴۵: هر `depends_on` غایب در `seen` → «{addr} runs before {need}»; ۵۴۶–۵۵۱: هر read که نه `rom:` است و نه در `PRELOADED` و نه در `produced` → «{addr} reads {text} before anything writes it»; ۵۵۲: `seen.add(addr)`؛ ۵۵۳: `produced` += writeهای آن. بازگشت ۵۵۵.

### `validate_program(instructions: list[dict]) -> list[str]` — خطوط ۵۵۸–۵۶۶
- **docstring:** «Every check in this module, over a whole instruction list.»
- ۵۶۱–۵۶۳: هر instruction با `validate_instruction`؛ هر مشکل با پیشوند `[{addr}]` (addr غایب → `?`)؛ ۵۶۴–۵۶۵: `check_protection` + `check_order`. سقف ۲۰۰-issue در همین‌جا نیست — در `compiler_engine._ISSUE_CAP` هنگام ساخت بلاک validation اعمال می‌شود (قفل تست `test_isa_contract.py:49-69`).

### `describe(name: str) -> str` — خطوط ۵۶۹–۵۷۲
- **docstring:** «One line about an opcode, for the disassembler and error messages.»
- `f"{name}: {op.summary}"` یا `"{name}: unknown opcode"`. مصرف‌کنندگان: `assembler.py:719/:859` (اعلامیهٔ fallback دستور بدون رندر اختصاصی — و تست `test_isa_contract.py:83/:96` که بودن/نبودنش را در خروجی رندر قفل می‌کند)، `compiler_runner.py:129` (نمایش CLI).

## ۶) پوشش ترتیبی فایل

| خطوط | چه چیزی هست | چرا لازم است |
|---|---|---|
| ۱–۳۶ | Docstring ماژول | اعلام هویت (spec محض)، سطوح Tanenbaum، قانون load/store، چهار سگمنت حافظه و فلسفهٔ قفل const |
| ۳۸–۴۱ | future + `re` + `NamedTuple` | تنها ابزارهای لازم |
| ۴۴–۴۵ | `ISAError` | نوع خطای یکتای معماری |
| ۴۸–۵۲ | هدر Memory + `SEGMENTS` | چهار سگمنت و ترتیب کانونی |
| ۵۴–۵۶ | `READ_ONLY` | سیاست «کسی rom را نمی‌نویسد» |
| ۵۸–۶۱ | `PRELOADED` | دادهٔ قبل-از-اجرا (`const:profile`) که کامپایلر remap قطعی typeها را ممکن می‌کند |
| ۶۳–۶۸ | `CONST_OWNER` | مالکِ یکتای `const:tokens`/`const:ui_contract` — سازوکار حفاظت design-system |
| ۷۰ | `_ADDRESS_RE` | گرامر آدرس |
| ۷۲–۷۸ | `Address` + `__str__` | نوع کانونی آدرس |
| ۸۰–۹۹ | `parse_address` | parse سخت‌گیر + گاردهای traversal/absolute |
| ۱۰۱–۱۰۹ | `segment_of` + `is_writable` | دو helper سیاست نوشتن |
| ۱۱۲–۱۲۰ | هدر Opcodes + `SECTIONS` + کامنت | barrier coarse بخش‌ها — جلوگیری از import مدلِ هنوز‌ننوشته |
| ۱۲۲–۱۲۷ | کامنت + `EFFECTS` | چهار نوع اثر و نحوهٔ verify |
| ۱۲۹–۱۳۹ | `Op` + `_op` | نوع دادهٔ opcode با budget توکن |
| ۱۴۱–۱۵۵ | bootstrap: INIT_REPO/BACKEND/DB/FRONTEND + EMIT_TOKENS/EMIT_UI_CONTRACT | بستری که همه چیز رویش می‌نشیند؛ tokens/contract آدرس const را می‌نویسند |
| ۱۵۷–۱۶۵ | data: EMIT_SCHEMA/MIGRATION/MODEL/SEED | لایهٔ داده |
| ۱۶۷–۱۸۱ | backend: REPOSITORY/SERVICE/DTO/UTIL/ROUTE/MIDDLEWARE/REGISTER_ROUTE | منطق کسب‌وکار و HTTP |
| ۱۸۳–۱۸۹ | frontend: API_CLIENT/COMPONENT/PAGE | لایهٔ نمایش |
| ۱۹۱–۲۰۵ | release: EMIT_ROUTER + EMIT_TEST + دو کامنت توجیهی | router بعد از admin؛ تست موضوعش کل درخت است |
| ۲۰۷–۲۱۱ | admin: EMIT_ADMIN_SHELL/ADMIN_PAGE | CRUD هر entity |
| ۲۱۳–۲۲۰ | EXTEND/VERIFY/CHECKPOINT (section=None) | سه opcode تخصیص‌دست‌کامپایلر |
| ۲۲۲–۲۲۷ | `EMITTERS` | مشتق‌گیری اعلامی از OPCODES (فعلاً بی‌مصرف) |
| ۲۲۹–۲۳۱ | `SPLIT_THRESHOLD` | آستانهٔ شکستن پاسخ به EMIT/EXTEND |
| ۲۳۴–۲۶۴ | هدر Quality gates + `CHECKS` | هشت پرسش الزامی پروژهٔ تولیدشده |
| ۲۶۶ | `TEST_KINDS` | چهار kind بلاک test |
| ۲۶۹–۲۸۲ | `_LABEL_RE` + کامنت case + `REQUIRED_FIELDS` | گرامر label و ۱۲ فیلد الزامی دستور |
| ۲۸۴–۳۸۸ | `validate_instruction` | کل اعتبارسنجی تک‌دستور در ۱۷ گام (بخش ۵) |
| ۳۹۰–۴۳۰ | `_validate_prompt_plan` | دستورپذیری «آنچه مدل گفته می‌شود» + قانون نقل rom: در sections |
| ۴۳۲–۴۴۴ | `_validate_test` | بلاک test معنادار (manual مستثنا) |
| ۴۴۶–۴۵۱ | هدر Whole-program protection | اعلام سطح دوم چک |
| ۴۵۲–۵۲۵ | `check_protection` | addr تکراری، write-once فایل/const، زنجیرهٔ EXTEND، قانون خواندن قراردادهای frozen توسط UI |
| ۵۲۷–۵۵۵ | `check_order` | ترتیب اجرا vs گراف وابستگی (depends_on + reads قبل از write) |
| ۵۵۷–۵۶۶ | `validate_program` | ترکیب سه چک با پیشوند [addr] |
| ۵۶۸–۵۷۲ | `describe` | جملهٔ یک‌خطی opcode برای disassembler/خطا |

پوشش ۱ تا ۵۷۲ بدون شکاف.

## ۷) بازبینی سخت‌گیرانه

1. **خطوط ۵۲، ۱۲۷، ۲۲۴–۲۲۷ — ثابت‌های اعلامی بی‌مصرف:** `SEGMENTS`، `EFFECTS` و `EMITTERS` در کل `src/` و `tests/` هیچ مصرف‌کننده‌ای ندارند (Grep: تنها ردپا تعریفشان است؛ مقایسه‌های segment همه لفظی‌اند، مثلاً ۴۸۲ و ۴۹۱). `EMITTERS` به‌ویژه ظاهراً برای کامپایلر ساخته شده اما کامپایلر منطق خودش را دارد — spec-دکوراسیون یا کد مردهٔ نرم؛ اگر روزی معنای «emitکننده» تغییر کند، بی‌مصرف‌بودنش کشف نمی‌شود چون هیچ تستی به آن تکیه ندارد.
2. **خطوط ۴۹۱–۴۹۶ در برابر docstring ۲۴–۲۶ — پوشش ناقص قانون «one designated owner»:** `CONST_OWNER` فقط دو آدرس را قفل می‌کند؛ یک دستور می‌تواند `const:هرچیز-دیگر` را یک‌بار بنویسد و `check_protection` فقط write-once را تضمین می‌کند نه «مالک designated». کامنت ۵۸–۶۰ (`const:profile`) با `PRELOADED` حل شده اما الگوی عمومیِ «مالک برای هر آدرس const» اعمال نشده — شکاف سیاست-در-برابر-پیاده‌سازی.
3. **خطوط ۵۰۷–۵۰۸ — کرش روی ورودی بدشکل در `check_protection`:** `parent >= addr` با addr غایب (`None`) → `TypeError` به‌جای مشکل گزارش‌شده. مسیر بروز: `compiler_runner.py:280` و `test_runner.py:906` فایل program.json روی دیسک را دوباره validate می‌کنند؛ program.json دست‌ویرایش‌شده با addr حذف‌شده + EXTEND، CLI را با exception می‌اندازد نه فهرست مشکل (نقض روحیهٔ «problems instead of raising» خط ۲۸۹).
4. **خطوط ۴۶۷–۴۷۱ — addr غایب دوبار:** دو دستور بدون `addr` → «two instructions share address None»؛ پیام گمراه‌کننده است (هیچ addr مشترکی در کار نیست، فیلد غایب است).
5. **خطوط ۹۵–۹۶ — false-positive گارد `..`:** `".." in path` هر path حاوی دو نقطهٔ متوالی را می‌راند، از جمله نام مشروع مثل `fs:v1..v2/report.html`؛ جهت خطا محافظه‌کارانه (fail-closed) است اما صریحاً مستند نیست که مقصود فقط traversal است.
6. **خطوط ۳۵۳–۳۵۶ — شمارش file-effect روی رشتهٔ خام:** `str(v).startswith("fs:")` روی writeهای پارس‌نشده؛ writeی مثل `"fs:x"` و `"fs:x "` (با فاصله) یکسان شمرده نمی‌شوند در حالی که `parse_address` فاصله‌ها را strip می‌کند (۹۱) — یعنی `check_protection` (۴۸۲–۴۸۹) می‌تواند دو writeِ «همان» فایل را دوتا فایل متفاوت ببیند (یا برعکس). عملی نیست چون کامپایلر کانونی می‌نویسد، اما قرارداد "byte-identical" (۳۳۴–۳۳۶) روی string-sort بنا شده نه آدرس کانونی.
7. **خطوط ۴۲۴–۴۲۸ — مقایسهٔ نقل‌قول رشته‌ای:** قانون حافظه، read را با `sections` به‌صورت رشتهٔ خام تطبیق می‌دهد؛ اگر کامپایلر در sections معادل کانونی متفاوتی (فاصله/حالت) بگذارد، false positive «is read but never reaches the prompt» تولید می‌شود. فعلاً در `compiler_engine` هر دو از یک منبع می‌آیند (سالم).
8. **خطوط ۱۴۲–۲۲۰ (tokens) در برابر SPLIT_THRESHOLD:** پنج opcode (EMIT_SERVICE=۲۲۰۰، EMIT_ROUTE=۲۴۰۰، EMIT_PAGE=۲۴۰۰، EMIT_ADMIN_SHELL=۲۰۰۰، EMIT_ADMIN_PAGE=۲۶۰۰، EXTEND=۲۰۰۰) از آستانهٔ ۲۰۰۰ بالاترند — یعنی اینها همیشه نامزد شکستن به EMIT/EXTEND هستند؛ عمدی است (budget «rough output budget, used to decide splitting»، ۱۳۵) اما شایان ذکر که ثابت‌های دو طرف مرز باید با هم خوانده شوند؛ کاهش `SPLIT_THRESHOLD` بدون بازبینی این جدول، اکثر دستورهای سنگین را می‌شکند.
9. **کد مردهٔ دیگر / TODO / خطر امنیتی:** TODO/FIXME — یافت نشد. خطر امنیتی: گاردهای traversal (`..`) و fs-مطلق (۹۷–۹۸) مثبت‌اند؛ چون فایل هیچ IO ندارد، سطح حمله‌ای ندارد؛ بدهی فنی اصلی همان بند ۱–۳ است (specهای اعلامی که enforce نمی‌شوند).
10. **ناسازگاری نام‌گذاری گزارش:** `validate_program` مشکلات تک‌دستوری را با `[addr]` پیشوند می‌زند ولی مشکلات protection/order را بدون پیشوند (۵۶۴–۵۶۵)؛ خوانندهٔ بلاک validation در program.json دو فرمت پیام می‌بیند (زیبایی‌شناختی، کم‌خطر).

## ۸) اتصال‌ها

**چه کسانی این فایل را import می‌کنند (src/):**
- `src/lazarus/engine/compiler_engine.py:57` (`from . import isa`) — مصرف دقیق: `isa.OPCODES` (:342)، `isa.SECTIONS` (:1283، :1505، :1804)، `isa.CHECKS` (:1296، :1299)، `isa.PRELOADED` (:1381، :1654)، `isa.SPLIT_THRESHOLD` (:1603، :1606)، `isa.validate_program` (:1781)؛ docstring کامپایلر (:46) قرارداد `check_protection` را نقل می‌کند.
- `src/lazarus/engine/compiler_runner.py:40` — `isa.SECTIONS` (:67)، `isa.describe` (:129)، `isa.validate_program` (:280).
- `src/lazarus/engine/assembler.py:44` — `isa.describe` (:719، :859).
- `src/lazarus/engine/test_runner.py:691` (import درون تابع) — `isa.validate_program(reloaded["instructions"])` (:906) در selftest.
- `src/lazarus/engine/profiles/flask_react_sqlite.py:77` — ارجاع مفهومی در کامنت («write these later is rejected by isa.check_protection, which is the whole [point]»).

**تست‌ها:**
- `tests/test_isa_contract.py:24` — قفل قرارداد: `est_tokens ∈ REQUIRED_FIELDS` (:38-39)، «missing field 'est_tokens'» (:42-46)، صداقت بلاک validation (issue_count/truncated، :49-52)، سقف ۲۰۰ با پرچم truncated (:59-69 با monkeypatch روی `ce.isa.validate_program`)، رندر `EMIT_UTIL` با امضای متدها و `isa.describe` به‌عنوان fallback (:76-96).
- `tests/test_shared_tools.py:22` — `isa.SECTIONS == ("bootstrap","data","backend","frontend","admin","release")` و نبودِ `order = ["bootstrap"` هاردکد در compiler_runner (:67-70) — فیکس T7.3.
- پوشش غیرمستقیم: `reference_rom` (قالب مرجع) از طریق `ce.compile_blueprint(reference_rom.blueprint())` در fixture هر دو تست بالا؛ `tests/test_engine_selftest.py`/selftest داخلی `test_runner.py:691-906`.

**این فایل چه چیزهایی را مصرف می‌کند:** هیچ — بدون import درون‌پکیجی، بدون IO؛ «consumes» آن فقط رشته‌های JSON دستور/برنامه‌ای است که کامپایلر می‌سازد (contract: ۱۲ فیلد `REQUIRED_FIELDS`).

## بسته‌شدن CMP-UI-001 (PR #54)

`CONST_OWNER` صاحب سوم گرفت: `const:ui_primitives` → `EMIT_UI_CONTRACT` (تک‌نویسنده در سطح ISA). دو ثابت تازه `UI_PACKAGE_PREFIX = "frontend/src/ui/"` و `UI_CONTRACT_WRITER_OP`؛ در `check_protection` هر نوشتن fs داخل پیشوند (جز همان op) تخلف است — «primitives engine-authoredاند و هیچ instruction حق بازنویسی‌شان را ندارد». هم‌راستایی با پروفایل با پروب `tests/test_cmp_ui_001.py` قفل شده است.

## بسته‌شدن ISA-PATH-004 (PR #64)

`parse_address` فقط spellings کانونیک fs را می‌پذیرد: `//`، قطعات `.`، و slash انتهایی → `ISAError` در زمان کامپایل (نه «already exists» دیرهنگام در build). فرم‌های غیرکانونیک که قبلاً قانونی شمرده می‌شدند در برابر Editor دو address به نظر می‌رسیدند ولی یک فایل بودند — protection اکنون یک spelling برای هر فایل می‌بیند. پروب‌ها: `tests/test_isa_path_004.py` (۹ پروب).

## بسته‌شدن ISA-VAL-008 (PR #69)

`validate_instruction` بر روی ورودی بدخیم total ماند (فهرست مشکلات برمی‌گرداند، exception نمی‌دهد): `est_tokens` فقط integer نامنفیِ غیر-boolean می‌پذیرد (bool زیرکلاس int است و گارد جدا می‌خواهد؛ عدد منفی دروغ در گزارش هزینه است)؛ و عناصر `reads`/`writes` پیش از set/sorted/parse باید string باشند — عنصر سرگردان به‌عنوان یک مشکل bounded همراه با repr مقادیر متخلف گزارش و حلقه ادامه می‌یابد، پس یک عنصر بد دیگر کل validator را با TypeError نمی‌کشد (repro ممیزی: `['rom:context', 7]`). پروب‌ها: `tests/test_isa_val_008_cost_and_types.py` (۸ پروب شامل دو کنترل مثبت).
