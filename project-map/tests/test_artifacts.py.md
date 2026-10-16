# مستند کامل فایل `tests/test_artifacts.py`

> تولیدشده در بازبینی عمیق ۴-عاملی LAZARUS · commit 00c699e · tag v5.13.3 · 2026-10-16

## ۱) شناسنامه

| ویژگی | مقدار |
|---|---|
| مسیر | `tests/test_artifacts.py` |
| تعداد خطوط واقعی | ۱۳۲ (خط ۱ تا ۱۳۲) |
| حجم | ۴۹۸۸ بایت |
| نوع فایل | Python — ماژول تست pytest، آفلاین و دیسک‌محور روی tmp_path |
| جایگاه در پکیج | لایهٔ تست ناحیهٔ C؛ قفل‌گرِ «یک خط» که `engine/paths.py` می‌کشد — قالب‌ها داخل پکیج و فقط‌خواندنی، artifactها بیرون از آن |
| نقش یک‌خطی | قفل‌کردن جایگاه artifactها: markdown کنار JSON خودش، عدم اشتراک دو پروژه، نوشتن‌نشدن داخل پکیج، امکان رد markdown، مقصد پیش‌فرض‌ها، بی‌اثرنشدن ذخیرهٔ JSON به خاطر markdown معیوب، و backup فایل خراب به‌جای جایگزینی بی‌صدا |

docstring (۱–۱۲): `engine/paths.py` «یک خط می‌کشد و دلیلش را می‌گوید» — چون site-packages نصب‌شده با pip فقط‌خواندنی است و دو پروژه نباید یک فایل را شریک شوند؛ شکستنش «هیچ‌نما» است: write می‌شکند، `OSError` بلعیده می‌شود و فایلی که به کاربر وعده داده شده صرفاً غایب است — «پس قانون تست می‌گیرد».

## ۲) جایگاه در معماری

این فایل در لایهٔ تست، لایهٔ Storage موتور را قفل می‌کند: `paths.py` (PACKAGE_DIR/TEMPLATE_DIR/`_workspace`/`artifact`/`template`) و دو نقطهٔ نوشتن `proposal_engine` — `save_proposal` (۱۴۱–۱۴۷: `atomic_write` JSON + تلاشِ markdown با بلعیدن `OSError`)، `markdown_path_for` (۱۲۵–۱۳۸: md مشتق از مسیر JSON، نه مسیر ثابت)، `load_proposal` (۸۸–۱۲۲: fallback به blank روی خرابی با `_keep_broken_copy` ۷۴–۸۵) و سه مسیر پیش‌فرض ماژولی (۴۲–۴۵: `PROPOSAL_PATH`/`MARKDOWN_PATH` از `paths.artifact` و `BLANK_PATH` از `paths.template`). فراخوان‌شده‌ها: فقط pytest/CI؛ هیچ چیز از src/tests آن را import نمی‌کند؛ مصرف‌کنندگان غیرمستقیم قراردادهایش `session` (save/load_proposal در هر چرخه) و `quick`/runnerها هستند. مالکیت مفهومی: تفکیک «قالبِ فقط‌خواندنی داخل پکیج» از «artifact نوشتنی بیرون پکیج»، ارجاع‌پذیری md به JSON خودش، و «JSON artifact است؛ markdown تسهیل‌گر». اجرا بدون شبکه و بدون AI؛ تنها IO واقعی روی tmp_path و خواندن دایرکتوری پکیج.

## ۳) وابستگی‌ها

| واردشده | از کجا | دقیقاً برای چه |
|---|---|---|
| `json` | stdlib (خط ۱۳) | پارس JSON ذخیره‌شده در تست read-only (۱۰۶) |
| `os` | stdlib (خط ۱۴) | `os.walk` و `os.path.join` در `_walk` (۱۱۰–۱۱۳) |
| `pytest` | pytest (خط ۱۶) | fixture `workspace` (۲۱) |
| `paths`, `proposal_engine` | `lazarus.engine` (خط ۱۸) | `paths._workspace` (monkeypatch در ۲۴)، `paths.PACKAGE_DIR` (۶۲، ۸۸، ۹۰)؛ `blank_proposal` (۳۵/۴۵/۴۷/۶۵/۷۳/۱۰۴)، `save_proposal` (۳۵/۵۰/۵۱/۶۵/۷۳/۱۰۴)، `load_proposal` (۱۲۷)، `PROPOSAL_PATH`/`MARKDOWN_PATH`/`BLANK_PATH` (۸۶–۹۰)، `render_markdown` (استاب ۱۰۲) |

