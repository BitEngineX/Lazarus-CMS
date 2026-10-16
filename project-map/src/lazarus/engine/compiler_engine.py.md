# مستند کامل فایل `src/lazarus/engine/compiler_engine.py`

> تولیدشده در بازبینی عمیق ۴-عاملی LAZARUS · commit 00c699e · tag v5.13.3 · تاریخ 2026-10-16

## ۱) شناسنامه

| ویژگی | مقدار |
|---|---|
| مسیر کامل | `src/lazarus/engine/compiler_engine.py` |
| تعداد خطوط واقعی | ۱۸۹۶ خط (wc -l) |
| نوع فایل | پایتون — بزرگ‌ترین ماژول موتور؛ «کامپایلر» سیستم |
| جایگاه در پکیج | `src/lazarus/engine/` — بین blueprint و ISA |
| خلاصهٔ یک‌خطی | `compile_blueprint`: تبدیل قطعی و بی‌APIِ blueprint به برنامهٔ دستورهای مرتب ISA — symbol table، انتخاب opcode، گراف وابستگی از reads/writes، شکستن چرخه‌ها با Tarjan، زمان‌بندی Algorithm T با tie-break، split به EMIT/EXTEND، و validate نهایی |

docstring ماژول (خطوط ۱–۴۸) قرارداد کلیدی را می‌گوید: «Nothing here calls an API. The compiler is a pure function of (blueprint, profile)» — کل سیستم را می‌توان با صفر کوئوتا ساخت و تست کرد و دو اجرا روی یک blueprint خروجی بایت‌یکسان می‌دهد؛ «a diff between two programs is a real design change and never noise». پایپ‌لاین ۸ مرحله‌ای «با نام‌های Dragon Book»: load، symbols، selection، graph، cycles (Tarjan)، schedule (Knuth Algorithm T)، split، emit. دو چیز که کامپایلر از blueprint سخت‌گیرانه‌تر است: **Admin coverage** (هر entity قابل‌نوشتنی صفحهٔ CRUD کامل می‌گیرد، حتی اگر طرح فراموشش کرده باشد — در `synthesized` ثبت می‌شود) و **Visual integrity** (tokenها و ui_contract زود نوشته و فریز می‌شوند؛ هیچ instruction UI حق نوشتنشان را ندارد و `isa.check_protection` برنامهٔ نقض‌کننده را رد می‌کند).

## ۲) جایگاه در معماری

این فایل مرحلهٔ ۴ پایپ‌لاین است: chat → Proposal → **Blueprint → [compiler] → ISA program** → executor. `session.py` پس از تأیید blueprint_review کار `compile` را اجرا می‌کند و خروجی `program.json` در `engine/` پروژه ذخیره می‌شود؛ `compiler_runner.py` پوستهٔ CLI همین تابع است و `blueprint_runner`/demo هم از مسیر همین فایل عبور می‌کنند. مالکیت: شکل نهایی برنامهٔ ISA (آدرس‌ها، ترتیب، وابستگی‌ها، split، گیت‌ها/چک‌پوینت‌ها، آمار و notes) و سیاست‌های depth (`standard`/`quick`/`demo`). ورودی‌اش فقط (blueprint، profile) است و هیچ کال API یا شبکه‌ای ندارد — به همین دلیل تست‌های آفلاین کل build ممکن‌اند.

## ۳) وابستگی‌ها (import ها)

| واردشده | از کجا | دقیقاً برای چه |
|---|---|---|
| `json` | stdlib (خط ۵۲) | `json.load` برای blank/load program (۹۲، ۹۸) و `json.loads(json.dumps(draft))` به‌عنوان deep-copy ارزان در `_split` (۱۶۱۲) |
| `math` | stdlib (خط ۵۳) | `math.ceil` در `_split` (۱۶۰۶، ۱۶۱۴) |
| `os` | stdlib (خط ۵۴) | `SCRIPT_DIR` (۶۳ — **کد مرده**، بند ۷)، `os.makedirs` در `save_program` (۱۰۵)، `os.path.isfile` در `compile_file` (۱۸۳۸) |
| `re` | stdlib (خط ۵۵) | `_TOKEN_BAD` (۱۱۳)، استخراج کلمات entity در `_entity_types` (۷۸۳، ۷۸۸)، `_CALL_RE` (۷۹۵) |
| `isa` | `src/lazarus/engine/isa.py` (خط ۵۷) | `OPCODES` (۳۴۲)، `SECTIONS`/`CHECKS`/`PRELOADED` (۱۲۸۳، ۱۲۹۶، ۱۳۸۱، ۱۵۰۵)، `SPLIT_THRESHOLD` (۱۶۰۳)، `validate_program` (۱۷۸۱) |
| `paths` | `src/lazarus/engine/paths.py` (خط ۵۸) | `paths.template("program_blank.json")` (۶۴) و `paths.artifact("workbench")` (۶۵ — **کد مرده**) |
| `profiles` | `src/lazarus/engine/profiles` (خط ۵۹) | `profiles.get(profile_name)` (۱۷۱۳)، `profiles.DEFAULT` (۱۶۹۳)، متدهای پروفایل (BOOTSTRAP، migration_file، model_file، …) در همهٔ selectها |
| `load_blueprint, validate` | `src/lazarus/engine/blueprint_engine.py` (خط ۶۰) | بارگذاری blueprint در `compile_file` (۱۸۴۰) و اعتبارسنجی در `compile_blueprint` (۱۷۱۴) |
| `atomic_write` | `src/lazarus/engine/lib.py` (خط ۶۱) | نوشتن اتمیک program.json در `save_program` (۱۰۶) |

import داخل تابع: ندارد.

## ۴) ثابت‌ها و متغیرهای سطح ماژول

