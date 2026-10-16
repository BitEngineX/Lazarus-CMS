# مستند کامل فایل `src/lazarus/engine/assembler.py`

> تولیدشده در بازبینی عمیق ۴-عاملی LAZARUS · commit 00c699e · tag v5.13.3 · 2026-10-16

## ۱) شناسنامه

| ویژگی | مقدار |
|---|---|
| مسیر نسبی | `src/lazarus/engine/assembler.py` |
| تعداد خطوط واقعی | ۱۱۸۶ خط (`wc -l`؛ ۵۲٬۸۴۳ بایت؛ فایل با newline خاتمه می‌یابد) |
| نوع فایل | Python 3 (`from __future__ import annotations`) — ماژول خالص و **بدون IO** |
| جایگاه در پکیج | `lazarus.engine` — سومین ایستگاه پس از `blueprint_engine` و `compiler_engine`، هم‌تراز با `isa` و `profiles` |
| نقش یک‌خطی | «اسمبلر»: یک دستورِ کامپایل‌شده (instruction) را به دقیقاً یک پرامپتِ قابل‌ارسال به API رندر می‌کند — آخرین گامِ قطعی (deterministic) پیش از سیم |

نام‌گذاری از دنیای کامپایلرهاست: `blueprint` → «ROM» (مشخصات ازپیش‌نوشته)، فایل‌های تولیدنشده → «RAM» (اعلامیه‌های declaration)، ثابت‌های پروفایل → «CONST». خود ماژول در docstring بلندش (خط ۱–۳۶) دو خاصیت را دلیل وجودی جداسازی این مرحله می‌داند: **آفلاین بودن** («assembling calls nothing» — همان دستور همیشه همان نویسه‌ها را می‌سازد) و **اعلام به‌جای تعریف** (ارجاع به امضای `PostRepository.list_published` بدون دیدن بدنه، به سبک کتاب Levine, *Linkers and Loaders*).

## ۲) جایگاه در معماری

این فایل آخرین حلقهٔ قطعی زنجیرهٔ chat → Proposal → Blueprint → ISA/کامپایل → **ASM** → executor → وب‌سایت است: پس از آن‌که `compiler_engine` طراحی را به «برنامه‌ای» از instructionها کامپایل کرد، اسمبلر هر instruction را با blueprint و symbol table به یک `Prompt` دو-نیمه‌ای (system/user) تبدیل می‌کند. صدا زدن آن سه کانال دارد: (۱) `modules/executor.py:49` که `assemble` را در `_prompt_for` (خط ۵۵۲–۵۵۴) با `artifacts` زنده صدا می‌زند و پرامپت را روی سیم می‌فرستد، (۲) `engine/compiler_runner.py:175/200` که در حالت dry-run (`render_prompt` / `render_all`) همان رندر را فقط برای چاپ و دیف می‌کند، و (۳) `engine/test_runner.py:947` (selftest داخلی `test_assembler_offline`) که کل برنامه را آفلاین رندر و ادعاها را می‌سنجد. مالکیت آن: **قرارداد prop کامپوننت‌ها** — تنها چیزی که اسمبلر «تصمیم می‌گیرد» به‌جای «خواندن»، چون blueprint آن را حمل نمی‌کند؛ این قرارداد با یک تابع (`_component_contract`) مشتق می‌شود تا پرامپتِ خود کامپوننت و همهٔ مصرف‌کنندگانش نویسه‌به‌نویسه یکسان باشد و صفحه و کامپوننت نتوانند دربارهٔ props اختلاف نظر پیدا کنند. هیچ فایلی نمی‌نویسد، هیچ کالی نمی‌زند، هیچ حالتی نگه نمی‌دارد — تمام توابع خالص‌اند و ورودی/خروجی آن‌ها dict و str است.

## ۳) وابستگی‌ها

| واردشده | از کجا | دقیقاً برای چه |
|---|---|---|
| `from __future__ import annotations` | stdlib | فعال‌سازی ارزیابی تنبل annotationها (سینتکس `dict \| None` روی پایتون‌های قدیمی‌تر) |
| `json` | stdlib | (خط ۱۹۲) رندر مقدار پیش‌فرض آرگومان‌ها در `_signature`؛ (خط ۲۲۰) fallback نمایش آبجکت ناشناخته در `_phrase`؛ (خط ۵۲۶–۵۳۰) رندر JSON نودهای architecture و نودهای ناشناخته در `_render_rom` |
| `re` | stdlib | کامپایل `_LIST` و `_OPTIONAL` (خط ۱۵۲–۱۵۵) برای تشخیص انواع کانتینری مثل `list<Post>` و `optional<X>` |
| `NamedTuple` از `typing` | stdlib | تعریف کلاس دادهٔ `Prompt` (خط ۵۲–۷۵) |
| `from . import isa` | `lazarus.engine.isa` | (خط ۷۱۹ و ۸۵۹) `isa.describe(op)` — جملهٔ یک‌خطی دربارهٔ opcode، برای اعلامیهٔ fallback دستورهایی که رندر اختصاصی ندارند (مثل `EMIT_UTIL` بدون نود و هر op ناشناختهٔ انتهای `_declaration`) |
| `from . import profiles` | `lazarus.engine.profiles` | (خط ۱۰۰۰–۱۰۰۱ و ۱۱۷۶–۱۱۷۷) `profiles.get(...)` و `profiles.DEFAULT` برای انتخاب پروفایل هدف؛ پروفایل از طریق `profile.RULES` (خط ۱۰۲۷)، `profile.remap_sql` (خط ۳۷۱)، `profile.slug` (خط ۷۶۷) و `profile.API_PREFIX` (خط ۸۱۸) مصرف می‌شود |

**توجه:** هیچ import داخل تابعی در این فایل وجود ندارد و هیچ وابستگی خارجی (سوم‌شخص) ندارد. پروفایلِ مصرفی یک *ماژول* است نه نمونهٔ کلاس: هم `profiles/flask_react_sqlite.py` (با `API_PREFIX="/api"` در :36، `slug` در :59، `remap_sql` در :198 که `Remap(original, mapped, reason)` با property `changed` برمی‌گرداند، و `RULES` در :250 با ۲۱ کلید) و هم `profiles/quick.py` که همه‌چیز جز `NAME`/`NO_VENV`/`describe` را از پایه re-export می‌کند — یعنی اسمبلر در هر دو مود دقیقاً یک قرارداد می‌بیند.

## ۴) ثابت‌ها و متغیرهای سطح ماژول

| نام | نوع | مقدار/پیش‌فرض | نقش و اثر |
|---|---|---|---|
| `_MISSING` | `object` (sentinel) | `object()` — خط ۸۲ | سنتینل یکتا برای «آدرس حل نشد» در `_pointer`/`_rom`/`_render_ram`/`_declaration`؛ عمداً از `None` جدا است تا نودِ موجود ولی `None` با «غایب» اشتباه نشود |
| `_PY_TYPES` | `dict[str, str]` | ۲۷ کلید — خط ۱۲۸–۱۳۸ | نگاشت نوعِ انتزاعی blueprint به پایتون. کلیدها: `string/str/text/uuid→str`، `int/integer/number/long→int`، `float/double/decimal→float`، `bool/boolean→bool`، `datetime/date/time/timestamp→str` (عمداً: SQLite ستون DateTime ندارد — کامنت :۱۲۳–۱۲۷)، `json/object/dict/map→dict`، `void/null/none→None`، `bytes/binary→bytes`، `any→object` |
| `_JS_TYPES` | `dict[str, str]` | ۲۵ کلید — خط ۱۴۰–۱۵۰ | همان نگاشت به TypeScript/JS: `…→string`، `…→number`، `…→boolean`، `…→object`، `void→void`، `null/none→null`، `any→any` (بدون `bytes/binary` — عمدی؛ JS معادل باینری ندارد) |
| `_LIST` | `re.Pattern` (با `re.I`) | `^(?:list\|array\|sequence\|set)\s*(?:<\|\[)\s*(.+?)\s*(?:>\|\])$` — خط ۱۵۲–۱۵۳ | تشخیص انواع لیستی و گرفتن نوع درونی برای بازگشت بازگشتی در `_type` |
| `_OPTIONAL` | `re.Pattern` (با `re.I`) | `^(?:optional\|nullable\|maybe)\s*(?:<\|\[)\s*(.+?)\s*(?:>\|\])$` — خط ۱۵۴–۱۵۵ | تشخیص انواع نال‌پذیر؛ اولویتش در `_type` بالاتر از `_LIST` است |
| `_IRREGULAR` | `dict[str, str]` | ۶ جفت — خط ۲۲۴–۲۲۵: `person→people`، `child→children`، `man→men`، `woman→women`، `datum→data`، `index→indices` | جمع‌های نامنظم برای `_plural`؛ نتیجه مستقیماً نام prop در کد React می‌شود |
| `_ORDERING_ONLY` | `tuple[str, ...]` | `("checkpoint", "verified")` — خط ۶۸۶ | انواع آدرس `ram:` که فقط برای ترتیبِ زمان‌بندی‌اند؛ `_render_ram` برایشان `""` برمی‌گرداند تا پرامپت هدرِ خالی نگیرد |
| `_ROLES` | `dict[str, str]` | ۶ کلید — خط ۹۲۰–۹۲۹: `bootstrap→"a senior engineer setting up a new Flask and React repository"`، `data→"a senior backend engineer who writes SQLAlchemy and SQLite schemas"`، `backend→"a senior Flask engineer"`، `frontend→"a senior React engineer"`، `admin→"a senior React engineer building an admin panel"`، `release→"a senior engineer wiring a Flask and React project together"` | نقشِ system-prompt بر اساس `instruction["section"]`؛ کلید ناشناخته → پیش‌فرض `"a senior software engineer"` در `_system` (:۹۴۸) |
| `_OUTPUT_RULE` | `str` (ثابت متن) | خط ۹۳۱–۹۳۵ | دیسیپلین خروجی نویسنده: «فقط محتوای کامل همان یک فایل، بدون توضیح، بدون fence، بدون "بقیه تغییر نکرد"؛ خروجی verbatim روی دیسک نوشته می‌شود» |
| `_AUDIT_RULE` | `str` (ثابت متن) | خط ۹۴۰–۹۴۴ | دیسیپلین خروجی ممیز (VERIFY): «فایلی تولید نمی‌کنی؛ فقط یک JSON object، بدون نثر و fence؛ خروجی parse می‌شود» |