## ۴) ثابت‌ها و متغیرهای سطح ماژول

| نام | نوع | مقدار/پیش‌فرض | نقش و اثر |
|---|---|---|---|
| (متغیر ماژولی) | — | — | **هیچ** — هیچ انتسابی در سطح ماژول نیست؛ فایل فقط import، یک fixture، یک helper و هفت تابع تست دارد |

## ۵) کلاس‌ها و توابع

### ۵.۱ fixture و helper

| نام (خط) | امضا | نقش |
|---|---|---|
| `workspace` (fixture، ۲۱–۲۵) | `(tmp_path, monkeypatch) -> tmp_path` | «فضای کار یک‌بارمصرف تا هیچ‌چیز به ~/.lazarus واقعی نزند»؛ `monkeypatch.setattr(paths, "_workspace", str(tmp_path))` — صفت ماژولی `_workspace` (paths.py:37) را مستقیماً عوض می‌کند، نه از مسیر عمومی `set_workspace` (البته مقدار `tmp_path` را برمی‌گرداند تا تست‌ها مسیرهای صریح بسازند |
| `_walk` (۱۰۹–۱۱۳) | `(root) -> generator[str]` | روی `os.walk(root)` همهٔ فایل‌ها را به‌جز پسوندهای `.pyc`/`.pyo` با مسیر کامل yield می‌کند — مبنای snapshot «پکیج دست‌نخورده» |

### ۵.۲ تست‌ها

| نام (خط) | سناریو | گام‌ها | assertهای کلیدی | چه قراردادی قفل می‌شود |
|---|---|---|---|---|
| `test_the_markdown_lands_beside_the_json` (۲۸) | نسخهٔ خوانا باید کنار JSON همان پروژه بنشیند (باگ قبلی: md همهٔ پروژه‌ها به یک فایل ثابت داخل پکیج، و آخرین build بقیه را بی‌صدا overwrite می‌کرد) | `target = workspace/"projects"/"a-shop"/"proposal.json"`؛ `save_proposal(blank_proposal(), str(target))` | `target.is_file()`؛ `(target.parent / "proposal.md").is_file()` | `markdown_path_for` (proposal_engine.py:137-138: پسوند JSON → `.md`) و ساخت والد توسط `atomic_write` — md از مسیر JSON مشتق می‌شود، نه مقصد ثابت |
| `test_two_projects_do_not_share_one_markdown_file` (۴۱) | دو پروژه نباید یک فایل md شریک شوند | دو مسیر `one`/`two`؛ دو blank با `project_brief.project_name` متفاوت («First Shop»/«Second Shop»)؛ دو `save_proposal` | `"First Shop" in (first.parent/"proposal.md").read_text("utf-8")` و `"Second Shop" in ...` | جداسازی per-project محتوای md — نه فقط وجود فایل؛ محتوای هر md به پروژهٔ خودش گره است |
| `test_nothing_is_written_into_the_package` (۵۷) | «چکی که باگ اصلی را می‌گرفت»: بعد از save، دایرکتوری پکیج دقیقاً همان قبلی باشد | `package = paths.PACKAGE_DIR`؛ `before = set(_walk(package))`؛ `save_proposal(blank, workspace/"p"/"proposal.json")`؛ snapshot دوم | `{p for p in _walk(package)} == before` | خطِ paths.py: قالب‌ها فقط‌خواندنی؛ هیچ ذخیره‌ای (حتی جانبی) به داخل `src/lazarus/engine/` نمی‌زند — کشفِ «write شکست و بلعیده شد» را به تغییر file-set پکیج گره می‌زند |
| `test_markdown_can_be_declined` (۷۱) | markdown می‌تواند رد شود | `save_proposal(blank, target, markdown=False)` | `target.is_file()`؛ `not (target.parent/"proposal.md").exists()` | پارامتر `markdown` در `save_proposal` (proposal_engine.py:141-147): شاخهٔ False فقط JSON |
| `test_the_default_paths_point_at_the_workspace` (۸۰) | پیش‌فرض‌های ماژولی در import از `paths.artifact` بسته شده‌اند — پیش‌فرضی که از `__file__` ساخته می‌شد داخل پکیج و فقط‌خواندنی می‌افتاد | حلقه روی `(PROPOSAL_PATH, MARKDOWN_PATH)`؛ سپس BLANK_PATH | `not default.startswith(paths.PACKAGE_DIR)` برای هر دو؛ `BLANK_PATH.startswith(paths.PACKAGE_DIR)` | سه‌گانهٔ proposal_engine.py:42-45: artifactها → workspace (paths.py:56-71)، قالب blank → `TEMPLATE_DIR` داخل پکیج (paths.py:27/74-76) — جهتِ هر سه قفل است |
| `test_a_read_only_destination_does_not_take_the_proposal_down` (۹۳) | markdown تسهیل‌گر است، JSON خودِ artifact؛ اگر رندر اول شکست، ذخیرهٔ دوم باید رخ داده باشد | `refuse(*_args, **_kw) -> raise OSError("read-only file system")`؛ `monkeypatch.setattr(proposal_engine, "render_markdown", refuse)`؛ `save_proposal(blank, target)` | `json.loads(target.read_text("utf-8"))["schema_version"] == 2` | بلعیدن `OSError` در proposal_engine.py:144-147 — شکست md نباید ذخیرهٔ JSON را پایین بکشد؛ خروجی از مسیر موفق، JSON کامل با schema_version=2 است |
| `test_a_corrupt_proposal_is_backed_up_not_silently_replaced` (۱۱۶) | پروپوزال خراب سند کاربر است (پاسخ‌ها، فلگ تأیید، گذرِ پولی مدل): به‌جای جایگزینی بی‌صدا، بایت‌ها کنار فایل خوانا بمانند | `target.parent.mkdir(parents=True)`؛ `target.write_text("{this is not json")`؛ `data = load_proposal(str(target))` | `data["schema_version"] == 2` (fallback به blank)؛ `proposal.json.broken` در همان پوشه هست؛ محتوای آن دقیقاً `"{this is not json"` | `_keep_broken_copy` (proposal_engine.py:74-85) + شاخهٔ `json.JSONDecodeError` (۹۵-۹۷): load خراب → backup با پسوند `.broken` → blank؛ الگوی همان `config.py` |

### ۵.۳ جدول صفت‌ها

کلاس و جانشین در این فایل وجود ندارد؛ تنها دو تابع زیرساختی (`workspace` و `_walk`) در ۵.۱ کامل شدند. استاب تنها یک تابع است (`render_markdown → refuse`) و قراردادش فقط «raise OSError» است.

## ۶) پوشش ترتیبی فایل

| خطوط | چه چیزی هست | چرا لازم است |
|---|---|---|
| ۱–۱۲ | docstring ماژول | فلسفهٔ paths.py + چرا شکستنِ قانون «هیچ‌نما» است |
| ۱۳–۱۴ | `import json`/`os` | پارس خروجی و walk |
| ۱۶ | `import pytest` | fixture |
| ۱۸ | import موتور | دو ماژول زیر آزمون |
| ۲۱–۲۵ | fixture `workspace` | هدایت `_workspace` به tmp؛ بدون دخالت workspace واقعی |
| ۲۸–۳۸ | تست md کنار JSON | مشتق‌شدن md از مسیر JSON |
| ۴۱–۵۴ | تست عدم اشتراک دو پروژه | محتوای متمایز هر md |
| ۵۷–۶۸ | تست دست‌نخوردگی پکیج | snapshot file-set قبل/بعد |
| ۷۱–۷۷ | تست رد markdown | شاخهٔ markdown=False |
| ۸۰–۹۰ | تست پیش‌فرض‌ها | جهت سه مسیر پیش‌فرض ماژولی |
| ۹۳–۱۰۶ | تست مقصد فقط‌خواندنی | بقای JSON با render_markdown معیوب |
| ۱۰۹–۱۱۳ | `_walk` | yield فایل‌های غیر .pyc/.pyo |
| ۱۱۶–۱۳۲ | تست backup خراب | `.broken` با بایت‌های عیناً حفظ‌شده |

پوشش ۱ تا ۱۳۲ بدون شکاف.

## ۷) بازبینی سخت‌گیرانه

1. **خط ۶۳/۶۸ (snapshot با فیلتر ناقص):** `_walk` فقط `.pyc`/`.pyo` را حذف می‌کند؛ اگر میان دو snapshot فایل غیر-pyc دیگری در پکیج تغییری کند (مثلاً `.pyc~`، خروجی ابزارهای دیگر، یا فایل موقت کامپایلر با پسوند دیگر)، تست قرمز می‌شود بی‌ربط به save؛ در جهتی که خطرناک است (save داخل پکیج با پسوند غریب) هم سبز می‌ماند — احتمال هر دو کم، اما فیلتر محتوایی (mtime/size) نبودِ مسیر مطلق‌تر بود.
2. **خط ۱۱۶–۱۳۲ (فقط شاخهٔ JSONDecodeError):** از سه شاخهٔ fallback در `load_proposal` فقط خرابی JSON تست شده؛ `FileNotFoundError → blank` بدون backup (proposal_engine.py:93-94) و ساختار dict بدون کلید `project_proposal` (۹۹-۱۰۱) اینجا قفل نیستند — backup رخ ندادن برای «فایل غایب» هم یک قرارداد است که پوشش ندارد.
3. **خط ۷۹–۸۵ (بلعیدن OSError در `_keep_broken_copy`):** اگر خودِ backup شکست بخورد (دیسک پر/دسترسی)، بایت‌های خراب بی‌ردپا از دست می‌روند و `load_proposal` به blank می‌رود؛ تست این مسیر را ندارد و کد ریسکش را در خود دارد.
4. **خط ۲۴ (میان‌بُر خصوصی):** fixture `_workspace` را مستقیم می‌نویسد نه از `set_workspace`؛ اگر روزی paths.py وضعیت داخلی را به جای دیگری ببرد (مثل cache)، تست بی‌اثر می‌شود؛ همچنین چون `PROPOSAL_PATH`/`MARKDOWN_PATH` هنگام import از workspace اصلی بسته شده‌اند، این fixture پیش‌فرض‌های ماژولی را عوض نمی‌کند (تست ۸۰ همین را قفل می‌کند — رفتار مستندشده اما ظریف).
5. **خط ۱۰۶ (assert تک‌کلیدی):** فقط `schema_version==2` سنجیده می‌شود؛ اینکه کل محتوای blank سالم ذخیره شده (مثلاً `project_proposal` موجود) قفل نیست.
6. **خط ۴۱–۵۴ (بدون پاک‌سازی بین دو save):** هر دو save به مسیرهای جدا می‌روند؛ هم‌زمانی یک مسیر برای هر دو پروژه (یعنی overwrite عمدی) صریحاً تست نشده — رفتار overwrite مجاز و بی‌صدا می‌ماند (قرارداد atomic_write).
7. TODO / ریسک امنیتی / کد مرده: **یافت نشد** (فایل به هیچ مسیر واقعی خارج از tmp نمی‌نویسد؛ خواندن PACKAGE_DIR فقط مقایسهٔ مسیر است).

## ۸) اتصال‌ها

**چه چیزهایی این فایل را مصرف می‌کنند؟** با Grep در `src/` و `tests/`: هیچ فایلی `test_artifacts` را import یا ارجاع نمی‌کند؛ اجرا از طریق pytest/CI. مصرف‌کنندگان رفتاریِ همان قرارداد: `session.py` (save/load_proposal در هر چرخه)، `blueprint_runner`/`compiler_runner`/`proposal_runner` (مسیرهای پیش‌فرض).

**این فایل چه چیزهایی را مصرف می‌کند؟**
- `src/lazarus/engine/paths.py` — `PACKAGE_DIR` (۲۴)، `TEMPLATE_DIR` (۲۷)، `_workspace` (۳۷؛ هدف monkeypatch)، `artifact` (۵۶–۷۱)، `template` (۷۴–۷۶)، docstring خطوط ۵۸–۶۹ که توجیهِ بسته‌شدنِ پیش‌فرض‌ها در import time است.
- `src/lazarus/engine/proposal_engine.py` — مسیرهای پیش‌فرض ۴۲–۴۵، `blank_proposal` (۶۹–۷۱)، `_keep_broken_copy` (۷۴–۸۵)، `load_proposal` (۸۸–۱۲۲)، `markdown_path_for` (۱۲۵–۱۳۸)، `save_proposal` (۱۴۱–۱۴۷)، `render_markdown` (۱۳۹۶؛ هدف استاب)، و `lib.atomic_write` (ساخت والد و نوشتن اتمی).
- هم‌خانواده: `test_migration.py`/`test_config.py` (الگوی `.broken` مشترک با config.py) و `test_quick_stage_notes.py`/`test_fast_mode_fc.py` که `save_proposal`/`load_proposal` را در سطح بالاتر مصرف می‌کنند.