| نام | نوع | مقدار/پیش‌فرض | نقش و اثر |
|---|---|---|---|
| `SCRIPT_DIR` | str | `os.path.dirname(os.path.abspath(__file__))` (خط ۶۳) | **کد مرده** — در کل src هیچ مصرفی ندارد (Grep تأیید کرد؛ فقط proposal_runner و lib نسخهٔ خودشان را دارند) |
| `BLANK_PATH` | str | `paths.template("program_blank.json")` (۶۴) | مسیر قالب program خالی برای `blank_program()` |
| `WORKBENCH` | str | `paths.artifact("workbench")` (۶۵) | **کد مرده** — هیچ مصرفی ندارد |
| `COMPILER_VERSION` | int | `1` (۶۷) | در `program["source"]["compiler_version"]` ثبت می‌شود (۱۷۹۲)؛ برای diff/راستی‌آزمایی |
| `_SEGMENT_ORDER` | dict | `{"const":0,"rom":1,"ram":2,"fs":3}` (۷۱) | ترتیب segmentها در prompt؛ «قواعد ثابت اول، بعد چه ساخته شود، بعد چه هست، بعد فایل‌ها» |
| `MAX_PARTS` | int | `4` (۷۵) | سقف قطعه‌های split؛ کامنت: «چهار کال برای یک فایل یعنی فایل جاه‌طلبانه است» |
| `_ISSUE_CAP` | int | `200` (۷۹) | سقف issues در block `validation`؛ `issue_count` و `truncated` برش را اعلام می‌کنند |
| `_TOKEN_BAD` | compiled regex | `[^A-Za-z0-9_.-]+` (۱۱۳) | پاک‌سازی id به کامپوننت مسیر آدرس |
| `_ALWAYS_FORBID` | tuple[str,…] | ۲ عبارت (۲۷۰–۲۷۳) | ممنوعیت همیشگی هر prompt: «فایل دیگری نساز/تغییر نده» و «با توضیح/diff/فایل ناقص جواب نده» |
| `_ITEM_COST` | dict[str, tuple[int,int]] | ۱۱ opcode (۳۵۲–۳۶۴) | `(توکن مارجینال per-item, تعداد typical)`: EMIT_ROUTE (380,5)، EMIT_SERVICE (300,5)، EMIT_REPOSITORY (220,5)، EMIT_DTO (90,8)، EMIT_MODEL (90,8)، EMIT_SCHEMA (60,8)، EMIT_PAGE (200,4)، EMIT_COMPONENT (120,2)، EMIT_API_CLIENT (140,5)، EMIT_ADMIN_PAGE (180,0)، EMIT_UTIL (120,4)؛ typical صفر برای ADMIN_PAGE عمدی است تا همیشه split شود (کامنت ۳۴۷–۳۵۱: «پرسیدن هر دو نیم در یک پاسخ دقیقاً همان چیزی است که نیم دوم را placeholder می‌کند») |
| `_CALL_RE` | compiled regex | `^\s*(GET|POST|PUT|PATCH|DELETE|HEAD|OPTIONS)\s+(\S+)` با IGNORECASE (۷۹۵–۷۹۶) | تطبیق «GET /path» در calls صفحه‌ها |
| `_SECTION_CHECKS` | dict[str, tuple[str,…]] | data:(schema_parity)، backend:(contract_conformance,wiring_backend)، frontend:(wiring_frontend,gui_integrity)، admin:(admin_coverage)، release:(usecase_executable,import_sanity) (۱۲۶۱–۱۲۶۷) | کدام VERIFY per-section ساخته شود |
| `_SPLIT_PLANS` | dict[str, tuple[str,…]] | ۷ کلید (۱۵۴۲–۱۵۸۰) | متن «این کال چه بخشی را می‌نویسد» برای هر opcode: EMIT_PAGE (2)، EMIT_ADMIN_PAGE (2)، «EMIT_ADMIN_PAGE/plain» (2 — برای صفحهٔ ادمین غیر-CRD مثل sign-in)، EMIT_ADMIN_SHELL (2)، EMIT_SERVICE (2)، EMIT_REPOSITORY (2)، EMIT_ROUTE (2) |

متغیر سراسری دیگری وجود ندارد؛ همهٔ state در locals و در شیء `Notes` می‌ماند.

## ۵) کلاس‌ها و توابع

(به ترتیب تعریف؛ `->`/ورودی مطابق امضا)

### کلاس `CompileError(Exception)` (خطوط ۸۲–۸۳)
docstring: «The blueprint cannot be turned into a program». یک attribute اضافه به‌صورت دینامیک در ۱۸۲۷ (`error.program = program`) می‌گیرد تا caller بتواند برنامهٔ نامعتبر را ذخیره کند.

### `blank_program() -> dict` (۹۱–۹۳)
خواندن `BLANK_PATH` و برگرداندن dict. IO: خواندن فایل. raises: `OSError/json.JSONDecodeError` (handle نمی‌شود).

### `load_program(path) -> dict` (۹۶–۱۰۱)
خواندن JSON؛ اگر dict نبود یا کلید `instructions` نداشت → `CompileError(f"{path} is not a Lazarus program")`.

### `save_program(data, path) -> None` (۱۰۴–۱۰۶)
`os.makedirs` برای dirname؛ `atomic_write` با `json.dumps(indent=2, ensure_ascii=False)`. عوارض: IO اتمیک.

### `_token(value) -> str` (۱۱۶–۱۱۹)
docstring: «A blueprint id as an address path component». نرمال‌سازی: جایگزینی غیرمجازها با `_`، بریدن `._-` از دو سر؛ خالی → `"unnamed"`.

### `_pointer(*parts) -> str` (۱۲۲–۱۲۳)
ساخت JSON Pointer: `"/" + "/".join(parts)`.

### `build_symbols(bp) -> dict[str, str]` (۱۲۶–۱۷۶)
docstring (۱۲۸–۱۳۴): هر نود blueprint آدرس نمادین می‌گیرد که به JSON Pointer حل می‌شود؛ «تداخل خطاست نه last-write-wins، چون دو نود با یک آدرس بی‌صدا merge می‌شدند». گام‌ها: seed اولیه `rom:context→/design_context` و `rom:architecture→/architecture` (۱۳۵–۱۳۶)؛ تابع درونی `put` که تداخل آدرسِ با pointer متفاوت را `CompileError` می‌کند (۱۳۸–۱۴۳)؛ سپس به ترتیب: modules (۱۴۵–۱۴۷)، enums (۱۴۹–۱۵۱)، classes+methods (۱۵۳–۱۵۹)، tables (۱۶۱–۱۶۳)، screens (۱۶۵–۱۶۷)، endpoints (۱۶۹–۱۷۱)، use_cases (۱۷۳–۱۷۴). raises: `CompileError` روی تداخل.

### اکسسورهای blueprint (۱۸۴–۲۲۹)
- `_modules(bp) -> list[dict]` (۱۸۴–۱۸۶): `architecture.modules` فقط dictها.
- `_tables(bp)` (۱۸۹–۱۹۱): `data_model.tables` فقط dictها.
- `_screens(bp)` (۱۹۴–۱۹۶): `ui.screens` فقط dictها.
- `_endpoints(bp)` (۱۹۹–۲۰۱): `api.endpoints` فقط dictها.
- `_classes(bp)` (۲۰۴–۲۰۵): `bp["classes"]` فقط dictها.
- `_class_id(entry) -> str` (۲۰۸–۲۰۹): `_token(id یا name)`.
- `_stereotype(entry) -> str` (۲۱۲–۲۱۳): stereotype کم‌حرف‌شده.
- `_by_id(bp) -> dict[str, dict]` (۲۱۶–۲۱۷): نقشهٔ class_id→class (آخرین برنده روی id تکراری).
- `_table_for(bp, class_id) -> dict \| None` (۲۲۰–۲۲۴): جدولی که `maps_to_class` آن با class_id یکی است.
- `_module_of(bp, class_id) -> str` (۲۲۷–۲۲۹): ماژولِ کلاس یا `"core"`.

### `_fk_order(tables) -> list[dict]` (۲۳۲–۲۶۳)
docstring (۲۳۴–۲۴۱): ترتیب جداول بر اساس نیاز foreign key — «شمارهٔ migration از این می‌آید و migration شماره‌دار که جدول را قبل از جدول ارجاع‌شده بسازد در اولین اجرا می‌میرد». self-reference نادیده؛ چرخهٔ باقی‌مانده الفبایی شکسته می‌شود («wrong in principle and fine in practice» — SQLite defer ندارد؛ gap ثبت می‌شود). گام‌ها: نقشهٔ name→table (۲۴۲)؛ `needs[name]` = مجموع referenceهای شناخته‌شده و غیر-self (۲۴۳–۲۵۰)؛ حلقهٔ while: `ready` = بقیه‌ای که نیازشان در `placed` است؛ اگر خالی (چرخه) → `remaining[0]` (۲۵۶–۲۵۸)؛ قرار دادن و حذف از remaining (۲۵۹–۲۶۲).

### `_draft(op, label, section, *, file=None, operands=None, reads=(), memory=(), goal="", rules=(), must_include=(), forbid=(), assertions=(), test_kind="static", items=0) -> dict` (۲۷۶–۳۱۲)
docstring (۲۸۳–۲۸۹): «یک instruction قبل از آدرس‌دار شدن»؛ `memory` جدا از `file` نگه داشته می‌شود چون در split، فایل توسط همهٔ قطعه‌ها نوشته می‌شود ولی فکت‌ها فقط با فرود آخرین قطعه درست‌اند. گام‌ها: `writes = [f"fs:{file}"]` اگر file هست (۲۹۱)؛ برگرداندن dict با op/label/section/operands/`reads` sorted-set/`writes`/`memory` sorted-set/`prompt_plan{goal, sections=[] (توسط _finish پر می‌شود), must_include, forbid (+_ALWAYS_FORBID)}`/`test{kind, assertions بدون خالی‌ها}`/`est_tokens=0`/`status="pending"` و فیلدهای scratch: `_rules`، `_items`، `_forward=[]`.