(هیچ متغیر جهانیِ تغییرپذیر وجود ندارد؛ کل ماژول stateless است.)

## ۵) کلاس‌ها و توابع

### ۵.۱ کلاس `AssemblyError(RuntimeError)` — خط ۴۸–۴۹

- **امضا:** `class AssemblyError(RuntimeError)` — docstring: «Raised when an instruction cannot be rendered into a prompt.»
- **ورودی/خروجی:** استثنای ساده؛ تنها نقطهٔ raise عمدی فایل `_render_rom` در خط ۵۰۶–۵۰۸ است.
- **منطق:** بدنه خالی (`"""docstring"""`). مصرف‌کننده‌ها: `test_runner.py:1079` (selftest انتظارش را دارد) — executor آن را نمی‌گیرد و باید به لایهٔ بالاتر برسد.
- **عوارض جانبی:** ندارد.

### ۵.۲ کلاس `Prompt(NamedTuple)` — خط ۵۲–۷۵

- **امضا:** `class Prompt(NamedTuple)` با ۷ فیلد.

| فیلد | نوع | معنا |
|---|---|---|
| `addr` | `int` | آدرس instruction در برنامه (کلید دیباگ و ترتیب) |
| `op` | `str` | opcode (مثل `EMIT_MODEL`، `VERIFY`، `EXTEND`) |
| `label` | `str` | برچسب خوانا برای گزارش dry-run |
| `target_file` | `str` | مسیر فایل مقصد از `writes` (پیشوند `fs:` حذف‌شده)؛ برای VERIFY رشتهٔ تهی |
| `system` | `str` | نیمهٔ system: نقش + دیسیپلین خروجی — برای همهٔ دستورهای یک سکشن یکسان است و cache می‌شود (docstring :۵۶–۵۹) |
| `user` | `str` | نیمهٔ user: بدنهٔ task/spec/context/rules |
| `est_tokens` | `int` | برآورد توکن خروجی از کامپایلر؛ اگر instruction نداشته باشد `0` (:۱۱۶۴) |

- **property `text` (خط ۶۹–۷۲):** `def text(self) -> str` — کل پرامپت به‌صورت `[system]\n…\n\n[user]\n…` برای خواندن/پیست دستی. خروجی: str. عوارض: ندارد.
- **`__len__(self) -> int` (خط ۷۴–۷۵):** طول `system + user` برحسب نویسه. **هشدار مستندشده:** این override قرارداد `namedtuple._replace` را می‌شکند؛ `executor.py:578–587` به همین دلیل به‌جای `_replace`، نمونه را دستی بازمی‌سازد.
- **raises:** ندارد.

### ۵.۳ توابع حل آدرس (Address resolution، خط ۷۸–۱۱۶)

#### `_pointer(doc: object, pointer: str) -> object` — خط ۸۵–۱۰۸
- **ورودی:** هر dict/list تودرتو + رشتهٔ pointer به سبک RFC 6901. **خروجی:** نود یا `_MISSING` (هرگز raise نمی‌کند — docstring: «a pointer that misses … is worth reporting as a broken prompt, not worth crashing»).
- **منطق گام‌به‌گام:**
  1. `node = doc`؛ pointer با `lstrip("/")` از اسلش‌های ابتدایی پاک و با `/` تکه می‌شود.
  2. تکهٔ خالی (`""`) نادیده گرفته می‌شود (خط ۹۵–۹۶).
  3. unescape هر تکه: `~1→/` سپس `~0→~` (خط ۹۷ — به همان ترتیبی که RFC 6901 می‌خواهد).
  4. اگر نود list است: تکه باید رقم خالص و `< len` باشد وگرنه `_MISSING`؛ وگرنه اندیس (خط ۹۸–۱۰۱).
  5. اگر dict است: کلید نبود → `_MISSING`؛ وگرنه فرود (خط ۱۰۲–۱۰۵).
  6. هر نوع دیگر (str/int/…) → `_MISSING` (خط ۱۰۶–۱۰۷).
- **عوارض:** ندارد؛ خالص.

#### `_rom(address: str, blueprint: dict, symbols: dict) -> object` — خط ۱۱۱–۱۱۶
- **منطق:** `pointer = symbols.get(address)`؛ اگر `None` → `_MISSING` (یعنی symbol table آدرس را نمی‌شناسد)؛ وگرنه `_pointer(blueprint, pointer)`.
- **نکتهٔ ظریف:** اگر نماد به pointer رشتهٔ تهی (`""`) نگاشت شده باشد، `None` نیست و `_pointer` کل blueprint را برمی‌گرداند — لبهٔ خطای نظری (بخش ۷).

### ۵.۴ توابع تایپ و امضا (خط ۱۱۹–۱۹۸)

#### `_type(raw: object, lang: str = "py") -> str` — خط ۱۵۸–۱۸۲
- **منطق گام‌به‌گام:**
  1. `text = str(raw or "").strip()`؛ خالی → `"object"` برای py و `"any"` برای بقیه (خط ۱۶۶–۱۶۸).
  2. انتخاب جدول: `_PY_TYPES` اگر `lang == "py"` وگرنه `_JS_TYPES` (خط ۱۷۰).
  3. اول `_OPTIONAL.match`: درونی بازگشتی رندر می‌شود؛ py → `"{inner} | None"`، js → `"{inner}?"` (خط ۱۷۲–۱۷۵).
  4. بعد `_LIST.match`: py → `list[{inner}]`، js → `{inner}[]` (خط ۱۷۷–۱۸۰).
  5. در نهایت `table.get(text.lower(), text)` — نوع ناشناخته **دست‌نخورده عبور می‌کند** چون تقریباً همیشه نام کلاسی در همان blueprint است (docstring :۱۶۰–۱۶۵).
- **raises:** ندارد (recursion روی تکهٔ درونیِ regex).

#### `_signature(method: dict, lang: str = "py") -> str` — خط ۱۸۵–۱۹۸
- **منطق گام‌به‌گام:**
  1. برای هر عضو `method["inputs"]` (یا `[]`): `name: type` رندر می‌شود؛ اگر `required` نباشد، ` = json.dumps(default, ensure_ascii=False)` اضافه می‌شود (خط ۱۸۸–۱۹۳).
  2. خروجی از `(method.get("output") or {}).get("type")` با `_type` (خط ۱۹۵–۱۹۶).
  3. پیشوند `"static "` اگر `is_static` (خط ۱۹۷).
  4. `f'{prefix}{method["name"]}({", ".join(parts)}) -> {returns}'` — دسترسی مستقیم به `method["name"]` (خط ۱۹۸).
- **raises:** `KeyError` اگر method بدون `name` یا input بدون `name` (در عمل ISA/blueprint validate مانع می‌شود).
- **نکته:** `json.dumps` مقدار پیش‌فرض را JSON می‌نویسد — `True→true`، `None→null` حتی در زبان py (بخش ۷).

### ۵.۵ کمک‌رندرکننده‌های کوچک (خط ۲۰۱–۲۹۱)

#### `_phrase(entry: object) -> str` — خط ۲۰۵–۲۲۱
- **منطق:** اگر entry dict باشد: `head` از اولین غیرتهیِ `type/name/error` و `tail` از اولین غیرتهیِ `when/description/reason`؛ اگر هر دو باشند `"{head} when {tail}"`، وگرنه هرکدام که هست؛ اگر همه تهی باشند `json.dumps(entry, ensure_ascii=False)` (خط ۲۱۴–۲۲۰). غیر-dict → `str(entry)` (خط ۲۲۱).
- **چرا:** docstring :۲۰۷–۲۱۳ — چاپ dict پایتونی، quote و آکولاد را وارد پرامپت می‌کند و مدل آن را در فایل کپی می‌کند.

#### `_plural(word: str) -> str` — خط ۲۲۸–۲۵۲
- **منطق به ترتیب:** (۱) `_IRREGULAR`؛ (۲) پایان `y` بدون پیشینِ `ay/ey/iy/oy/uy` → `…ies` (category→categories)؛ (۳) پایان `s/x/z/ch/sh` → `+es`؛ (۴) پایان `f` → `…ves` (shelf→shelves)؛ (۵) پایان `fe` → `…ves` (life→lives)؛ (۶) پیش‌فرض `+s`.
- **اهمیت:** docstring :۲۳۲–۲۴۱ — نتیجه نام واقعی prop در فایل React است و «همان حدسِ یکسان» همه‌جا اعمال می‌شود؛ صریحاً کوچک نگه داشته شده و موارد عجیب به کتاب inflection واگذار می‌شود. (حدس‌های غلط شناخته‌شده مثل `chief→chieves` عمداً پذیرفته شده‌اند.)
- **عوارض:** ندارد؛ case-sensitive (ورودی باید lowercase باشد — call site خط ۶۱۰ `entity["name"].lower()` و ۸۱۱ `.lower()` رعایت می‌کنند).

#### `_block(title: str, body: str) -> str` — خط ۲۵۵–۲۶۳
- body با `rstrip()` پاک می‌شود؛ خالی → `""` (docstring :۲۵۶–۲۶۱: یک `## Relationships` خالی به مدل می‌گوید «این کلاس هیچ ندارد» — ادعایی که شاید blueprint نمی‌کند)؛ غیرخالی → `f"{title}\n{body}"`.

#### `_join(chunks) -> str` — خط ۲۶۶–۲۶۷
- `"\n\n".join(c.rstrip() for c in chunks if c and c.strip())` — قطعه‌های تهی/فقط-فاصله حذف.

#### `_bullets(items, marker: str = "-") -> str` — خط ۲۷۰–۲۷۱
- هر آیتم غیرتهی یک خط `"{marker} {item}"`؛ join با `\n`.

#### `_columns(rows: list[tuple[str, ...]]) -> str` — خط ۲۷۴–۲۹۱
- **منطق:** خالی → `""`؛ پهنای هر ستون = ماکسیمم `len` سلول‌ها (خط ۲۸۵)؛ همهٔ سلول‌های ستون‌های میانی `ljust` و آخرین سلولِ هر ردیف بدون padding تا خط‌ها rstrip-پاک بمانند (خط ۲۸۷–۲۹۰)؛ هر خروجی با دو فاصله تورفتگی می‌گیرد.
- **چرا:** docstring :۲۷۶–۲۸۲ — هم‌ترازی شکل بلوک است، نه زینت؛ مدل با شکل بلوک نام/نوع/nullability را به هم گره می‌زند.
- **raises:** `IndexError` اگر ردیف‌ها هم‌طول نباشند (latent؛ همهٔ call siteها تیپ همگن می‌سازند — بخش ۷).

### ۵.۶ رندرکننده‌های ROM (خط ۲۹۴–۵۳۰)

#### `_render_context(node: dict) -> str` — خط ۲۹۸–۳۰۹
- کلیدهای `("project_name", "one_liner", "audience", "tone", "primary_goal", "language", "brand_notes", "content_kinds")` (خط ۲۹۹–۳۰۰) را فقط وقتی مقدار دارند برمی‌دارد؛ مقدار list با `", ".join` رشته می‌شود (۳۰۶–۳۰۷)؛ هر سطر `"{key with spaces}: {value}"`؛ خروجی داخل بلوک `## Project`.

#### `_render_class(node: dict, lang: str = "py") -> str` — خط ۳۱۲–۳۶۴
- **منطق گام‌به‌گام:**
  1. سرخط `## Class {name}   ({layer} layer, module {module}, {stereotype})` با `?` برای نبودها؛ purpose زیرش (۳۱۳–۳۱۶).
  2. `extends` → جملهٔ «Extends … Inherit its attributes and methods rather than repeating them.»؛ `implements` → لیست comma (۳۱۸–۳۲۲).
  3. جدول Attributes با ۵ ستون: name، type (`_type`)، `null/not null`، constraints (`-` برای تهی)، description (۳۲۴–۳۳۴).
  4. جدول Relationships با ۴ ستون: kind/target/multiplicity/description (۳۳۶–۳۴۴).
  5. Methods: هر متد خط امضا (`_signature`) + توضیح تورفته + خط‌های `raises:/requires:/guarantees:/side effects:` (نگاشت label→key در :۳۵۱–۳۵۴) + خط `calls: {target}` برای هر عضو `calls` — کامنت :۳۵۷–۳۵۸: «`calls` همان دلیل زمان‌بندی این کلاس پس از آن یکی است؛ گفتنش جلوی اختراع helper تکراری را می‌گیرد» (۳۴۶–۳۶۱).
  6. `_join` همهٔ بخش‌ها.
- **raises:** `KeyError` روی `node["name"]` (خط ۳۱۳) اگر نود بدون name — تنها رندرکنندهٔ ROM با دسترسی مستقیم به کلید اجباری.
- **عوارض:** ندارد.

#### `_render_table(node: dict, profile) -> str` — خط ۳۶۷–۴۰۹
- **منطق گام‌به‌گام:**
  1. برای هر ستون: `declared = sql_type`؛ `remap = profile.remap_sql(declared)`؛ `actual = remap.mapped` اگر `remap.changed` وگرنه `declared` (۳۶۹–۳۷۲).
  2. فلگ‌ها: `PRIMARY KEY` / `UNIQUE` / `DEFAULT {value}` (فقط اگر default is not None) (۳۷۴–۳۸۰).
  3. اگر remap تغییر کرده، توضیح inline به note می‌چسبد: `[{declared} -> {actual}: {remap.reason}]` — کامنت :۳۸۴–۳۸۶: مدلِ بی‌توضیح، `TEXT` را «اصلاح» می‌کند و به نوع Postgres برمی‌گرداند (۳۸۲–۳۸۷).
  4. جدول ۵ ستونی: name/actual/NULL\|NOT NULL/flags-or-`-`/note؛ سرِ بلوک `## Table {name}` + description (۳۸۹–۳۹۸).
  5. `foreign_keys` → خط `FOREIGN KEY ({column}) REFERENCES {references}` (۴۰۰–۴۰۲)؛ `indexes` → dict یا رشته، `INDEX {name} ({columns})` (۴۰۳–۴۰۸).
- **raises:** `KeyError` روی `column["name"]` (۳۹۰). وابسته به `Remap.changed/mapped/reason` از پروفایل.

#### `_render_endpoint(node: dict, profile) -> str` — خط ۴۱۲–۴۴۵
- سرِ `## {method یا GET} {path}` + purpose (۴۱۳–۴۱۴)؛ بولت‌های `handler:` و `auth:` (پیش‌فرض `none`) و `module:` اختیاری (۴۱۶–۴۲۰)؛ سه جدول ۴ ستونی (name/type با `lang="py"` همیشه/required-optional/description) برای `parameters`، `request_fields`، `response_fields` (۴۲۲–۴۳۳)؛ Status codes از `status_codes` یا fallback `responses`: dict → `"{code}: {when}"`، غیر-dict → `str` (۴۳۵–۴۴۳).

#### `_render_screen(node: dict) -> str` — خط ۴۴۸–۴۷۶
- سرِ `## Screen {name یا id}` + purpose (۴۴۹–۴۵۰)؛ بولت‌های `route/shows/access/kind` (list → join با کاما) (۴۵۲–۴۶۰)؛ چهار بلوک `Sections/Actions/Components used/Calls` که هر عضو dict → `"{name-or-id}: {description-or-purpose}"` با `rstrip(": ")` و غیر-dict → `str` (۴۶۲–۴۷۴).

#### `_render_enum(node: dict) -> str` — خط ۴۷۹–۴۸۹
- جدول دوسطونی values: dict → `(name, description)`، غیر-dict → `(str(value), "")`؛ سرِ `## Enum {name}` + description.