### `_sections_for(draft) -> list[str]` (۳۱۵–۳۲۶)
docstring (۳۱۶–۳۲۳): «هر rom: که خوانده می‌شود باید در prompt باشد — ISA آن را enforce می‌کند؛ چون API فقط این prompt را می‌بیند. کلاسی که والدش را نقل نکند subclass بدون والد می‌سازد». ترتیب: reads مرتب‌شده بر `(segment order, آدرس)` + `rules.{name}`ها.

### `_estimate(draft) -> int` (۳۲۹–۳۴۴)
docstring (۳۳۰–۳۴۱): «فقط به‌اندازهٔ یک سؤال دقیق: آیا split لازم است؟ عمداً رو به بالا سوگیری دارد — تخمین کم = پاسخ truncated و کال تلف‌شده؛ تخمین زیاد = یک کال کوچک‌تر اضافه». فرمول: `max(200, op.tokens + marginal*(items - typical))` (۳۴۴). raises: `KeyError` اگر op در OPCODES نباشد (نباید رخ دهد).

### کلاس `Notes` (۳۷۲–۳۹۲)
docstring: «Everything the compiler decided that a reader deserves to be told».
| صفت | نوع | مقدار اولیه | نقش |
|---|---|---|---|
| `overrides` | list[dict] | `[]` | تصمیم‌های override (شکل: where/was/now/why) |
| `gaps` | list[dict] | `[]` | سوراخ‌های طرح (where/what) |
| `synthesized` | list[dict] | `[]` | چیزهای ساخته‌شدهٔ اضافه (what/why) |
| `cycles` | list[dict] | `[]` | چرخه‌های شکسته‌شده (خط ۱۴۸۷) |
| متد `override(where, was, now, why)` | — | ۳۸۱–۳۸۴ | append با dedupe |
| متد `gap(where, what)` | — | ۳۸۶–۳۸۹ | append با dedupe |
| متد `synthetic(what, why)` | — | ۳۹۱–۳۹۲ | append بدون dedupe |

### `_select_bootstrap(bp, profile, notes) -> list[dict]` (۳۹۵–۴۱۱)
برای هر `profile.BOOTSTRAP` یک draft با op/label/file از step؛ reads همیشه `["const:profile","rom:context"] + step.reads`؛ memory `ram:file.{token(file)}`؛ `test_kind="static"` اگر assertions دارد وگرنه `"manual"` (۴۰۷)؛ `step.writes_const` به writes اضافه می‌شود (۴۰۹ — نوشتن const:tokens/ui_contract از همین‌جا).

### `_select_data(bp, profile, notes) -> list[dict]` (۴۱۴–۵۲۸)
گام‌ها: (۱) `_fk_order` و برای هر جدول: remap نوع SQL با `profile.remap_sql` و ثبت override (۴۲۲–۴۲۶)؛ محاسبهٔ referenceهای شناخته‌شده (۴۲۸–۴۳۲)؛ draft `EMIT_SCHEMA` با migration_file شماره‌دار، reads شامل `ram:schema.{ref}`ها، must_include (ستون‌ها/unique/FK/ON DELETE)، assertions شامل ۶ ستون اول، `items=len(columns)` (۴۳۴–۴۵۲). (۲) اگر جدولی هست: draft `EMIT_MIGRATION` برای runner — «فایل‌های SQL شماره‌دار به‌ترتیب، هر کدام یک‌بار، درون transaction»؛ must_include: جدول `schema_migrations`، «اجرای دوم no-op»، «شکست rollback و گزارش فایل مقصر» (۴۵۴–۴۶۸). (۳) برای هر class با stereotype `entity` مرتب‌شده: بدون جدول → `notes.gap` (۴۷۶–۴۷۷)؛ محاسبهٔ parent/relationships/targets فیلترشده به modeled (۴۷۹–۴۸۵)؛ reads شامل والد (کامنت ۴۹۰–۴۹۱: «قاعدهٔ وراثت: نام والد در prompt، وگرنه مدل بدون والد ساخته می‌شود»)؛ draft `EMIT_MODEL` (۴۹۵–۵۰۹). (۴) اگر جدولی هست: draft `EMIT_SEED` — «seed idempotent که نصب خالی را usable کند + ادمینی که رمزش از environment می‌آید، هرگز hard-code» (۵۱۱–۵۲۶).

### `_handler_class(endpoint) -> str` (۵۳۱–۵۳۲)
tokenِ بخش اول `handler` قبل از نقطه.

### `_calls_of(entry) -> list[str]` (۵۳۵–۵۴۳)
docstring: «Class ids that this class's methods call, in blueprint order, deduplicated» — روی `methods[].calls`، tokenِ بخش اول هر call، dedupe حفظ ترتیب.

### `_select_backend(bp, profile, notes) -> list[dict]` (۵۴۶–۷۷۰)
بزرگ‌ترین select. گام‌ها: (۱) `by_id`، `entities`، `modeled` (کامنت ۵۵۰–۵۵۲: «فقط entityهایی که واقعاً فایل مدل گرفتند قابل وابستگی‌اند؛ entity بدون جدول EMIT_MODEL نداشت پس خواندن ram:model برایش وابستگی به instruction ناموجود بود») (۵۴۸–۵۵۳). (۲) دو draft `EMIT_MIDDLEWARE`: `errors` (exceptionهای دامنه + یک handler واحد Flask؛ must_include چهار نوع NotFound/Validation/Conflict/Permission) (۵۵۵–۵۶۸) و `auth` (require_auth و require_admin جدا؛ 401 بی‌هویت / 403 هویتِ ناکافی) (۵۶۹–۵۸۱). (۳) اگر enum هست: `EMIT_UTIL` enums با must_include «هر enum از str و Enum ارث ببرد تا بدون encoder سفارشی سریالایز شود» (۵۸۳–۵۹۷). (۴) تابع درونی `dependency_reads(entry)` (۵۹۹–۶۱۷): hard reads بر اساس stereotype هدف‌های call (repository/service/dto/util) و `touched` = اتحاد call-targetهای modeled با entity typeهای موجود در امضاها (∩ modeled، مرتب‌شده). (۵) حلقهٔ classes مرتب‌شده بر class_id (۶۱۹–۶۹۹): `base_reads` مشترک (profile، rom:class خود، ram:middleware.errors، hard، model/rom برای touched، والد + ram slot والد بر اساس stereotype — slot map در ۶۳۳–۶۳۴؛ گارد ۶۳۵: ram والد entity فقط اگر modeled)؛ سپس بر اساس stereotype: `EMIT_REPOSITORY` (must_include: «یک متد per contract، همان نام‌ها و پارامترها»، «session از constructor می‌آید») (۶۳۸–۶۵۴)؛ `EMIT_SERVICE` (must_include: preconditions قبل از هر write، «transaction اینجا commit می‌شود و هیچ‌جا دیگر»، «هیچ import فلک در فایل») (۶۵۵–۶۷۱)؛ `EMIT_DTO` (must_include: «هیچ فیلد private/internal هرگز بیرون نمی‌رود»؛ assertion `to_dict`) (۶۷۲–۶۸۵)؛ `EMIT_UTIL`/value_object (must_include: «helperهای خالص بدون I/O و بدون import فریم‌ورک») (۶۸۶–۶۹۹). (۶) grouping روت‌ها بر اساس ماژولِ handler (کامنت ۷۰۱–۷۰۳: «دو controller در یک ماژول در یک Flask blueprint می‌مانند؛ جدا کردن‌شان دو url_prefix برای یک concern می‌سازد»)؛ handler ناشناخته → `notes.gap` (۷۰۹–۷۱۲)؛ برای هر ماژول مرتب: reads شامل controllerها + ram هدف‌های call آنها (با فیلتر modeled برای model) + rom:endpointها؛ draft `EMIT_ROUTE` با must_include «مسیر/متد/status دقیق هر endpoint»، «decorator authی که سطح auth endpoint می‌گوید»، «بدون business logic و بدون دسترسی دیتابیس» (۷۱۴–۷۵۰). (۷) اگر grouped: draft `REGISTER_ROUTE` — رجیستری با `register_blueprints(app)` (۷۵۲–۷۶۵)؛ وگرنه `notes.gap("api", ...)` (۷۶۶–۷۶۸).