#### `_render_module(node: dict) -> str` — خط ۴۹۲–۴۹۹
- سرِ `## Module {name-or-id}` + purpose؛ در صورت وجود، خط‌های `Depends on: …` و `Owns: …` (۴۹۵–۴۹۸).

#### `_render_rom(address: str, blueprint: dict, symbols: dict, profile) -> str` — خط ۵۰۲–۵۳۰
- **منطق گام‌به‌گام:**
  1. `node = _rom(...)`؛ اگر `_MISSING` → **تنها raise عمدی فایل**: `AssemblyError` با پیام «{address} does not resolve. The symbol table and the blueprint have drifted apart; recompile before assembling.» (۵۰۴–۵۰۸).
  2. `kind = address.split(":", 1)[1].split(".", 1)[0]` — مثلاً `rom:class.Post` → `"class"` (۵۱۰).
  3. dispatch به ۷ رندرکننده: `context/class/table/endpoint/screen/enum/module` (۵۱۱–۵۲۴)؛ `architecture` → بلوک `## Architecture` با `json.dumps(node, indent=2)` (۵۲۵–۵۲۷).
  4. **هر نوع ناشناخته حذف نمی‌شود**: `## {address}` با JSON کامل نود (۵۲۸–۵۳۰).
- **عوارض:** ندارد (خالص).

### ۵.۷ قرارداد کامپوننت‌ها (خط ۵۳۳–۶۷۷)

#### `_screens_using(component: str, blueprint: dict) -> list[dict]` — خط ۵۳۷–۵۳۹
- از `blueprint["ui"]["screens"]` (با گارد `or []`) هر صفحه‌ای که `component` در `components` آن هست.

#### `_entity_for(component: str, blueprint: dict) -> dict | None` — خط ۵۴۲–۵۶۶
- **منطق گام‌به‌گام (docstring :۵۴۴–۵۵۰: دو سیگنال ارزان، به ترتیب):**
  1. dictionary `entities` از کلاس‌های `stereotype == "entity"` (دسترسی `c["name"]` — ۵۵۱–۵۵۳).
  2. برای هر صفحهٔ استفاده‌کننده: اگر `shows` رشته و داخل entities → همان entity؛ اگر list → اولین نامِ شناخته‌شده (۵۵۵–۵۶۱).
  3. fallback نامی: entityها بر اساس طول نزولی مرتب؛ اولین `component.startswith(name)` (`PostCard`→`Post`) (۵۶۳–۵۶۵)؛ هیچ → `None`.
- **raises:** `KeyError` اگر کلاس entity بدون `name`.
- **اصل:** تابع خالص از blueprint تا همهٔ صدا زننده‌ها یک جواب بگیرند.

#### `_component_role(component: str) -> tuple[str, str]` — خط ۵۶۹–۵۸۴
- **منطق:** سه جفت (role, keywords) به ترتیب اولویت: `filter←(Filter, Search, Sort, Picker)`، `list←(List, Table, Grid)`، `form←(Form, Editor)`؛ اولین زیررشتهٔ case-sensitive موجود در نام برنده است (۵۷۸–۵۸۳)؛ هیچ → `("single item", "")` (۵۸۴).
- **چرا خروجی جفت است:** docstring :۵۷۱–۵۷۷ — تصمیم و ردّپای آن (کلمه‌ای که匹配 کرد) با هم برمی‌گردند تا «Role:» صادقانه بنویسد این یک حدسِ از-روی-نام است، نه واقعیتِ blueprint.

#### `_component_contract(component: str, blueprint: dict) -> str` — خط ۵۸۷–۶۷۷ (قلب تصمیم‌گیری فایل)
- **ورودی/خروجی:** نام کامپوننت + blueprint → متن قرارداد prop (markdown کوچک). خالص.
- **منطق گام‌به‌گام:**
  1. `users = _screens_using`، `entity = _entity_for` (۶۰۰–۶۰۱)؛ سرِ `### <{component} />` (۶۰۳)؛ در صورت وجود مصرف‌کننده خط `Used by: …` (۶۰۴–۶۰۶).
  2. **شاخهٔ entity موجود** (۶۰۹–۶۵۴): `singular/plural` از نام entity (۶۱۰–۶۱۱)؛ `role, word = _component_role` (۶۱۸)؛ خط `Role:` با ذکر کلمهٔ تطبیق‌یافته (۶۱۹–۶۲۰). سپس props بر اساس role:
     - **filter** (کامنت :۶۱۲–۶۱۷: فیلتر فرم نیست — draft ندارد و submit نمی‌کند): `(plural, {Entity}[], required, "the {plural} that can be chosen from")`، `(selected, string?, optional, …)`، `(onSelect, (next) => void, required, …)` (۶۲۱–۶۲۷).
     - **list**: `(plural, {Entity}[], required)`، `(loading, boolean, optional)`، `(error, string?, optional)` (۶۲۸–۶۳۴).
     - **form**: `(value, {Entity}, required)`، `(onChange, …)`، `(onSubmit, …)`، `(busy, boolean, optional)` (۶۳۵–۶۴۳).
     - **single item** (پیش‌فرض): `(singular, {Entity}, required, "the {singular} to render")` (۶۴۴–۶۴۶).
     - سپس جدول `Props` و جدول `Shape of a {Entity} object` (name/type-js/«always present» اگر not-null) از attributes (۶۴۸–۶۵۴).
  3. **شاخهٔ بی‌entity** (۶۵۵–۶۷۵): اگر نام شامل `Form`/`Editor` → `Role: form (matched …; no entity matched)` با فقط `onSubmit` و `busy` (کامنت :۶۵۶–۶۵۸: لیست‌نکردنِ هیچ‌چیز به کامپوننت می‌گوید «دیتا نگیر» در حالی که صفحه onSubmit دستش می‌دهد) (۶۵۹–۶۶۷)؛ وگرنه `Role: presentational (no entity and no name keyword matched)` با سطر صادقانهٔ `(none derived)` (کامنت :۶۶۹–۶۷۰: «Truly presentational… Honest gap beats guessed props») (۶۶۸–۶۷۵).
  4. `_join` خروجی (۶۷۷).
- **فراخوان‌ها:** از `_declaration` (خط ۷۸۵) و از `assemble` (خط ۱۰۴۹) — هر دو مسیر همین تابع را صدا می‌زنند تا متن نویسه‌یکسان باشد (selftest: `test_runner.py:1014–1019` این را قفل می‌کند).
- **توجه:** `_component_role` دوبار صدا زده می‌شود (۶۱۸ و ۶۶۰) — در شاخهٔ دوم پس از تست دستی `any(word in component for word in ("Form","Editor"))` (۶۵۹)؛ نتیجه یکسان است ولی محاسبهٔ تکراری است.

### ۵.۸ رندرکننده‌های RAM (خط ۶۸۰–۸۸۰)

#### `_ORDERING_ONLY` — خط ۶۸۶ (بخش ۴ توضیح داده شد)

#### `_declaration(instruction: dict, blueprint: dict, symbols: dict, profile) -> str` — خط ۶۸۹–۸۵۹
- **منظور:** «آنچه این instruction خواهد ساخت، به شکل امضا» — از همان نود ROM که خود instruction می‌خواند، تا اعلامیهٔ مصرف‌کننده و مشخصات تولیدکننده نتوانند دو چیز متفاوت بگویند (docstring :۶۹۱–۶۹۷).
- **پیش‌زمینهٔ مشترک (۶۹۸–۷۰۷):** `op` با `instruction["op"]` (KeyError اگر نباشد)؛ `operands` با گارد؛ `target` = اولین `fs:…` از `instruction["writes"]` (دسترسی مستقیم — ناسازگار با :۱۰۰۴ که `.get` است)؛ تودرتوی `rom_class(name)` (:۷۰۳–۷۰۵) نود `rom:class.{name}` یا `None`؛ `head` = `### {target}` یا `### {label}`.
- **شاخه‌های گام‌به‌گام (به ترتیب کد):**
  1. **کلاس‌های بک‌اند** `EMIT_MODEL/EMIT_REPOSITORY/EMIT_SERVICE/EMIT_DTO/EMIT_MIDDLEWARE/EMIT_UTIL` (۷۱۰–۷۳۷): نام از `operands.class` → `operands.name` → آخرین قطعهٔ نقطه‌ای label (۷۱۲–۷۱۳)؛ اگر `EMIT_UTIL` و نود None → فقط `head` + `isa.describe(op)` (کامنت :۷۱۵–۷۱۸: enums util ثابت‌های str/Enum می‌نویسد نه کلاسِ blueprint؛ ساختن سرِ `class enums:` دقیقاً همان اشتباه را دعوت می‌کند) (۷۱۵–۷۱۹). `EMIT_MODEL` → `class {name}(Base):` با کامنت `__tablename__` اختیاری + جدول attributes (name/type/not-null) (۷۲۱–۷۲۹). بقیه → `class {name}:` + امضای متدها؛ اگر نود نیست یا متد ندارد → خط صادقانهٔ `(no methods declared in the blueprint)` (۷۳۰–۷۳۶).
  2. **`EMIT_ROUTE`** (۷۴۰–۷۴۸): جدول ۳ ستونی endpoints هم‌module از `blueprint.api.endpoints` (method/path/handler) + جملهٔ `Flask Blueprint for module {module}.`.
  3. **`REGISTER_ROUTE`** (۷۵۱–۷۸۱): کامنت بلند :۷۵۲–۷۵۹ سابقهٔ باگ را حفظ می‌کند — کامپایلر کلید جمع (`modules`) می‌دهد، خواندن مفرد لیست خالی می‌ساخت، مدل نام‌های import را از روی blueprint id حدس می‌زد (`m_auth`) در حالی که فایل‌ها با نام slug‌شده (`auth.py`) نوشته شده بودند و هر پروژهٔ ساخته‌شده در اولین request روی import می‌مرد. منطق: `modules` جمع، با fallback مفرد (۷۶۰–۷۶۳)؛ برای هر module: `file_stem = profile.slug(module)`، مجموعهٔ پیشوندهای path از endpoints هم-module (مرتب، بدون `""`) (۷۶۴–۷۷۴)؛ ردیف `(from .{stem} import {stem}_bp, {stem}_bp, prefix)` (۷۷۲–۷۷۴)؛ خروجی با جملهٔ الزام «Import exactly these modules — نام فایل‌ها همان فایل‌های نوشته‌شده‌اند، نه idهای blueprint» (۷۷۵–۷۸۱).
  4. **`EMIT_COMPONENT`** (۷۸۴–۷۸۷): کل کار را به `_component_contract` می‌سپارد (نام از operands.component یا label).
  5. **`EMIT_API_CLIENT`** (۷۸۹–۸۲۳): endpoints هم-module؛ پایهٔ نام تابع = آخرین قطعهٔ handler یا id (۸۰۰–۸۰۱)؛ `collides` = پایه‌های تکراری (۸۰۲) — کامنت :۷۹۵–۷۹۹: `CategoryController.index` و `PostController.index` هر دو `index()` می‌خواهند و یک ماژول JS یک نام را دوبار export نمی‌کند؛ **همهٔ** متصادم‌ها واجد شرایط می‌شوند نه فقط بعدی‌ها، تا نام‌گذاری به ترتیب endpoints وابسته نباشد. برای متصادم: entity از `owner[-2].replace("Controller","")` و `function = {base}{Pluralized entity}` (۸۰۶–۸۱۲). path: اگر با `profile.API_PREFIX` شروع نمی‌شود پیشوند می‌گیرد — کامنت :۸۱۵–۸۱۷: پیشوندِ تکراری `/api/api/posts` می‌سازد که 404ی است که مدل هیچ‌وقت نمی‌فهمد (۸۱۴–۸۱۹). جدول `"{function}()"` / `"{METHOD} {path}"` (۸۲۱–۸۲۲).
  6. **صفحات** `EMIT_PAGE/EMIT_ADMIN_PAGE/EMIT_ADMIN_SHELL` (۸۲۵–۸۲۸): یک خط `Default export: a React component for {name}.`
  7. **`EMIT_TOKENS`** (۸۳۰–۸۳۵): متن ثابت «CSS custom properties on :root … This file is frozen: read the variable names, never redefine them.»
  8. **`EMIT_UI_CONTRACT`** (۸۳۷–۸۴۳): فهرست primitiveهای مشترک (Button…Pagination) + «Import them from frontend/src/ui/; do not re-implement any of them locally.»
  9. **`EMIT_SCHEMA/EMIT_MIGRATION`** (۸۴۵–۸۵۶): عمداً فقط نام ستون‌ها از `rom:table.{table}` (کامنت :۸۴۶–۸۴۹: نسخهٔ دوم با ستون type خودش، همان‌جایی است که دو توصیفِ یک جدول شروع به اختلاف می‌کنند)؛ خروجی `CREATE TABLE {table} ({cols})` یا `CREATE TABLE {table}` اگر نود `_MISSING`.
  10. **پیش‌فرض** (۸۵۸–۸۵۹): `head` + `isa.describe(op)` — «فایل وجود خواهد داشت و همین برای خواننده کافی است».
- **raises:** `KeyError` روی `instruction["op"]`/`["writes"]`/`["label"]` اگر instruction بدشکل باشد.

#### `_render_ram(address: str, blueprint: dict, symbols: dict, writers: dict, profile, artifacts: dict) -> str` — خط ۸۶۲–۸۸۰
- **منطق گام‌به‌گام:**
  1. اگر kind آدرس در `_ORDERING_ONLY` است → `""` (۸۶۸–۸۶۹).
  2. اگر `artifacts[address]` هست (خروجی واقعیِ یک اجرای قبلی) → `### {address}` + محتوا با `rstrip` (۸۷۱–۸۷۳) — «همین، dry-run آفلاین را به build واقعی تبدیل می‌کند بدون تغییر یک رندرکننده».
  3. اگر نویسنده‌ای ندارد → `""` (کامنت :۸۷۶–۸۷۸: خطا نیست؛ برنامه می‌تواند آدرسی را بخواند که پروفایل seed می‌کند نه instruction) (۸۷۵–۸۷۹).
  4. وگرنه `_declaration` (۸۸۰).

### ۵.۹ رندرکننده‌های CONST (خط ۸۸۳–۹۱۳)

#### `_render_const(address: str, program: dict, blueprint: dict, symbols: dict, writers: dict, profile, artifacts: dict) -> str` — خط ۸۸۷–۹۱۳
- **منطق گام‌به‌گام:**
  1. **`const:profile`** (۸۸۹–۹۰۳): از `program.target`: جدول stack (کلیدها با جایگزینی `_`→فاصله) (۸۹۰–۸۹۳)؛ بولت‌ها: پورت بک‌اند/فرانت‌اند، پیشوند API (`api_prefix`) (۸۹۴–۸۹۸)؛ `frozen` → بولت «frozen files, readable but never written: …» (۸۹۹–۹۰۲)؛ خروجی بلوک `## Target stack`.
  2. اگر artifact‌ای برای آدرس هست → `## {address} (frozen, read only)` + محتوا (۹۰۵–۹۰۷).
  3. اگر نویسنده دارد → `## Frozen, read only` + `_declaration` (۹۰۹–۹۱۲).
  4. هیچ → `""` (۹۱۳).
- **مصرف در `assemble`:** خروجی `const:profile` به `spec` می‌رود و بقیه به `context` (خط ۱۰۳۳–۱۰۳۷).

### ۵.۱۰ سکشن Assembly (خط ۹۱۶–۱۱۸۶)

#### `_system(instruction: dict, target_file: str) -> str` — خط ۹۴۷–۹۵۸
- `role = _ROLES.get(instruction["section"], "a senior software engineer")` (۹۴۸).
- **VERIFY** (۹۴۹–۹۵۳): «You are {role}, reviewing the finished project. …» + `_AUDIT_RULE`.
- **بقیه** (۹۵۴–۹۵۸): «You are {role}. You are given the specification for exactly one file … You write that one file: {target_file یا 'as specified below'}.» + `_OUTPUT_RULE`.
- **قرارداد بیرونی:** رشتهٔ `You write that one file: {path}\n` قراردادِ تست است — `tests/conftest.py:22–29` با regex همان خط target را بیرون می‌کشد؛ تغییر این جمله تست‌های executor را می‌شکند.

#### `_symbol_name(address: str, writers: dict) -> str` — خط ۹۶۱–۹۷۲
- `ram:model.Post` → `` `Post` in `backend/models/post.py` `` — آخرین قطعهٔ نقطه‌ای آدرس symbol است و فایل از نویسنده‌اش؛ اگر نویسنده/`fs:` نبود فقط `` `Post` ``.

#### `_index_writers(program: dict) -> dict` — خط ۹۷۵–۹۸۱
- `address → instruction` برای همهٔ `writes`ها؛ `setdefault` یعنی **اولین نویسنده برنده است** اگر دو instruction یک آدرس را بنویسند (کامپایلر باید تک‌نویسنده تضمین کند).