### `_entity_types(entry, entities) -> set[str]` (۷۷۳–۷۹۲)
docstring: «Entity classes named in this class's method signatures and attributes». روی `methods[].output.type`، `methods[].inputs[].type`، `attributes[].type` با regex کلمات، اتحاد با entities؛ منهای خود کلاس (۷۹۲).

### `_endpoint_index(bp) -> dict[tuple[str,str], dict]` (۷۹۹–۸۰۵)
نقشهٔ `(METHOD.upper(), path)`→endpoint (آخرین برنده روی تکرار).

### `_screen_endpoints(bp, screen) -> tuple[list[dict], list[str]]` (۸۰۸–۸۳۱)
docstring (۸۱۰–۸۱۸): «endpointsهایی که calls صفحه واقعاً نام می‌برد + callهای خام بی‌تطبیق. نیمهٔ دوم audit trail است: call بی‌تطبیق قبلاً بی‌صدا حذف می‌شد و صفحه بعدش API route می‌ساخت که backend نداشت — همان 404 که اولین build زنده از آن مُرد». گام‌ها: index؛ برای هر call: `_CALL_RE` match؛ endpoint پیدا → append با dedupe؛ `None` و متن غیرخالی → unmatched (۸۲۲–۸۳۱).

### `_is_admin(screen) -> bool` (۸۳۴–۸۳۷)
«admin» در متن `id + name + route + actor` کم‌حرف‌شده.

### `_component_names(screen) -> list[str]` (۸۴۰–۸۶۰)
docstring (۸۴۲–۸۴۹): «کامپوننت‌هایی که صفحه نام می‌برد، هر شکلی که مرحلهٔ ۸ نوشت» — مدل گاهی به‌جای list رشته، `[{"name": ...}]` می‌دهد «و تفاوت تا ظهور فایلی به نام `NamePostCardRoleOnePostInTheIndexShowingTitle.jsx` نامرئی است». گام‌ها: برای هر آیتم: dict → `name/component/id`، else → خود آیتم؛ strip؛ خالی رد (۸۵۲–۸۶۰).

### `_select_frontend(bp, profile, notes) -> list[dict]` (۸۶۳–۹۶۶)
گام‌ها: `frozen = ["const:tokens","const:ui_contract"]` (۸۶۶)؛ (۱) grouping endpoints بر ماژول و برای هر ماژول draft `EMIT_API_CLIENT` — «یک تابع per endpoint روی یک request() مشترک»؛ must_include: request() مالک base URL/headers/error، «ApiError با body پارس‌شده» (۸۷۴–۸۹۲). (۲) `wanted`: هر نام کامپوننتِ صفحه‌ها که در `profile.BASE_COMPONENTS` نیست (کامنت ۸۹۴–۸۹۶: «کامپوننت پایه بازسازی نمی‌شود — این کل منطق فریز کردن contract است») (۸۹۷–۹۰۳)؛ برای هر نام مرتب: `users = wanted[name][:3]`، subject = اولین entity که نامش در نام کامپوننت است (۹۰۶–۹۰۸)؛ draft `EMIT_COMPONENT` — «presentational، کاملاً props‌محور»؛ must_include: «بدون data fetching و بدون router import»، «empty state صریح» (۹۱۳–۹۲۷). (۳) حلقهٔ screens غیر-ادمین مرتب (۹۲۹–۹۶۴): `_screen_endpoints` و ثبت gap برای unmatched (۹۳۸–۹۴۱)؛ reads = profile+frozen+rom:screen خود+ram:component سفارشی‌ها+ram:api ماژول‌ها+rom:endpointها؛ draft `EMIT_PAGE` با operands شامل `unmatched_calls` اگر هست (۹۵۴)؛ must_include: «loading، error، empty و loaded هر چهار صریح»، «داده از api client نه fetch()»؛ `items=len(custom)+len(endpoints)`.