#### `assemble(instruction: dict, blueprint: dict, program: dict, *, artifacts: dict | None = None, profile=None, writers: dict | None = None) -> Prompt` — خط ۹۸۴–۱۱۶۵ (تابع مرکزی)
- **ورودی:** instruction، blueprint، program؛ اختیاری: artifacts (آدرس→محتوای واقعی از اجرای قبلی — docstring :۹۹۱–۹۹۴)، profile (پیش‌فرض: از `program.target.profile` یا `profiles.DEFAULT` — ۹۹۹–۱۰۰۱)، writers (پیش‌فرض: `_index_writers(program)` — ۹۹۸). **خروجی:** `Prompt`. **raises:** `AssemblyError` (از `_render_rom`)، `KeyError` (instruction بدشکل).
- **منطق گام‌به‌گام:**
  1. `plan = instruction.get("prompt_plan") or {}`؛ `target_file` = اولین `fs:` از `instruction.get("writes")` (۱۰۰۳–۱۰۰۵).
  2. سه لیست `spec/context/rules` و مجموعهٔ dedup `seen` با کامنت :۱۰۱۱–۱۰۱۵ (یک آدرس می‌تواند دوبار قابل‌دسترس باشد — `rom:table.accounts` هم spec مدل است هم از پشت `ram:schema.accounts` اعلام می‌شود؛ رندر دوباره یعنی هزینهٔ توکن و دعوت به «دو جدولِ کمی متفاوت») (۱۰۰۷–۱۰۱۶).
  3. **`once(block)` تودرتو (۱۰۱۸–۱۰۲۳):** کلید = فروپاشی همهٔ whitespace؛ اگر خالی یا تکراری → `""`؛ وگرنه ثبت و بازگشت block.
  4. **حلقهٔ sections (۱۰۲۵–۱۰۴۰):** `rules.*` → `profile.RULES.get(key)` و در صورت وجود به `rules` (۱۰۲۶–۱۰۲۹)؛ `rom:` → `_render_rom` داخل `once` به `spec` (۱۰۳۰–۱۰۳۱)؛ `const:` → `_render_const` داخل `once` و **`const:profile` به spec می‌رود** (چارچوبِ همه‌چیز، پس پیش‌تاز) و بقیهٔ const به `context` (۱۰۳۲–۱۰۳۷)؛ `ram:` → `_render_ram` داخل `once` به `context` (۱۰۳۸–۱۰۴۰). هر پیشوند ناشناخته **بی‌سروصدا** نادیده گرفته می‌شود.
  5. **قرارداد کامپوننت (۱۰۴۲–۱۰۴۹):** اگر `op == "EMIT_COMPONENT"` و operands.component هست، خروجی `_component_contract` با `once` به `spec` اضافه می‌شود — «هر دو جهت یک تابع» (۱۰۴۶–۱۰۴۹).
  6. **بدنه (۱۰۵۱–۱۰۵۱):** `# Task` با `plan.goal` (۱۰۵۱).
  7. **EXTEND (۱۰۵۳–۱۰۸۲):** `far = artifacts.get(f"fs:{target_file}")` فقط اگر op==EXTEND و target_file (۱۰۵۸–۱۰۵۹). اگر op≠EXTEND و target_file → `Write this file, in full:  \`{target_file}\`` (۱۰۶۱–۱۰۶۲). اگر EXTEND: با `far` → بلوک `# The file so far - \`{file}\`` + متنِ far + دستور «هر خط بالا عیناً بازتولید… پاسخ تو جایگزین فایل روی دیسک می‌شود» و پیش‌نشانی `seen` با متن far (۱۰۶۴–۱۰۷۲)؛ بدون `far` (dry-run) → بلوک `# The file so far` با جملهٔ صادقانهٔ «متن آن اینجا موجود نیست؛ فقط بخش نام‌بردهٔ این task را بنویس» (۱۰۷۳–۱۰۸۲).
  8. `# Specification` = `_join(spec)` (۱۰۸۴).
  9. **`forward_declared` (۱۰۸۶–۱۰۹۹):** هر آدرس با `_symbol_name` به «نام + مسیر فایل» ترجمه می‌شود (کامنت :۱۰۹۰–۱۰۹۳: مدل نمی‌داند `ram:model.Post` چیست و همان را import می‌کند) + دستور «by name … do not import at module scope if circular».
  10. `# Already specified elsewhere - use these, do not rewrite them` = `_join(context)` (۱۱۰۱–۱۱۰۳).
  11. **manifest ممیز (۱۱۰۵–۱۱۲۱):** `auditing = op == "VERIFY"`؛ اگر auditing: `built` = sorted مجموعهٔ همهٔ `fs:`های کل برنامه؛ بلوک `# Every file in the finished project ({n})` + «import‌ای که به چیزی خارج از این لیست برسد broken import است».
  12. `# Conventions` = join(rules) (۱۱۲۳)؛ `# Requirements` = بولت‌های `plan.must_include` (۱۱۲۴).
  13. **`# Do not` فقط برای نویسنده** (۱۱۲۶–۱۱۳۰): «do not modify any other file» نصیحتِ نویسنده است؛ ممیز که چیزی نمی‌نویسد فقط گیج می‌شود.
  14. **assertions (۱۱۳۲–۱۱۴۶):** اگر `test.assertions` و نویسنده → `# This file is checked for` با هر assertion داخل backtick؛ اگر auditing → `# Report on` + assertions (یا goal) + «اگر همه‌چیز برقرار بود passed=true با findings خالی برگردان» (کامنت :۱۱۳۹–۱۱۴۱).
  15. **`# Output` (۱۱۴۷–۱۱۵۵):** EXTEND بدون far → «Only the new part of `{file}`, ready to append» (executor همان را append می‌کند)؛ بقیه با target_file → «The complete contents of `{file}`». EXTEND بدون target_file هیچ `# Output`ای نمی‌گیرد (لبهٔ خطا — بخش ۷).
  16. **ساخت Prompt (۱۱۵۷–۱۱۶۵):** addr/op/label مستقیم از instruction (KeyError اگر نباشند)، `system=_system(...)`، `user=_join(body)`، `est_tokens=instruction.get("est_tokens", 0)`.

#### `assemble_program(blueprint: dict, program: dict, *, artifacts: dict | None = None) -> list[Prompt]` — خط ۱۱۶۸–۱۱۸۶
- **منطق:** پروفایل و writers یک‌بار محاسبه (۱۱۷۶–۱۱۷۸)؛ حلقه روی `program["instructions"]`: `CHECKPOINT` پرش (کامنت :۱۱۷۳–۱۱۷۴: مانعِ executor است، نه سؤالِ مدل — ۱۱۸۰–۱۱۸۲)؛ بقیه با `assemble` (۱۱۸۳–۱۱۸۵)؛ بازگشت لیست به ترتیب اجرا. **raises:** همان `assemble` (به‌ویژه `AssemblyError`).

## ۶) پوشش ترتیبی فایل

| خطوط | چه چیزی هست | چرا لازم است |
|---|---|---|
| ۱–۳۶ | Docstring ماژول: فلسفهٔ instruction→prompt، دو خاصیت Offline و Declaration-not-definition، اشاره به Levine، و اعلام مالکیتِ قرارداد prop | قرارداد طراحی کل فایل را پیش از کد تثبیت می‌کند |
| ۳۸–۴۵ | `__future__` + importهای `json/re/NamedTuple/isa/profiles` | تنها وابستگی‌های فایل — هیچ import داخلیِ تابع |
| ۴۸–۴۹ | کلاس `AssemblyError` | استثنای اختصاصی برای «برنامه و blueprint از هم جدا افتاده‌اند» |
| ۵۲–۷۵ | کلاس `Prompt` + property `text` + `__len__` | نوع خروجی سراسری؛ تقسیم system/user برای cache؛ `__len__` برای جدول dry-run |
| ۷۸–۸۲ | بنر «Address resolution» + `_MISSING` | سنتینل نتیجهٔ حل‌ناشدنی بدون raise |
| ۸۵–۱۰۸ | `_pointer` | پیاده‌سازی RFC 6901 با شکست نرم |
| ۱۱۱–۱۱۶ | `_rom` | پل آدرس→symbol→نود blueprint |
| ۱۱۹–۱۵۵ | بنر «Types» + کامنت فلسفهٔ تایپ + `_PY_TYPES` + `_JS_TYPES` + `_LIST`/`_OPTIONAL` | «blueprint پیش از انتخاب stack نوشته می‌شود، پرامپت بعد از آن» — datetime→str برای SQLite |
| ۱۵۸–۱۸۲ | `_type` | رندر بازگشتی انواع در زبان هدف با passthrough ناشناخته‌ها |
| ۱۸۵–۱۹۸ | `_signature` | یک متد → یک خط امضای خوانا |
| ۲۰۱–۲۲۱ | بنر «Small formatting helpers» + `_phrase` | بندهای قرارداد به شکل جمله، نه repr پایتونی |
| ۲۲۴–۲۵۲ | `_IRREGULAR` + `_plural` | جمع انگلیسی که نام prop واقعی می‌شود (`categorys` ممنوع) |
| ۲۵۵–۲۶۳ | `_block` | بلوک عنوان‌دار یا هیچ — جلوگیری از هدرِ خالیِ دروغگو |
| ۲۶۶–۲۶۷ | `_join` | چسباندن قطعه‌ها با فیلتر تهی‌ها |
| ۲۷۰–۲۷۱ | `_bullets` | لیست مارک‌دار یک‌خطی |
| ۲۷۴–۲۹۱ | `_columns` | هم‌ترازی ستونی جدول‌ها در متن ساده |
| ۲۹۴–۳۰۹ | بنر «ROM renderers» + `_render_context` | بخش `## Project` از ریشهٔ context |
| ۳۱۲–۳۶۴ | `_render_class` | کامل‌ترین رندر ROM: attributes/relationships/methods/raises/calls |
| ۳۶۷–۴۰۹ | `_render_table` | اسکیمای SQLite با remap پروفایل و توضیح inline نوع |
| ۴۱۲–۴۴۵ | `_render_endpoint` | قرارداد API: پارامتر/بدنه/پاسخ/status codes |
| ۴۴۸–۴۷۶ | `_render_screen` | قرارداد UI: route/shows/access/sections/actions/components |
| ۴۷۹–۴۸۹ | `_render_enum` | مقادیر enum با توضیح |
| ۴۹۲–۴۹۹ | `_render_module` | مرز و مالکیت ماژول (depends_on/owns) |
| ۵۰۲–۵۳۰ | `_render_rom` | dispatch بر اساس kind + raise `AssemblyError` + fallback JSON برای ناشناخته‌ها |
| ۵۳۳–۵۳۹ | بنر «Component contracts» + `_screens_using` | پیدا کردن صفحات مصرف‌کنندهٔ یک کامپوننت |
| ۵۴۲–۵۶۶ | `_entity_for` | حدس خالص entity مرتبط (screen.shows یا پیشوند نام) |
| ۵۶۹–۵۸۴ | `_component_role` | نقش از روی نام + کلمهٔ شاهد، به‌صورت جفت |
| ۵۸۷–۶۷۷ | `_component_contract` | تنها «تصمیم» فایل: جدول props بر اساس role/entity، با شاخه‌های صادقانهٔ بی-entity |
| ۶۸۰–۶۸۶ | بنر «RAM renderers» + `_ORDERING_ONLY` | آدرس‌های بی‌محتوای ترتیبی |
| ۶۸۹–۷۳۷ | `_declaration` (پیش‌زمینه + شاخهٔ کلاس‌های بک‌اند) | اعلامیهٔ امضایی فایل‌های مدل/ریپازیتوری/سرویس/DTO/middleware/util |
| ۷۳۹–۷۴۸ | شاخهٔ `EMIT_ROUTE` | جدول endpoints یک Blueprint |
| ۷۵۰–۷۸۱ | شاخهٔ `REGISTER_ROUTE` | رجیستری import با نام فایل واقعی slug‌شده (سابقهٔ باگ import-time) |
| ۷۸۳–۷۸۷ | شاخهٔ `EMIT_COMPONENT` | ارجاع به `_component_contract` |
| ۷۸۹–۸۲۳ | شاخهٔ `EMIT_API_CLIENT` | named exports با حل برخورد نام و ضد-پیشوندِ دوبل `/api/api/` |
| ۸۲۵–۸۵۶ | شاخه‌های صفحه/توکن/ui-contract/schema-migration | اعلامیه‌های تک‌خطی و `CREATE TABLE` فقط-نام-ستون |
| ۸۵۸–۸۵۹ | پیش‌فرض `_declaration` | fallback `isa.describe` برای هر op دیگر |
| ۸۶۲–۸۸۰ | `_render_ram` | اولویت: ordering-only → artifact واقعی → بی‌نویسنده=خالی → declaration |
| ۸۸۳–۹۱۳ | بنر «CONST renderers» + `_render_const` | رندر پروفایل هدف (Target stack) و assetهای منجمد |
| ۹۱۶–۹۲۹ | بنر «Assembly» + `_ROLES` | شش نقش system-prompt بر اساس سکشن |
| ۹۳۱–۹۴۴ | `_OUTPUT_RULE` + `_AUDIT_RULE` | دو دیسیپلین خروجیِ ناف‌شدنی (فایل در برابر JSON) |
| ۹۴۷–۹۵۸ | `_system` | نیمهٔ system؛ خط `You write that one file:` قرارداد تست conftest است |
| ۹۶۱–۹۷۲ | `_symbol_name` | ترجمهٔ آدرس RAM به نام کد برای `forward_declared` |
| ۹۷۵–۹۸۱ | `_index_writers` | ایندکس address→نویسنده (اولین برنده) |
| ۹۸۴–۱۰۰۵ | `assemble` — آماده‌سازی | artifacts/writers/profile پیش‌فرض، plan، target_file |
| ۱۰۰۷–۱۰۲۳ | `seen` + `once` | dedup متن-محور بین spec/context |
| ۱۰۲۵–۱۰۴۰ | حلقهٔ sections | dispatch چهار پیشوند rules./rom:/const:/ram: |
| ۱۰۴۲–۱۰۴۹ | قرارداد کامپوننت در spec | «هر دو جهت یک تابع» |
| ۱۰۵۱–۱۰۸۲ | `# Task`، خط فایل، شاخهٔ EXTEND | دو رندر EXTEND (با/بدون متن قبلی) |
| ۱۰۸۴–۱۱۰۳ | Specification، forward_declared، context | بدنهٔ اصلی پرامپت |
| ۱۱۰۵–۱۱۲۱ | manifest ممیز | فهرست کامل فایل‌های برنامه برای ممیز import |
| ۱۱۲۳–۱۱۳۰ | Conventions/Requirements/Do-not | قواعد ایستا؛ `# Do not` فقط برای نویسنده |
| ۱۱۳۲–۱۱۴۶ | assertions نویسنده در برابر `# Report on` ممیز | دو کاربرد متفاوت assertions |
| ۱۱۴۷–۱۱۵۵ | `# Output` | «کل فایل» یا «فقط بخش جدید» برای EXTEND بی-artifact |
| ۱۱۵۷–۱۱۶۵ | ساخت `Prompt` و بازگشت | تنها نقطهٔ نمونه‌سازی Prompt در assemble |
| ۱۱۶۸–۱۱۸۶ | `assemble_program` | رندر کل برنامه به ترتیب اجرا با پرش CHECKPOINT |

(پوشش خط ۱ تا ۱۱۸۶ بدون شکاف؛ خطوط بنر ۳-خطی داخل بازه‌ها شمرده شدند.)

## ۷) بازبینی سخت‌گیرانه