### `_select_demo_page(bp, profile, notes) -> list[dict]` (۹۶۹–۱۰۱۰)
docstring (۹۷۰–۹۷۷): «یک صفحهٔ استاتیک کامل برای depth="demo"… HTML + inline CSS + inline JS که همهٔ endpointها را با URLهای same-origin صدا می‌زند. بدون build، بدون npm، بدون React». گام‌ها: endpointهای مرتب، paths؛ یک draft `EMIT_PAGE` با `file="frontend/dist/index.html"`؛ goal بلند: «ONE complete self-contained static HTML page … dark theme, system fonts, cards, loading states …» (۹۸۷–۹۹۸)؛ must_include: `<script>` با fetch فقط relative URL («هرگز absolute http://، هرگز localhost»)، یک section per endpoint، `<style>` بدون style= برای layout، loading/error برای هر fetch (۱۰۰۰–۱۰۰۶)؛ assertions `<!DOCTYPE html`، `fetch(` و ۶ path اول.

### `_select_admin(bp, profile, notes) -> list[dict]` (۱۰۱۳–۱۱۵۷)
docstring (۱۰۱۴–۱۰۲۲): «پنل ادمین، چه blueprint بخواهد چه نه. Generatorها این بخش را رد می‌کنند… پس coverage از اینجا، از روی فهرست entityها، تصمیم گرفته می‌شود و blueprintی که screen را فراموش کرده یکی synthesized و ثبت‌شده می‌گیرد». گام‌ها: entitiesِ دارای جدول مرتب (۱۰۲۷–۱۰۲۸)؛ خالی → `[]` (۱۰۲۹–۱۰۳۰)؛ `admin_screens` = صفحات ادمین بر اساس `_is_admin` (۱۰۳۲–۱۰۳۵)؛ `auth_modules` = ماژول‌های منحصربه‌فرد handlerهای endpointها مرتب (۱۰۳۷–۱۰۳۸)؛ draft `EMIT_ADMIN_SHELL` — «layout، sidebar پوشش‌دهندهٔ هر entity، هویت لاگین، sign-out، گارد redirectکنندهٔ بازدیدکنندهٔ بی‌اعتبار»؛ must_include: «یک nav entry برای هر entity»، «گارد تا شناخته‌شدن هویت هیچ رندر نمی‌کند تا پنل قبل از redirect فلش نزند» (۱۰۴۰–۱۰۵۵). سپس حلقهٔ entityها (۱۰۵۷–۱۱۰۷): endpointهای مرتبط با substring (۱۰۶۳–۱۰۶۵)؛ فهرست فعل‌های غایب GET/POST/PUT/DELETE → gap (۱۰۶۸–۱۰۷۲)؛ `matching` صفحات ادمینِ ادعاکننده → `claimed.update`؛ بدون matching → `notes.synthetic("admin screen for {class_id}", ...)` (۱۰۷۴–۱۰۸۰)؛ draft `EMIT_ADMIN_PAGE` با operands `synthesized: not matching`؛ must_include: «هر چهار عملیات، هیچ‌کدام stub»، «یک فیلد فرم per attribute قابل‌ویرایش با input type و validation درون‌خطی»، «delete اول confirm و list بعد از هر write موفق رفرش»، «خطای server validation کنار فیلد مقصر» (۱۰۸۸–۱۱۰۷). سپس صفحات ادمینِ ادعا‌نشده (کامنت ۱۱۰۹–۱۱۱۴: «sign-in، dashboard، settings — بدون این حلقه از هر دو رد می‌شوند و router به route بی‌کامپوننت اشاره می‌کند؛ همان شکستی که گارد به آن وابسته است: redirect به صفحهٔ sign-in که هیچ‌وقت ساخته نشد») (۱۱۱۵–۱۱۵۵): `gateway = "login" in id/route` (۱۱۲۸ — «صفحهٔ sign-in نمی‌تواند پشت گاردی بنشیند که مردم را به خودش می‌فرستد؛ تنها route ادمین بیرون shell»)؛ reads بدون ram:admin.shell برای gateway؛ must_include شرطی بیرون/درون shell (۱۱۴۷–۱۵۵۲)؛ assertions `export function {name}`.

### `_select_release(bp, profile, notes, earlier) -> list[dict]` (۱۱۶۰–۱۱۹۱)
docstring: «router، که به هر صفحه نیاز دارد، و checks، که به همه‌چیز». گام‌ها: `pages` = memoryهای `ram:page.*`/`ram:admin.page.*` از همهٔ drafts قبلی (۱۱۶۴–۱۱۶۵)؛ خالی → gap «no screens … nothing to route» و `[]` (۱۱۶۶–۱۶۶۹)؛ draft `EMIT_ROUTER` با file `{FRONTEND}/src/router.jsx` و reads شامل همهٔ rom:screenها و pages و (شرطی) `ram:admin.shell`؛ must_include: «هر screen route از blueprint، درست همان‌طور که هست»، «route sign-in بیرون گارد تا بدون session در دسترس بماند»، «catch-all 404 و root error boundary»، «lazy-loaded با Suspense fallback»؛ assertions `createBrowserRouter`، `path` (۱۱۷۳–۱۱۸۹)؛ سپس `_select_tests(...)` (۱۱۹۰).

### `_select_tests(bp, profile, notes, earlier) -> list[dict]` (۱۱۹۴–۱۲۵۸)
docstring (۱۱۹۶–۱۲۰۸): «یک ماژول pytest per backend route module + smoke test. در release نوشته می‌شود چون تست تنها instructionی است که موضوعش درخت تمام‌شده است…». smoke جداگانه و «deliberately dull»: «`create_app()` چیزی برگرداند و app route داشته باشد — تنها assertionای که روی هر درختی که build آخر فرستاد بلند فریاد می‌کشید، جایی که package قبل از دیدن Flask `NameError` می‌داد». گام‌ها: `modules` از `ram:route.*`های earlier؛ خالی → gap و `[]` (۱۲۱۰–۱۲۱۶)؛ draft smoke: file `tests/test_smoke.py`، must_include «fixture برگردانندهٔ create_app() در testing mode»، «assert حداقل یک url rule»، «هیچ assertion دربارهٔ endpoint مشخص کسب‌وکاری» (۱۲۲۰–۱۲۳۳)؛ برای هر ماژول با endpointدار: draft `EMIT_TEST` — «یک test per endpoint با Flask test client واقعی»؛ must_include: «مسیر و متد دقیق هر endpoint»، «status codeی که contract می‌گوید»، «یک test برای حالت unauthenticated برای هر endpointی که auth level دارد»، «بدون دسترسی شبکه و بدون sleep» (۱۲۳۵–۱۲۵۷).

### `_add_gates(drafts) -> list[dict]` (۱۲۷۰–۱۳۲۴)
docstring (۱۲۷۱–۱۲۷۸): «برای هر concernِ section یک VERIFY، بعد یک CHECKPOINT. چک‌پوینت یک فکت می‌نویسد — اینکه section قبول شد — و هر instruction بخش بعد آن را می‌خواند؛ این چیزی است که مرز section را در گراف وابستگی واقعاً barrier می‌کند نه یک قرارداد که scheduler مورد اعتماد باشد». گام‌ها: `produced` = memoryها per section (۱۲۷۹–۱۲۸۱)؛ `active` = sectionهایی با محتوا به ترتیب `isa.SECTIONS` (۱۲۸۳)؛ برای هر section: VERIFY per check با memory `ram:verified.{check}` و `test_kind="wiring"` و assertions شامل متن check از `isa.CHECKS` (۱۲۹۰–۱۳۰۱)؛ CHECKPOINT با memory `ram:checkpoint.{section}` و goal «توقف تا حل همهٔ taskهای بخش؛ هیچ‌چیز بعد از این زودتر شروع نمی‌شود»، `test_kind="manual"` (۱۳۰۳–۱۳۱۲)؛ سپس «سیم‌کشی barrierها»: هر draft می‌خواند `ram:checkpoint.{بخش قبلی}` (۱۳۱۷–۱۳۲۳).

### `_prune_reads(drafts, notes) -> None` (۱۳۲۷–۱۳۵۶)
docstring (۱۳۲۸–۱۳۳۵): «خواندن فکت‌هایی را که هیچ‌چیز تأمین نمی‌کند بیندازد و بگوید. هر چنین readی سوراخ واقعی طرح است — entity بی‌جدول، handlerی که کلاس ناموجود را می‌نامد — و پاسخ صادقانه ثبت سوراخ و ادامه است، نه رد کل کامپایل». گام‌ها: `written` = اتحاد writes+memory همه (۱۳۳۷)؛ برای هر draft، `missing` = readهای `ram:` بیرون written؛ حذف و `notes.gap` per address (۱۳۳۸–۱۳۴۶)؛ و ضمیمهٔ نوت به goal (۱۳۵۲–۱۳۵۶ — کامنت ۱۳۴۷–۱۳۵۱: «به مدل بگو از ماژول گمشده import نکند؛ باقی گذاشتن read یعنی instructionی که برای همیشه منتظر کالی است که هرگز زده نمی‌شود و مدل مسیر import را حدس می‌زند و اشتباه می‌زند»).

### `_writers(drafts) -> dict[str, int]` (۱۳۶۴–۱۳۷۳)
نقشهٔ address→index نویسنده؛ نوشتنِ دوبارهٔ یک address → `CompileError("...is written by both X and Y")`.

### `_edges(drafts, writers) -> dict[int, set[int]]` (۱۳۷۶–۱۳۸۹)
docstring: «From each instruction to the instructions that must precede it». برای هر read: اگر `rom:` یا `PRELOADED` → رد؛ منبع در writers نبود → `CompileError(f"{label} reads {address}, which nothing writes")`؛ خود ≠ index → edge.

### `_components(needs) -> list[list[int]]` (۱۳۹۲–۱۴۴۵)
docstring (۱۳۹۴–۱۳۹۸): «Tarjan's strongly connected components, iteratively. Iterative چون زنجیرهٔ عمیق مدل‌ها recursion limit را می‌ترکاند و تمام‌شدن stack وسط کامپایل راه بدی برای فهمیدن اینکه طرح چهل کلاس دارد است». پیاده‌سازی: index_of/low/on_stack/stack/result/counter؛ ریشه‌ها sorted؛ حلقهٔ work با iteratorهای sorted؛ pop و min low؛ تشکیل SCC وقتی `low[node]==index_of[node]` با pop از stack تا خود node؛ هر group `sorted` (۱۴۰۰–۱۴۴۵).

### `_break_cycles(drafts, needs, writers, notes) -> None` (۱۴۴۸–۱۴۹۴)
docstring (۱۴۵۰–۱۴۶۷): «هر چرخه را به forward declaration تبدیل کن. دو service که همدیگر را صدا می‌زنند نمی‌توانند هر دو دومی باشند… یک عضو entry point انتخاب، readهایی که برمی‌گردانندش به چرخه حذف و آن آدرس‌ها به promptش می‌روند به‌عنوان «این هست، فرضش کن، ننویس». جایگزین — خواستن هر دو فایل از یک کال — دقیقاً همان پاسخ بزرگ‌تر از ظرفیت است که کل این طراحی برای اجتناب از آن است. فقط entry point read می‌دهد؛ بقیهٔ edgeهای درون کامپوننت می‌مانند… هر pass حداقل یک edge حذف می‌کند، پس تمام می‌شود». گام‌ها: تا `len(drafts)+1` بار (۱۴۶۹): SCCهای >۱ عضو؛ برای هر: مرتب‌سازی اعضا بر (section, label)، entry = اول؛ `cut` = readهای entry که نویسنده‌شان درون group و ≠ entry (۱۴۷۸–۱۴۷۹)؛ cut خالی → `CompileError("a cycle exists that no read explains, which is a compiler bug: ...")` (۱۴۸۱–۱۴۸۳)؛ حذف cut از reads، افزودن به `_forward`، حذف از `needs[entry]`، ثبت در `notes.cycles` با `resolution` (۱۴۸۴–۱۴۹۳)؛ اگر حلقه تمام شد و هنوز چرخه: `CompileError("the dependency graph could not be made acyclic")` (۱۴۹۴).

### `_schedule(drafts, needs) -> list[int]` (۱۴۹۷–۱۵۳۵)
docstring (۱۴۹۹–۱۵۰۳): «Knuth's Algorithm T با tie-break قطعی. همان tie-break است که دو کامپایل را یکسان می‌کند؛ مرتب‌سازی روی (section,label) به‌جای ترتیب کشف یعنی schedule ویژگی blueprint است نه ترتیب iterate دیکشنری». گام‌ها: `order` بر isa.SECTIONS؛ `remaining`/`unblocks` (۱۵۰۵–۱۵۱۰)؛ `rank(index)`: `(section order، tail، label، index)` با `tail={"CHECKPOINT":2,"VERIFY":1}` (کامنت ۱۵۱۴: «checkpoints آخر section؛ verifyها درست قبل از آنها») (۱۵۱۲–۱۵۱۶)؛ حلقهٔ Kahn با ready مرتب (۱۵۱۸–۱۵۲۹)؛ ناتمام → `CompileError("the dependency graph still has a cycle after breaking: ...")` با ۶ label اول (۱۵۳۱–۱۵۳۴).

### `_split(draft) -> list[dict]` (۱۵۸۳–۱۶۳۳)
docstring (۱۵۸۴–۱۵۹۱): «یک زنجیرهٔ EMIT/EXTEND وقتی یک پاسخ خیلی طولانی می‌شود. مدل رایگانی که ۴۰۰۰-توکن بخواهد ۲۰۰۰ توکن و یک تابع نیمه‌کاره می‌دهد. split ارزان‌تر از کشف این است: کال اول چیزِ کامل‌اما-جزئی می‌دهد و هر EXTEND یک بخش نام‌دار را تمام می‌کند. memory روی آخرین قطعه سوار است چون تا آن موقع فایل واقعی است ولی فکتی که برقرار می‌کند هنوز نه». گام‌ها: `estimate` محاسبه و در draft ثبت (۱۵۹۳–۱۵۹۴)؛ انتخاب plan key — برای `EMIT_ADMIN_PAGE` بدون operands.entity → کلید `"EMIT_ADMIN_PAGE/plain"` (کامنت ۱۵۹۵–۱۵۹۸: «فقط اولی list و فرم دارد که بینشان برش بخورد») (۱۵۹۹–۱۶۰۱)؛ بدون plan یا estimate ≤ `isa.SPLIT_THRESHOLD` → `[draft]` (۱۶۰۲–۱۶۰۴)؛ `parts = min(MAX_PARTS, len(plan), ceil(estimate/threshold))`؛ `<2` → تک‌قطعه (۱۶۰۶–۱۶۰۸)؛ ساخت chain با deep-copy via json (۱۶۱۲)، operands `part/parts`، `est_tokens` تقسیم‌شده، goal ضمیمهٔ plan[number]، `memory=[]`؛ قطعهٔ ۱۰ label `.part1`، بقیه op=`EXTEND`، label `.partN`، forbid اضافه «هیچ‌چیزِ تولیدشدهٔ کال قبلی را بازنویسی/جابه‌جا/reformat نکن»، `_continues` (۱۶۱۰–۱۶۲۷)؛ `chain[-1]["memory"] = draft["memory"]` (۱۶۳۲).

### `_finish(drafts) -> list[dict]` (۱۶۴۱–۱۶۸۹)
docstring: «Assign addresses, derive dependencies, and drop the scratch fields». گام‌ها: `address_of_label` (۱۶۴۳)؛ `writer_of` با setdefault (اولین نویسنده) (۱۶۴۴–۱۶۴۷)؛ برای هر draft: `writes = writes ∪ memory` مرتب (۱۶۵۱)؛ `depends` = نویسندهٔ هر read غیر rom/PRELOADED، ≠ خود (۱۶۵۲–۱۶۵۸)؛ اگر `_continues` → operand `continues = addr والد` + dependency (۱۶۶۱–۱۶۶۴)؛ plan با `sections = _sections_for` و `forward_declared` اگر هست (کامنت ۱۶۶۹–۱۶۷۲: «فقط آدرس‌ها؛ تبدیل به دستور کارِ مدل کارِ assembler است و جدول symbol دارد که بگوید `Post in backend/models/post.py` به‌جای `ram:model.Post` که هیچ فایل ساخته‌شده‌ای نمی‌تواند import کند»)؛ instruction نهایی با کلیدهای `addr/op/label/section/operands/reads/writes/depends_on/prompt_plan/test/est_tokens/status="pending"` (۱۶۷۵–۱۶۸۸).

### `compile_blueprint(bp, *, profile_name=profiles.DEFAULT, strict=True, depth="standard", blueprint_path=None) -> dict` (۱۶۹۲–۱۸۲۹)
docstring (۱۶۹۵–۱۷۱۲): «A blueprint, as an ordered program»؛ `strict` پیش‌فرض درست است چون «handler آویزان یا type ناشناخته به promptی تبدیل می‌شود که از مدل می‌خواهد چیزی را import کند که هیچ‌وقت نوشته نمی‌شود و شکست ۳۰ کال بعد، به‌جای اینجا، ظاهر می‌شود»؛ `depth`: standard همهٔ ۶ section؛ quick فقط bootstrap+data+backend — «no package.json، toolchain اصلاً npm را skip می‌کند و publish no-op می‌شود؛ برنامه تقریباً نصف؛ API usable در چند دقیقه به‌جای یک ساعت؛ سایت خروجی فقط API را سرو می‌کند (بدون React، بدون admin)». گام‌ها: (۱) `profiles.get` + `validate(bp)`؛ strict و `error_count` → `CompileError` با ۳ detail اول غیر-warning (۱۷۱۳–۱۷۲۰). (۲) `build_symbols` (۱۷۲۲). (۳) `Notes` + selects: bootstrap، data، backend همیشه (۱۷۲۵–۱۷۲۷)؛ standard → frontend+admin+release (۱۷۲۸–۱۷۳۱)؛ `demo` → فیلترِ حذف نوشتن فایل‌های REACT (`frontend/package.json`، `index.html`، `vite.config.js`، `src/main.jsx` — کامنت ۱۷۳۶–۱۷۳۷: «tokenهای فریز و UI contract نگه داشته می‌شوند چون اعتبارسنجی UI هر صفحه را به خواندنشان ملزم می‌کند») + `_select_demo_page` + `_select_tests` (۱۷۳۲–۱۷۴۵)؛ غیر آن دو (یعنی quick) → فیلترِ حذف هر draftی که چیزی با `fs:frontend/` می‌نویسد (کامنت ۱۷۴۷–۱۷۵۰: «bootstrap فایل‌های فرانت را هم حذف کن تا toolchain چیزی برای install نداشته باشد — اصلاً npm نباشد») + `_select_tests` (کامنت ۱۷۵۴–۱۷۵۶: «تست‌های backend نگه داشته می‌شوند: ارزان‌ترین راه اثبات کارکرد API و اولین چیزی که حلقهٔ repair toolchain رویش عمل می‌کند») (۱۷۴۶–۱۷۵۷). (۴) `_add_gates`، `_prune_reads` (۱۷۵۸–۱۷۵۹). (۵) `_writers`، `_edges`، `_break_cycles`، `_schedule` (۱۷۶۱–۱۷۶۴). (۶) split و `_finish` (۱۷۶۶–۱۷۶۹). (۷) mismatch اعلان‌شدهٔ stack → `notes.override` با پیام «the target profile decides the stack, not the proposal» (کامنت ۱۷۷۱–۱۷۷۲: «استکی که blueprint خواسته استکی نیست که ساخته می‌شود؛ همین‌جا بگو، نه به reader بسپار خودش بفهمد») (۱۷۷۳–۱۷۷۹). (۸) `isa.validate_program`؛ `files` = pathهای fs منحصربه‌فرد (کامنت ۱۷۸۳–۱۷۸۴: «مسیرهای متمایز نه instructionها: یک فایل split شده با سه کال نوشته می‌شود و شمردن سه‌بارش پروژه را بزرگ‌نمایی می‌کند») (۱۷۸۱–۱۷۸۵). (۹) پر کردن `program` از blank: source (blueprint_path/project_name/compiler_version/**depth**)، target=`profile.describe()`، overrides/gaps/cycles/synthesized/symbols/instructions/todo (per active section+check با status open و findings [])، stats (instructions/files/checks/est_tokens)، validation (status ok/failed، issues تا cap، issue_count، truncated) (۱۷۸۷–۱۸۱۹). (۱۰) اگر problems: `CompileError("the compiler produced N illegal instructions, which is a compiler bug: ...")` با attribute `error.program = program` (کامنت ۱۸۲۱–۱۸۲۳: «برنامهٔ کامل روی error سوار می‌شود تا caller ذخیره‌اش کند و block validation را — شامل لیست truncated — بخواند، به‌جای اینکه از ۲۰۰ مشکلِ ۳۴۱تایی باخبر شود») (۱۸۲۰–۱۸۲۸). خروجی: dict برنامه.

### `compile_file(blueprint_path, out_path, *, profile_name=profiles.DEFAULT, strict=True) -> dict` (۱۸۳۲–۱۸۴۴)
کامنت ۱۸۳۵–۱۸۳۷: «load_blueprint وقتی path نبود به قالب خالی fallback می‌کند که برای build قابل-resume درست و اینجا غلط است: برای طراحی خالی برنامه می‌کامپایلد و موفقیت گزارش می‌داد» — پس خودش `os.path.isfile` چک و `CompileError("no blueprint at ...")` می‌دهد؛ سپس `compile_blueprint(load_blueprint(...))` و `save_program` و برگرداندن program.

### `disassemble(program, verbose=False) -> list[str]` (۱۸۵۲–۱۸۷۲)
docstring: «The program as a human reads it: one line per call, in order». گام‌ها: تغییر section → خط جداکنندهٔ `── SECTION ──` (۱۸۵۷–۱۸۶۰)؛ target = اولین write با `fs:` (۱۸۶۱)؛ `deps` = ۴ وابستهٔ اول + `+N` اگر بیشتر (۱۸۶۲–۱۸۶۴)؛ سطر `addr op target/label`؛ verbose → goal/reads/after کامل، وگرنه فقط `after deps`.

### `program_report(program) -> dict` (۱۸۷۵–۱۸۹۶)
گام‌ها: شمارش per-section و per-op با `dict.get` (۱۸۷۷–۱۸۸۱)؛ برگرداندن گزارش: project/profile/instructions/files/checks/est_tokens/sections/opcodes/overrides/gaps/cycles/synthesized (طول‌ها)/status از validation (۱۸۸۲–۱۸۹۶).

## ۶) پوشش ترتیبی فایل

| خطوط | چه چیزی هست | چرا لازم است |
|---|---|---|
| ۱–۴۸ | docstring ماژول | قرارداد purity، پایپ‌لاین ۸ مرحله‌ای، دو سیاست سخت (admin coverage، visual integrity) |
| ۵۰–۶۱ | imports | stdlib + isa/paths/profiles/blueprint_engine/lib |
| ۶۳–۶۷ | مسیرها + نسخه | BLANK_PATH/WORKBENCH (مرده)/COMPILER_VERSION |
| ۶۹–۷۹ | `_SEGMENT_ORDER`/`MAX_PARTS`/`_ISSUE_CAP` | ترتیب prompt، سقف split، سقف issues |
| ۸۲–۸۳ | `CompileError` | خطای دامنهٔ کامپایلر |
| ۸۶–۱۰۶ | Storage | blank/load/save program |
| ۱۰۹–۱۷۶ | Symbol table | `_TOKEN_BAD`/`_token`/`_pointer`/`build_symbols` |
| ۱۷۹–۲۲۹ | Blueprint accessors | ۹ helper خواندن blueprint |
| ۲۳۲–۲۶۳ | `_fk_order` | ترتیب جداول برای migration شماره‌دار |
| ۲۶۶–۲۶۸ | سربرگ Drafting | جداکنندهٔ بخش |
| ۲۷۰–۳۴۴ | `_ALWAYS_FORBID`/`_draft`/`_sections_for`/`_estimate` | ساخت instruction خام، sections prompt، تخمین توکن |
| ۳۴۷–۳۶۴ | `_ITEM_COST` | هزینهٔ مارجینال per opcode |
| ۳۶۷–۳۹۲ | Selection سربرگ + `Notes` | کلاس یادداشت‌های کامپایلر |
| ۳۹۵–۴۱۱ | `_select_bootstrap` | فایل‌های bootstrap + const writes |
| ۴۱۴–۵۲۸ | `_select_data` | schema/migration/models/seed |
| ۵۳۱–۷۷۰ | handler/calls/`_select_backend` | middleware/enums/classes/routes/registry |
| ۷۷۳–۸۶۰ | `_entity_types`/`_endpoint_index`/`_screen_endpoints`/`_is_admin`/`_component_names` | ابزارهای اتصال backend-صفحه |
| ۸۶۳–۹۶۶ | `_select_frontend` | api client/component/page |
| ۹۶۹–۱۰۱۰ | `_select_demo_page` | حالت depth=demo |
| ۱۰۱۳–۱۱۵۷ | `_select_admin` | shell + CRUD entity + صفحات ادعا‌نشده |
| ۱۱۶۰–۱۲۵۸ | `_select_release`/`_select_tests` | router + تست‌ها |
| ۱۲۶۱–۱۳۲۴ | `_SECTION_CHECKS`/`_add_gates` | VERIFY/CHECKPOINT و barrierها |
| ۱۳۲۷–۱۳۵۶ | `_prune_reads` | حذف readهای بی‌تأمین + نوت به مدل |
| ۱۳۵۹–۱۴۴۵ | `_writers`/`_edges`/`_components` | گراف و Tarjan iterative |
| ۱۴۴۸–۱۴۹۴ | `_break_cycles` | forward declaration |
| ۱۴۹۷–۱۵۳۵ | `_schedule` | Algorithm T قطعی |
| ۱۵۳۸–۱۶۳۳ | `_SPLIT_PLANS`/`_split` | EMIT/EXTEND chain |
| ۱۶۳۶–۱۶۸۹ | `_finish` | آدرس/depends/prompt نهایی |
| ۱۶۹۲–۱۸۲۹ | `compile_blueprint` | نقطهٔ ورود اصلی + depthها + برنامهٔ نهایی |
| ۱۸۳۲–۱۸۴۴ | `compile_file` | ورود فایل‌محور با گارد blueprint ناموجود |
| ۱۸۴۷–۱۸۷۲ | `disassemble` | نمای خوانا برای انسان |
| ۱۸۷۵–۱۸۹۶ | `program_report` | آمار خلاصهٔ برنامه |

پوشش: خط ۱ تا ۱۸۹۶ کامل — هیچ بازه‌ای حذف نشده است.

## ۷) بازبینی سخت‌گیرانه

- **خطوط ۶۳ و ۶۵ — کد مرده:** `SCRIPT_DIR` و `WORKBENCH` تعریف می‌شوند و هیچ‌جا (نه در این فایل، نه در کل src) مصرف نمی‌شوند؛ Grep تأیید کرد فقط نسخه‌های homonym در proposal_runner.py:50 و lib.py:36 به‌کار می‌روند. حذف بی‌خطر است؛ تا آن موقع خواننده را به مصرفی ناموجود گول می‌زنند.
- **خط ۱۳۸۱ و ۱۶۵۴ — استثنای rom/PRELOADED:** readهای `fs:` و `ram:` بدون نویسنده در `_edges` → CompileError؛ ولی بین `_prune_reads` (که فقط `ram:` گمشده را می‌برد) و `_edges`، هیچ حفاظی برای readهای `fs:` گمشده نیست. اگر selectی read `fs:x` بدهد که هیچ draft نمی‌نویسد، کامپایل با CompileError می‌میرد به‌جای prune/gap — ناسازگاری سیاست «ثبت سوراخ و ادامه» در `_prune_reads`. (فعلن هیچ select چنین readی نمی‌دهد، پس بالفعل نیست.)
- **خط ۱۶۱۲ — deep-copy با JSON:** `json.loads(json.dumps(draft))` برای copy؛ اگر روزی داخل draft مقدار غیر-JSON-serializable باشد (مثلاً tuple در forbid — در `_draft` با `list()` تبدیل شده، سالم)، می‌شکند یا تبدیل نامرئی رخ می‌دهد (tuple→list). فعلاً سالم؛ ریسک انتزاعی.
- **خطوط ۱۲۸۳ و ۱۵۰۵ — وابستگی به ترتیب `isa.SECTIONS`:** هر دو گروه‌بندی/زمان‌بندی روی ترتیب این tuple بنا شده‌اند؛ تغییر SECTIONS در isa بدون توجه به اینجا، گیت‌ها را بی‌ترتیب می‌کند.
- **خط ۱۰۶۵ — تطبیق entity با substring:** `class_id.lower() in "...handler path id...".lower()` می‌تواند false positive بدهد (entity `tag` با handler `manage` تطبیق دارد؟ — نه، `tag` در `manage` نیست؛ ولی entity `user` با endpoint `/admin/users` تطبیق دارد). دقت coverage ادمین وابسته به نام‌گذاری است؛ هزینهٔ خطا فقط وابستگی‌های اضافی است نه صحت.
- **خط ۹۰۸ — تشخیص subject با `in`:** `e.lower() in name.lower()` — همان substring مشکل: entity `post` با کامپوننت `PostCard` تطبیق دارد (مطلوب) ولی entity `cat` با `CategoryCard` هم تطبیق دارد (نامطلوب، read اضافه). بی‌خطر ولی نویز.
- **خط ۱۴۹۴ — CompileError دوم `_break_cycles`:** اگر while تمام شود بدون return، پیام کلی می‌دهد؛ در عمل حلقهٔ داخلی یا return می‌کند یا CompileError برده (۱۴۸۱)؛ رسیدن به ۱۴۹۴ فقط وقتی چرخه‌ای هست که cut آن خالی بود — که خودش قبلاً error می‌دهد؛ پس ۱۴۹۴ عملاً unreachable — کد دفاعی مرده-نما (غلط‌گیر خواننده).
- **خط ۱۷۸۱ — validate پس از ساخت آمار:** آمار قبل از validate محاسبه می‌شود ولی مشکلی ندارد چون برنامه فقط بعد از ok برگردانده می‌شود؛ روی خطا، caller از `error.program` استفاده می‌کند — طراحی درست.
- **پیش‌فرض strict=True در دو امضا:** `compile_blueprint` strict دارد ولی `compile_file` آن را فقط پاس می‌دهد؛ session همیشه strict — مسیر non-strict فقط برای تست‌ها؛ در مستندات داخلی ذکر نشده.
- **TODO/FIXME:** یافت نشد.

## ۸) اتصال‌ها

- **چه چیزی آن را import/فراخوانی می‌کند (Grep):** `src/lazarus/engine/compiler_runner.py` (CLI)، `src/lazarus/modules/session.py` (اجرای مرحلهٔ compile)، `src/lazarus/engine/blueprint_runner.py`/`engine/quickbuild` (مسیرهای demo/quick)، `src/lazarus/modules/toolchain.py`/`projects.py` (خواندن program.json — نه import مستقیم)، `tests/test_compiler.py`، `tests/test_fastmode_fc.py` (مرتبط با depth quick)، `tests/test_session*`. مصرف‌کنندهٔ خروجی: `modules/executor.py` (اجرای instruction به instruction) و `engine/assembler.py` (prompt per instruction، مصرف `symbols` و `forward_declared`).
- **این فایل چه چیزی را فراخوانی می‌کند:** `isa` (OPCODES/SECTIONS/CHECKS/PRELOADED/SPLIT_THRESHOLD/validate_program)، `paths` (template/artifact)، `profiles` (get/DEFAULT و API گستردهٔ پروفایل)، `blueprint_engine.load_blueprint/validate`، `lib.atomic_write`؛ و در نهایت فایل‌ها: `engine/json/program_blank.json`.

## بسته‌شدن CMP-UI-001 (PR #54)

هر دو لیست `frozen` (نواحی component/page و admin) به `["const:tokens", "const:ui_contract", "const:ui_primitives"]` گسترش یافتند — هر draft ساختن screen اکنون وابستگی به منیفست پکیج primitiveها را همان‌جا اعلام می‌کند که توکن‌ها و قرارداد را اعلام می‌کرد. `EMIT_UI_CONTRACT` نویسندهٔ `const:ui_primitives` است (پروفایل، `writes_const`).

## بسته‌شدن CMP-INP-006 (PR #65)

`_structural_gate` پیش از validate (خود validator هم روی شکل بد crash می‌کند) در `compile_blueprint`: همهٔ کانتینرهایی که کامپایلر پیمایش می‌کند با JSON Pointer گزیده می‌شوند (`/enums/0 must be an object, got str`) و هر نافرمی → `CompileError` — همان چیزی که runner نمایش می‌دهد نه traceback داخلی. lenient خطای validation را می‌بخشد، شکل شکسته را هرگز. پروب‌ها: `tests/test_cmp_inp_006.py` (۹ پروب).