1. **:۳۱۳ و :۵۵۲ و :۶۱۰ — دسترسی محافظت‌نشده به `name` با فلسفهٔ ناسازگار.** `_render_class` (`node["name"]`)، `_entity_for` (`c["name"]` در dict-comprehension) و شاخهٔ EMIT_MODEL (`entity["name"]`) مستقیم ایندکس می‌کنند؛ نودی که *حل می‌شود* ولی `name` ندارد به‌جای `AssemblyError` (وعدهٔ docstring `_pointer` در :۸۸–۹۱: «broken prompt, not crashing») با `KeyError` فرو می‌ریزد. `_render_rom` فقط غیبتِ کامل آدرس را گرفتار می‌کند، نه drift درونی نود را. (هم‌خانواده: `method["name"]` در :۱۹۸، `column["name"]` در :۳۹۰.)
2. **:۱۹۲ — مقدار پیش‌فرض JSON در امضای پایتون.** `json.dumps(default)` حتی برای `lang="py"` مقدار JSON تولید می‌کند: `True→true`، `None→null`، `False→false`. امضایی مثل `archived: bool = true` در پرامپتِ فایل پایتون دقیقاً همان‌طور کپی می‌شود و سینتکس نامعتبر پایتون است — همان سناریوی «مدل عیناً کپی می‌کند» که `_phrase` (:۲۰۷–۲۱۳) برایش نوشته شده.
3. **:۸۰۰–۸۱۲ — حل برخورد `EMIT_API_CLIENT` ناقص برای handler بی‌نقطه.** شرط برخورد روی `base` است (`bases.count(b) > 1`) ولی entity فقط وقتی استخراج می‌شود که `len(owner) > 1`؛ دو endpoint با handler یکسانِ تک‌قطعه‌ای (مثلاً هر دو `index`) هر دو `index()` رندر می‌کنند — همان export تکراری‌ای که کامنت :۷۹۵–۷۹۹ ادعای رفعش را دارد.
4. **:۷۶۸–۷۷۴ — `prefixes[0]` گزینش خودسرانه.** در `REGISTER_ROUTE` فقط اولین پیشوندِ مرتّب‌شده (الفبایی) از مجموعهٔ پیشوندهای path یک ماژول نمایش داده می‌شود؛ ماژولی که زیر چند پیشوند سرو می‌دهد بقیه را در پرامپت از دست می‌دهد — اطلاعات گم‌شدهٔ بی‌هشدار.
5. **:۱۰۲۵–۱۰۴۰ — سکشن‌های ناشناخته بی‌سروصدا حذف می‌شوند.** آدرسی با پیشوند غیر از `rules./rom:/const:/ram:` (مثلاً غلط تایپی `rom;class.Post` یا `spec.x`) و کلید `rules.X` ناشناخته (:۱۰۲۷) هر دو بی‌هیچ هشدار از پرامپت حذف می‌شوند؛ پرامپتِ ناقصْ تولید می‌شود و تنها علامت، پررنگ‌ترشدن رفتار بد فایلِ خروجی است. (در تقابل: نود ROM ناشناخته در :۵۲۸–۵۳۰ آگاهانه JSON می‌شود.)
6. **:۱۱۱۳–۱۱۲۱ — manifest ممیز از برنامه است نه از واقعیت.** `built` از همهٔ `fs:`های *کل برنامه* ساخته می‌شود، نه از فایل‌های واقعاً ساخته‌شده تا آن لحظه؛ اگر VERIFY پیش از تکمیل build اجرا شود (بدون CHECKPOINT بازدارنده)، ممیز با جملهٔ قطعی «Nothing outside this list was generated» فهرستی می‌گیرد که بخشی از آن هنوز وجود ندارد.
7. **:۷۰۰ در برابر :۱۰۰۴ — ناسازگاری دفاع ورودی.** `_declaration` با `instruction["writes"]` مستقیم ایندکس می‌کند ولی `assemble` با `instruction.get("writes")`؛ instruction بی‌`writes` در مسیر اول `KeyError` می‌دهد و در مسیر دوم بی‌صدا `target_file=""` می‌شود (و اگر EXTEND باشد: «part of \`\`» و حذف کامل `# Output` — :۱۰۷۹ و :۱۱۴۷).
8. **:۲۸۵ — `_columns` فرض هم‌طولی ردیف‌ها.** `range(len(rows[0]))` روی ردیف کوتاه‌تر `IndexError` می‌دهد و روی ردیف بلندتر سلول اضافه را بی‌صدا می‌اندازد (`enumerate(row[:-1])`). فعلاً همهٔ ۹ call site تیپ همگن می‌سازند، ولی هیچ assert یا گاردی این قرارداد را قفل نکرده.
9. **:۸۹۲–۸۹۳ — `const:profile` مقادیر stack را با `str()` چاپ می‌کند.** مقدار dict/list در `program.target.stack` به‌صورت repr پایتونی وارد پرامپت می‌شود — دقیقاً همان نشتی‌ای که selftest در `test_runner.py:۹۷۳–۹۷۶` (`"{'" in p.user`) می‌گیرد؛ یعنی یک stack بدشکل، خودتست را می‌شکند نه رندر را.
10. **ریسک تزریق ساختاری (inherent):** همهٔ رندرکننده‌ها (:۲۹۸–۵۳۰، :۸۷۳، :۱۰۳۱–۱۰۴۹) محتوای blueprint را verbatim در پرامپت می‌چسبانند و blueprint خودش محصول مدل قبلی است؛ هیچ escape یا گاردی روی prompt-injection از مسیر دادهٔ blueprint وجود ندارد. جبران‌شده تا حدی با گیت‌های downstream (validate/test_runner) ولی در این فایل صفر است — تصمیم طراحیِ قابل‌استدلال برای یک رندرِ قطعی، اما شایان ثبت.
11. **:۵۷۸–۵۸۳ — case-sensitive بودن `_component_role`.** تطبیق `word in component` حساس به حرف است؛ کامپوننتی با نام lowercase (`postfilter`) به‌جای filter به «single item» می‌افتد. قرارداد PascalCase در blueprint ضمنی است و اینجا enforce نمی‌شود.
12. **:۴۷۱ — `rstrip(": ")` بیش‌ازحد حذف می‌کند.** `f"{name}: {detail}".rstrip(": ")` با مجموعه‌کاراکتری عمل می‌کند؛ توضیحی که با `:` یا فاصله تمام شود (مثلاً `… list:`) در دم پیراسته می‌شود — کاسمتیک ولی ناخواسته.
13. **کد مرده / TODO:** یافت نشد (Grep برای `TODO|FIXME|XXX|HACK|noqa` صفر نتیجه)؛ همهٔ ۲۹ تابع سطح ماژول + ۲ تابع تودرتو حداقل یک call site فعال دارند.
14. **کارایی:** هیچ نگرانی جدی نیست؛ `bases.count(b)` در :۸۰۲ از O(n²) است ولی n = تعداد endpoints یک ماژول (چند ده). `_index_writers` در `assemble_program` یک‌بار و به‌درستی بیرون حلقه محاسبه می‌شود (:۱۱۷۸).

## ۸) اتصال‌ها

**چه کسانی این فایل را import/فراخوانی می‌کنند (Grep در src/ و tests/):**

| فراخواننده | مکان دقیق | چه چیزی مصرف می‌کند |
|---|---|---|
| `src/lazarus/modules/executor.py` | :49 `from ..engine.assembler import Prompt, assemble`؛ call در :553 (`_prompt_for`)؛ بازساخت دستی `Prompt` در :585–588 (به‌دلیل `__len__` override — :578–579)؛ خواندن `prompt.system/user/target_file/est_tokens` در :568–۶۶۵ | `assemble` + کلاس `Prompt` — مسیر تولیدی (روی سیم) |
| `src/lazarus/engine/compiler_runner.py` | :175 و :200 (import داخل تابع)؛ `assembler.assemble(match, blueprint, program)` در :185؛ `assembler.assemble_program(blueprint, program)` در :202 | مسیر dry-run: `render_prompt` (یک پرامپت چاپی) و `render_all` (جدول هزینه) |
| `src/lazarus/engine/test_runner.py` | :939–۹۴۷ (`assemble_program`)، :1014 و :1021 (`_component_contract` خصوصی)، :1048 (`assemble` با artifacts)، :1076–۱۰۸۰ (انتظار `AssemblyError`)، ثبت در :1714 | selftest آفلاین `test_assembler_offline` — قفل‌کنندهٔ رفتار: نام فایل، قواعد SQLAlchemy، عدم `/api/api/`، یکسانی نویسه‌ای قرارداد کامپوننت، EXTEND دوگانه، determinism، شکست روی آدرس حل‌ناشدنی |
| `tests/test_isa_contract.py` | :22 import؛ :79 `assembler._declaration(util, …)`؛ :94 `assembler._declaration(instruction, {}, {}, profiles.get())` | قرارداد `EMIT_UTIL` و fallback declaration |
| `tests/test_match_transparency.py` | :18 import؛ :64/:71 `_render_screen`؛ :153–۱۷۳ `_component_contract` (۴ سناریو) | قرارداد screen و ماتریس role/props کامپوننت |
| `tests/test_executor.py` | :10 و :143 (مستندات توصیفی) | برنامه‌های واقعی از طریق executor به اسمبلر می‌رسند |
| `tests/conftest.py` | :13 و :22–۲۹ | regex روی خروجی `_system` (`You write that one file: …`) — قرارداد متنی مستقیم |
| `tests/test_engine_selftest.py` | :27 | نام‌بردن `test_assembler_offline` در فهرست |
| `src/lazarus/engine/editor.py` | :191 و :325 | ارجاع مفهومی به دو رندر EXTEND (proof/extensibility) |
| `src/lazarus/engine/blueprint_engine.py` / `blueprint_stages.py` | :476 / :1102 | ارجاع مفهومی: quick-run برای compiler/assembler نامرئی است |
| `src/lazarus/engine/profiles/quick.py` | :12 | سند: «compiler, assembler and repair surfaces see exactly the contract they see for the standard profile» |

**این فایل چه چیزهایی را مصرف می‌کند (خروجی):** `isa.describe` (فقط برای fallbackهای :۷۱۹/:۸۵۹) و ماژول‌های `profiles/flask_react_sqlite` یا `profiles/quick` از طریق `profiles.get` — از پروفایل فقط `RULES` (۲۱ کلید از `global` تا `verify` در :252–۴۸۴)، `remap_sql`→`Remap(original/mapped/reason/changed)`، `slug` و `API_PREFIX="/api"` خوانده می‌شود. **کسانی که assembler صدا نمی‌زندشون:** هیچ — فایل هیچ ماژول دیگری از پروژه را import نمی‌کند (نه `lib`، نه `paths`، نه `core.config`) و کاملاً ورودی-محور است.

---
*مستند بر اساس خوانش کامل ۱۱۸۶ خط فایل در commit 00c699e (tag v5.13.3)؛ هیچ کدی تغییر نکرده و هیچ فایل موجودی ریپو ویرایش نشده است.*
