# مستند کامل فایل `src/lazarus/modules/projects.py`

> تولیدشده در بازبینی عمیق ۴-عاملی LAZARUS · commit 00c699e · tag v5.13.3 · 2026-10-16

## ۱) شناسنامه

| ویژگی | مقدار |
|---|---|
| مسیر کامل | `src/lazarus/modules/projects.py` |
| تعداد خطوط واقعی | ۲۳۵ |
| نوع فایل | Python (ماژول کتابخانه‌ای؛ بدون اجرای مستقیم) |
| جایگاه در پکیج | `lazarus.modules` — زیرِ `session.py` و کنار `executor.py`/`toolchain.py` که همه state-خوانِ آن هستند |
| نقش یک‌خطی | نقشهٔ محل سکونت پروژه روی دیسک: slug پایدار از نام، ساختار دایرکتوری `~/.lazarus/projects/<slug>/`، متادیتای `project.json`، نشانگر پروژهٔ جاری (`.current`) و دو کمک‌تابع JSON اتمی مشترک (`write_json`/`read_json`) |

چیدمانی که این ماژول مالکیت می‌کند (docstring خط ۹–۱۳):

```
~/.lazarus/projects/<slug>/
    project.json     slug, نام نمایشی, زمان ساخته‌شدن
    session.json     وضعیت گفت‌وگو (مالک: modules.session)
    engine/          proposal.json, blueprint.json, program.json
    src/             درخت پروژهٔ تولیدی — ریشهٔ Editor
```

## ۲) جایگاه در معماری

این ماژول پایین‌ترین لایهٔ state در `modules` است و هیچ چیزی از `modules` دیگر import نمی‌کند (فقط `engine.paths`) — به همین دلیل بقیهٔ ماژول‌ها آن را بدون ترس از چرخه import می‌کنند (`toolchain.py:235` با کامنت صریح «projects imports nothing from here»). در پایپ‌لاین، `session._begin` با `projects.get(config, message)` پروژه را می‌سازد و با `projects.set_current` آن را جاری می‌کند (`session.py:517-518`)؛ بعد از آن `session.py:312/322` وضعیت گفت‌وگو را در `session.json` می‌نویسد و `executor.py:421/427` و `toolchain.py` و `quickbuild.py` و `repair.py:478` وضعیت engine را در `engine/program.json` می‌خوانند/می‌نویسند — همگی از طریق همین ماژول. `Project.activate()` با `paths.set_workspace` فضای‌کاری global موتور را به `engine/` این پروژه اشاره می‌دهد تا توابع stage بدون ردکردن دستی مسیر، در جای درست بنویسند. لایهٔ وب (`web/app.py`) مستقیماً این ماژول را import نمی‌کند و همیشه از طریق `session` به آن می‌رسد؛ `projects.load` با گشت round-trip روی slug (خط ۱۸۴) یکی از گیت‌های مسیر-تراژرسی لایهٔ وب است (`docs/reviews/zone-4.md:94`).

## ۳) وابستگی‌ها

| واردشده | از کجا | دقیقاً برای چه |
|---|---|---|
| `annotations` (from __future__) | stdlib | ارزیابی دیرهنگام annotationها (`Project \| None` در خط ۱۸۲/۲۰۵) |
| `hashlib` | stdlib (خط ۲۲) | هش sha1 از نام برای fallback اسلاگ وقتی نام ASCII نمی‌دهد (خط ۵۵) |
| `json` | stdlib (خط ۲۳) | `json.loads` در `_read_meta`/`read_json` و `json.dumps` در `write_json` |
| `re` | stdlib (خط ۲۴) | پاک‌سازی نام به `[a-z0-9-]` در `slugify` (خط ۵۳) |
| `time` | stdlib (خط ۲۵) | `time.time()` برای فیلد `created` متادیتا (خط ۱۱۸) |
| `Path` (از `pathlib`) | stdlib (خط ۲۶) | همهٔ مسیرها: `root`، `projects_dir`، tmp files |
| `paths` | `..engine` (خط ۲۸) | فقط `paths.set_workspace` در `activate` (خط ۱۵۲) — تنها اتصال این ماژول به موتور |

هیچ importی از `modules` دیگر وجود ندارد (خوانا در خود فایل) — و کامنت‌های `toolchain.py:235/501/556/661` («local: projects imports nothing from here») این عدم-وابستگی را به‌عنوان قرارداد شکستن چرخهٔ import ثبت کرده‌اند.

## ۴) ثابت‌ها و متغیرهای سطح ماژول

| نام | نوع | مقدار/پیش‌فرض | نقش و اثر |
|---|---|---|---|
| `PROJECTS_DIRNAME` | `str` | `"projects"` (خط ۳۰) | نام پوشهٔ ریشهٔ همهٔ پروژه‌ها زیر `config.base_dir`؛ مصرف در `projects_dir` (۱۷۲، ۱۹۸، ۲۰۷) و در تست‌ها (`tests/test_artifacts.py:34` انتظار `workspace/projects/a-shop` را دارد) |
| `CURRENT_POINTER` | `str` | `".current"` (خط ۳۱) | نام فایل نشانگر «پروژه‌ای که چت درباره‌اش حرف می‌زند»؛ محتوایش فقط slug است؛ فایل tmp آن `.current.tmp` (خط ۲۰۰) |
| `_SLUG_MAX` | `int` | `48` (خط ۳۳) | سقف طول اسلاگ؛ برش پس از پاک‌سازی و قبل از یک `strip("-")` دیگر (خط ۵۳) تا برش به خط تیرهٔ انتهایی ختم نشود |
| `_RESERVED` | `set[str]` | `{"con","prn","aux","nul","clock$"}` ∪ `com1..com9` ∪ `lpt1..lpt9` (خط ۳۶–۳۸) | نام‌هایی که ویندوز برای دایرکتوری رد می‌کند فارغ از فایل‌سیستم؛ در `slugify` (خط ۵۴) چنین اسلاگی به مسیر هش می‌رود. نکته: `clock$` با `$` هرگز از خط ۵۳ بیرون نمی‌آید (غیر `a-z0-9`) — عضو دفاعی/غیرقابل‌رسیدن |

متغیر سطح ماژول mutable وجود ندارد؛ کل state از طریق آرگومان `config` و دیسک عبور می‌کند.

## ۵) کلاس‌ها و توابع

### تابع `slugify(name: str) -> str` (خط ۴۱–۵۷)

اسلاگ دایرکتوری ASCII از نام پروژه، **پایدار** (نام یکسان → اسلاگ یکسان).
ورودی: `name` (نام نمایشی؛ می‌تواند فارسی/خالی باشد). خروجی: اسلاگ `a-z0-9-` با طول ≤۴۸. raises نمی‌دهد.
منطق گام‌به‌گام:
1. `text = (name or "").strip().lower()` — `None` هم امن.
2. `re.sub(r"[^a-z0-9]+", "-", text)` سپس `strip("-")`، برش به `_SLUG_MAX` و دوباره `strip("-")` (برش ممکن است به `-` ختم شود). **فارسی زنده می‌ماند اگر فیلتر naive باشد** (`str.isalnum` برای «فروشگاه» True است) — و این اسلاگ بعداً `cwd` هم `npm` و `pip` می‌شود؛ مسیر غیر-ASCII آن‌جاست که خراب می‌شود (docstring ۴۴–۴۸). پس قاعده: «اسلاگ ASCII است یا هش».
3. اگر `not slug` (مثلاً نام تمام-فارسی) یا `slug in _RESERVED`:
   `digest = sha1(name).hexdigest()[:8]` (روی نام **اصلی**، نه lowered — ثبات با نسخه‌بعدی نام)؛
   اسلاگ خالی → `f"site-{digest}"`؛ رزرو → `f"{slug}-{digest}"` (مثلاً `con-a1b2c3d4`).
اثر قراردادی: «همان سایت را دو بار بخواه → همان پروژه را پس بگیر، نه پروژهٔ خالی دوم» (docstring ۴۸–۵۱). مصرف: `get` (۱۷۷)، `load` (۱۸۴) و به‌طور غیرمستقیم `test_isa_contract.py:82` (اسم `slugify` در سند ISA باید بماند).

### کلاس `Project` (خط ۶۰–۱۶۶)

> One project's directories. «ساختِ این شیء دیسک را لمس نمی‌کند» — خلق شیء ارزان و بدون IO است؛ IO فقط در `create`/`activate`/متادیتا.

#### صفات و properties (جدول)

| عضو | نوع | مقدار/محاسبه | نقش |
|---|---|---|---|
| `root` | `Path` | `Path(root)` (خط ۶۴) | ریشهٔ پروژه؛ همهٔ مسیرهای دیگر نسبی به این |
| `slug` | `str` | `self.root.name` (خط ۶۵) | اسلاگ = نام پوشهٔ ریشه (نه ذخیره‌شده؛ از دیسک-نام استخراج می‌شود) |
| `_name` | `str` (private) | آرگومان `name` یا `""` | کش نام نمایشی؛ lazy از متادیتا پر می‌شود (۱۰۰–۱۰۴) |
| `engine_dir` | property → `Path` | `root/"engine"` (۷۰–۷۲) | محل artifacts موتور؛ target `set_workspace` |
| `src` | property → `Path` | `root/"src"` (۷۴–۷۷) | «ریشهٔ Editor: هرچه مدل می‌نویسد زیر همین» — مصرف‌کنندهٔ اصلی: `Repair.__init__` (`repair.py:132`) و `Editor` |
| `session_path` | property → `Path` | `root/"session.json"` (۷۹–۸۱) | وضعیت گفت‌وگو؛ مالک واقعی `modules.session` |
| `meta_path` | property → `Path` | `root/"project.json"` (۸۳–۸۵) | متادیتا؛ مبنای `exists()` |
| `proposal_path` | property → `Path` | `engine_dir/"proposal.json"` (۸۷–۸۹) | خروجی مرحلهٔ proposal |
| `blueprint_path` | property → `Path` | `engine_dir/"blueprint.json"` (۹۱–۹۳) | خروجی مرحلهٔ blueprint |
| `program_path` | property → `Path` | `engine_dir/"program.json"` (۹۵–۹۷) | برنامهٔ نهایی + stateهای repair/manifest؛ پرخواننده‌ترین مسیر ماژول (`executor.py:421/427`، `toolchain.py:236/439/772/825`، `session.py:862/922/1350`، `quickbuild.py:157`، `repair.py:478`) |
| `name` | property → `str` (۹۹–۱۰۴) | `self._name`؛ اگر خالی: از `_read_meta()["name"]` وگرنه `slug` — **getter با side effect** (خواندن دیسک + نوشتن کش) | نام نمایشی؛ fallback اسلاگ وقتی متادیتا ذخیره نشده |

#### متدها

**`__init__(self, root: Path, *, name: str = "") -> None`** (خط ۶۳–۶۶)
فقط انتساب: `root` به Path، `slug` از نام پوشه، `_name`. هیچ IO، هیچ raise. کلید طراحی: «Creating this does not touch the disk».

**`create(self, *, name: str = "") -> "Project"`** (خط ۱۰۸–۱۲۰)
ساخت دایرکتوری‌ها؛ idempotent. ۱. `engine_dir.mkdir(parents=True, exist_ok=True)`؛ ۲. `src.mkdir(...)`؛ ۳. اگر `name` داده شد `_name` به‌روز (فقط حافظه)؛ ۴. اگر `meta_path` **وجود نداشت**: `_write_meta({"slug": slug, "name": _name or slug, "created": time.time()})` — متادیتای موجود هرگز بازنویسی نمی‌شود (زمانِ ساخته‌شدن و نام قبلی حفظ می‌ماند). ۵. `return self` (زنجیره‌پذیر: `get` همین را استفاده می‌کند).
نکته: اگر پروژه از قبل متادیتا داشته باشد و `name` جدید بدهی، `_name` در حافظه عوض می‌شود ولی دیسک نه (برای تغییر دائمی `set_name` جدا است).

**`exists(self) -> bool`** (خط ۱۲۲–۱۲۳)
`self.meta_path.exists()` — تعریف «پروژه موجود» = وجود `project.json`؛ پوشهٔ خالی/نیمه‌ساخته پروژه به‌حساب نمی‌آید. مبنای `load` (۱۸۷).

**`set_name(self, name: str) -> None`** (خط ۱۲۵–۱۳۹)
ثبت نام نمایشی بدون دست‌زدن به slug. ۱. اگر `not name` یا برابر `_name` فعلی: بی‌عمل (return). ۲. `_name = name`؛ ۳. `meta = self._read_meta()`؛ ۴. `meta["name"] = name`؛ ۵. `_write_meta(meta)` — read-modify-write بدون قفل.
چرا فقط label: slug هنگام ساخت دایرکتوری قفل شده، **قبل از اینکه کسی نام پروژه را بداند** (نام با proposal می‌رسد، چند دقیقه و یک مرحله API بعد)؛ تغییر نام پوشه همهٔ مسیرهای باز را نامعتبر می‌کرد (docstring ۱۲۸–۱۳۳).

**`activate(self) -> "Project"`** (خط ۱۴۱–۱۵۳)
اشاره‌دادن مسیرهای artifact موتور به این پروژه. ۱. `engine_dir.mkdir(parents=True, exist_ok=True)` (side effect: هر activate دایرکتوری را تضمین می‌کند)؛ ۲. `paths.set_workspace(str(self.engine_dir))` — **state global پروسه**؛ ۳. `return self`.
docstring (۱۴۴–۱۴۹) قرارداد را می‌بندد: `paths.artifact()` در لحظهٔ فراخوانی خوانده می‌شود، پس هم فراخوان‌های مسیر-صریح و هم معدود پیش‌فرض‌های سطح-ماژولِ bind-شده در import درست کار می‌کنند — و «همین است که همهٔ فراخوان‌ها مسیر را صریح می‌گذرانند» (همان دلیل: workspace global است و قابل اعتماد نیست).

**`_read_meta(self) -> dict`** (خط ۱۵۵–۱۶۰)
`json.loads(meta_path.read_text("utf-8"))`؛ `OSError`/`JSONDecodeError` → `{}`؛ نتیجهٔ غیر-dict → `{}`. متحمل و بدون raise.

**`_write_meta(self, data: dict) -> None`** (خط ۱۶۲–۱۶۳)
یک‌خطی: `write_json(self.meta_path, data)` — نوشتن از مسیر مشترک اتمی ماژول.

**`__repr__(self) -> str`** (خط ۱۶۵–۱۶۶)
`f"Project({self.slug!r})"` — فقط slug؛ برای لاگ.

### توابع سطح ماژول

**`projects_dir(config) -> Path`** (خط ۱۷۱–۱۷۲)
`Path(config.base_dir) / PROJECTS_DIRNAME`. ورودی: هر شیئی با `.base_dir` (قرارداد duck-typing؛ تست `test_executor.py:24` FakeConfig می‌سازد). ریشهٔ مشترک همهٔ مسیرهای ماژول.

**`get(config, name: str) -> Project`** (خط ۱۷۵–۱۷۹)
«پروژهٔ یک نام نمایشی؛ اگر نبود ساخته می‌شود.» ۱. `slug = slugify(name)`؛ ۲. `Project(projects_dir(config)/slug, name=name)`؛ ۳. `project.create(name=name)` — یعنی `get` **دیسک را می‌نویسد** (ساخت دایرکتوری + متادیتای اول). مصرف اصلی: `session._begin` (`session.py:517`) با کل پیام اول چت به‌عنوان `name`، و تمام fixtureهای تست (`test_session.py:404` به بعد، `test_executor.py:34`، `test_stop_signal.py:283`، `test_retry_visibility.py:289`).

**`load(config, slug: str) -> Project | None`** (خط ۱۸۲–۱۸۷)
«پروژهٔ موجود بر اساس slug، یا None. هر چیزی جز slug را رد می‌کند.» گیت: `if not slug or slug != slugify(slug): return None` — گشت round-trip: ورودی باید **خروجیِ** slugify خودش باشد؛ یعنی `"../x"`، `"a/b"`، `"A Shop"` (حروف بزرگ)، `"con"` (به هش می‌رود) همه رد می‌شوند → هیچ مسیر پوشه‌ای از بیرون قابل‌تزریق نیست. سپس `Project(...)` و `exists()`؛ بدون متادیتا → None.
مصرف: `current` (۲۱۲) و از آنجا `session.py:302` (بازیابی پروژهٔ جاری در هر درخواست چت)؛ نقطهٔ contact با ورودیِ وب.

**`set_current(config, project: Project) -> None`** (خط ۱۹۰–۲۰۲)
به‌خاطرسپاری پروژه‌ای که چت درباره‌اش حرف می‌زند — «فایل نشانگر، نه کلید config» چون `config.data` از thread درخواستِ صفحهٔ settings نوشته می‌شود در حالی که thread بیلد در جریان است و «اسلاگ ارزش ریسک read-modify-write را ندارد» (docstring ۱۹۴–۱۹۷). گام‌ها: ۱. `base.mkdir(parents=True, exist_ok=True)`؛ ۲. نوشتن slug در `base/.current.tmp` (`write_text(project.slug, "utf-8")`)؛ ۳. `tmp.replace(base/".current")` — جایگزینی اتمی.
نکته: نام tmp **ثابت** است (`.current.tmp`) — دو `set_current` هم‌زمان روی یک tmp می‌نویسند (بخش ۷).

**`current(config) -> Project | None`** (خط ۲۰۵–۲۱۲)
«پروژه‌ای که چت درباره‌اش حرف می‌زند، یا None در نصب تازه.» خواندن `.current`؛ `OSError` (از جمله نبود فایل) → None؛ وگرنه `load(config, slug.strip())` — پس خروجی همیشه از گیت round-trip گذر کرده یا None است. مصرف: `session.py:302`.

**`write_json(path, data) -> None`** (خط ۲۱۵–۲۲۷)
نوشتن اتمی JSON، مشترک بین ماژول‌های state-دار. قرارداد (docstring ۲۱۸–۲۲۲): مثل `core.config.save` و نویسنده‌های engine — «بیلدی که وسط نوشتن بمیرد نباید نیمه‌نوشتهٔ session یا program بگذارد، چون درخواست بعدی آن را می‌خواند و resume شکست می‌خورد». گام‌ها: ۱. `path = Path(path)`؛ ۲. `parent.mkdir(parents=True, exist_ok=True)`؛ ۳. `tmp = path.with_suffix(path.suffix + ".tmp")` (مثلاً `program.json.tmp`)؛ ۴. `tmp.write_text(json.dumps(data, indent=2, ensure_ascii=False), "utf-8")` — `ensure_ascii=False` یعنی متن فارسی مستقیم در فایل (قابل خواندن برای دیباگ)؛ ۵. `tmp.replace(path)` — اتمی روی همان فایل‌سیستم.
مصرف‌کنندگان: `_write_meta`، `session.py:322`، `executor.py:427`، `runtime.py:257`، `toolchain.py:443/539/584/776/831`.

**`read_json(path, default=None)`** (خط ۲۳۰–۲۳۵)
`json.loads(Path(path).read_text("utf-8"))`؛ `OSError`/`JSONDecodeError` → `default`. «JSON از دیسک، یا default اگر غایب یا خراب است.» نکتهٔ قراردادی: نبود و خرابی تفکیک نمی‌شوند؛ فراخوان‌ها با `default={}` یا `default=None` معنای خودشان را می‌سازند (مثلاً `repair.py:478-479` بعدش `or {}` می‌گذارد).
مصرف‌کنندگان: `_read_meta` (via `json.loads` مستقیم — نه)، `session.py:312/862/922/1350`، `executor.py:421`، `runtime.py:332/591`، `quickbuild.py:157-159`، `toolchain.py:236/439/517/563/772/825`، `repair.py:478`.

## ۶) پوشش ترتیبی فایل

| خطوط | چه چیزی هست | چرا لازم است |
|---|---|---|
| ۱–۱۸ | docstring ماژول: چیدمان چهارگانهٔ `~/.lazarus/projects/<slug>/` و نقش `activate()` | قرارداد چیدمانی کل CMS؛ تفکیک پروژه‌ها (قبلاً یک دایرکتوری مشترک بین هرچه در حال build بود) |
| ۲۰–۲۶ | `from __future__` + importهای stdlib (`hashlib`, `json`, `re`, `time`, `Path`) | پایهٔ اسلاگ‌سازی، JSON، regex، زمان، مسیر |
| ۲۸ | `from ..engine import paths` | تنها اتصال به موتور: `set_workspace` |
| ۳۰–۳۱ | `PROJECTS_DIRNAME`، `CURRENT_POINTER` | دو نام کانونی چیدمان |
| ۳۳ | `_SLUG_MAX = 48` | سقف طول اسلاگ |
| ۳۵–۳۸ | `_RESERVED` (CON/PRN/AUX/NUL/CLOCK$ + COM1-9 + LPT1-9) | سازگاری با نام‌های رزرو ویندوز |
| ۴۱–۵۷ | `slugify` | اسلاگ ASCII پایدار + fallback هش؛ پایهٔ idempotency پروژه و گیت مسیر |
| ۶۰–۶۶ | سر کلاس `Project` + `__init__` | شیء سبک بدون IO؛ slug از نام پوشه |
| ۶۸–۹۷ | هفت property چیدمان (`engine_dir`, `src`, `session_path`, `meta_path`, `proposal_path`, `blueprint_path`, `program_path`) | تک‌مرجع مسیرها؛ بدون آن هر ماژول مسیرها را از حفظ تکرار می‌کرد |
| ۹۹–۱۰۴ | `name` property | نام نمایشی با lazy-load از متادیتا و fallback اسلاگ |
| ۱۰۶–۱۲۰ | `create` | ساخت idempotent دایرکتوری‌ها + متادیتای اولِ فقط-اگر-نیست |
| ۱۲۲–۱۲۳ | `exists` | تعریف «موجود» = وجود project.json |
| ۱۲۵–۱۳۹ | `set_name` | تغییر فقط-برچسب؛ روایت چرا slug تغییر نمی‌کند |
| ۱۴۱–۱۵۳ | `activate` | `set_workspace` به engine/ پروژه + تضمین دایرکتوری |
| ۱۵۵–۱۶۳ | `_read_meta` / `_write_meta` | خواندن متحمل / نوشتن اتمی متادیتا |
| ۱۶۵–۱۶۶ | `__repr__` | نمایش لاگ‌پسند |
| ۱۶۹–۱۷۲ | `projects_dir` | ریشهٔ مشترک از `config.base_dir` |
| ۱۷۵–۱۷۹ | `get` | find-or-create با نام نمایشی (دیسک می‌نویسد) |
| ۱۸۲–۱۸۷ | `load` | خوانندهٔ امن slug-only با گیت round-trip |
| ۱۹۰–۲۰۲ | `set_current` | نشانگر `.current` با tmp+replace اتمی |
| ۲۰۵–۲۱۲ | `current` | خواندن نشانگر → `load` |
| ۲۱۵–۲۲۷ | `write_json` | نوشتن اتمی JSON مشترک (`indent=2, ensure_ascii=False`) |
| ۲۳۰–۲۳۵ | `read_json` | خواندن JSON متحمل با default |

پوشش: خط ۱ تا ۲۳۵، بدون شکاف.

## ۷) بازبینی سخت‌گیرانه

1. **projects.py:200–202 — tmp با نام ثابت در `set_current`:** دو درخواست هم‌زمان (دو کاربر/دو تب) هر دو در `.current.tmp` می‌نویسند؛ interleave ممکن است باعث `FileNotFoundError` در `tmp.replace` شود (tmp را thread دیگر replace کرده) یا برنده‌ی آخر باشد. docstring (۱۹۴–۱۹۷) ریسک read-modify-write را با انتخاب pointer حل می‌کند اما tmp-مشترک خودش ریسک دیگری است؛ tmp یکتا (pid/uuid) کفایت می‌کرد. لبهٔ خطای کم‌احتمال اما واقعی.
2. **projects.py:151–152 — `activate` state global پروسه را تغییر می‌دهد:** `paths.set_workspace` global است؛ دو بیلد هم‌زمان در یک پروسه (job threads) workspace یکدیگر را بازنویسی می‌کنند. docstring خودش می‌گوید فراخوان‌ها مسیر را صریح می‌گذرانند «rather than trusting them» — یعنی mitigation شناخته‌شده است ولی در این فایل enforce نمی‌شود؛ هر فراخوانِ آینده‌ای که به `paths.artifact()` اتکا کند ریسک رقابت دارد. ریسک معماری (مستند در docstring، بدون گارد کد).
3. **projects.py:108–120 — `create(name=...)` نام جدید را ذخیره نمی‌کند:** اگر متادیتا از قبل باشد، `name` پاس‌شده فقط `_name` حافظه را عوض می‌کند و دیسک کهنه می‌ماند؛ فراخوانی بعدیِ `load()` + `name` property نام قدیمی را برمی‌گرداند. `session._begin` با کل پیام اول به‌عنوان name صدا می‌زند (`session.py:517`) — در تمرین بعداً `set_name` با نام proposal اصلاح می‌شود، اما ناهمگونی حافظه/دیسک بین دو لحظه واقعی است. ناسازگاری خفیف.
4. **projects.py:134–139 — `set_name` read-modify-write بدون قفل:** rename هم‌زمان با `create` اولِ پروژه‌ای دیگر روی همان فایل نمی‌افتد (هر پروژه متادیتای خودش را دارد) اما rename هم‌زمانِ دوتایی آخرین‌نویس برنده است؛ فیلدهای آیندهٔ متادیتا در این الگو در معرض گم‌شدن‌اند. جزئی.
5. **projects.py:36 — عضو غیرقابل‌رسیدن `clock$`:** پس از خط ۵۳ هیچ `$`ی در slug نمی‌ماند؛ membership check (۵۴) هرگز آن را نمی‌بیند. دفاع بی‌ضرر اما مرده.
6. **projects.py:53 — برش ۴۸ نویسه می‌تواند دو نام متمایز را هم‌اسلاگ کند:** دو نام ASCII که در ۴۸ نویسهٔ اول یکسان‌اند → همان دایرکتوری؛ با «قاعدهٔ پایداری» (نام یکسان → پروژهٔ همان) سازگار است و رفتار find-or-create عمدی است، اما هیچ هشدار برخوردی وجود ندارد؛ کاربر دو پروژهٔ متفاوت با پیشوند مشترک بلند را ادغام‌شده می‌بیند. لبهٔ محصولی.
7. **projects.py:226 — `write_json` بدون `fsync`:** `replace` اتمی است ولی برق/کرش سطح OS می‌تواند فایل tmp یا مقصد را پس از rename خالی بگذارد (برخی فایل‌سیستم‌ها). docstring فقط «نیمه‌نوشتهٔ منطقی» را پوشش می‌دهد؛ برای session/program که resume بر آن سوار است، fsync قبل از replace محکم‌تر بود. ملاحظاتی (همین الگو در کل ریپو رایج است).
8. **projects.py:230–235 — `read_json` نبود و خرابی را یکی می‌کند:** فراخوان نمی‌تواند بفهمد فایل غایب است یا خراب؛ برای `session.json` خراب، resume بی‌صدا از صفر شروع می‌شود و دادهٔ گفت‌وگوی کاربر بی‌هشدار می‌رود. انتخاب طراحیِ متحمل اما با هزینهٔ diagnosability.
9. **projects.py:100–104 — getter با side effect:** `name` در اولین خوانش دیسک می‌خواند و `_name` را می‌نویسد؛ اگر متادیتا بین دو خوانش عوض شود، مقدار کش‌شده می‌ماند. رفتاری قابل‌درک ولی قراردادش فقط در docstring یک‌خطی است. جزئی.
10. **TODO/FIXME در کد:** یافت نشد.

## ۸) اتصال‌ها

**چه کسانی این فایل را مصرف می‌کنند** (Grep در `src/` و `tests/`):
- `src/lazarus/modules/session.py:302` (`projects.current`)، `:312/:322` (`read_json/write_json` روی `session_path`)، `:517-518` (`get` + `set_current` در `_begin`)، `:862/:922/:1350` (`read_json` روی program/manifest).
- `src/lazarus/modules/executor.py:421` (`read_json`)، `:427` (`write_json` برنامه).
- `src/lazarus/modules/toolchain.py:235-236` (helper خواندن program؛ کامنت «local: projects imports nothing from here»)، `:439/:443`، `:501/:517/:539` (manifest publish)، `:556/:563/:584` (prune manifest)، `:661/:772/:776`، `:825/:831` (ثبت `program["repairs"]`).
- `src/lazarus/modules/quickbuild.py:157-159` (خواندن program/blueprint/proposal).
- `src/lazarus/modules/runtime.py:257` (`write_json` pidfile)، `:332/:591` (`read_json` pidfile).
- `src/lazarus/modules/repair.py:478` (`read_json(program_path)` در `_instruction_for`).
- `src/lazarus/modules/__init__.py:18` — docstring پکیج: هزینهٔ import آن به‌ازای هر ماژول با import تنبل `projects` مقایسه می‌شود (projects در شمار ماژول‌های «سنگین-import» نیست و بابتش هزینه‌ای پرداخت نمی‌شود).
- `src/lazarus/web/app.py` — مستقیم مصرف نمی‌کند؛ فقط غیرمستقیم از طریق session (لایهٔ وب همیشه از session عبور می‌کند).
- `tests/test_session.py:24,404,419-449,623-731,858-859` — سناریوهای کامل get/set_current/read/write session.
- `tests/test_executor.py:20,24-34,124` — FakeConfig با قرارداد `base_dir` + `get().activate()`؛ خواندن program ذخیره‌شده.
- `tests/test_stop_signal.py:25,283-284,361-362` و `tests/test_retry_visibility.py:277,289-290` و `tests/test_quick_stage_notes.py:24` — fixture پروژه برای بیلد/توقف/یادداشت‌ها.
- `tests/test_isa_contract.py:82` — قرارداد متنی ISA: کلمهٔ `slugify` باید در سند بماند.
- `tests/test_artifacts.py:6,34,41` — جدا بودن workspace پروژه‌ها (قرارداد «دو پروژه یک فایل markdown به اشتراک نمی‌گذارند»).
- `docs/reviews/zone-4.md:94` — `projects.load` به‌عنوان گیت مسیر-تراژرسی ثبت شده است.

**این فایل چه چیزهایی را مصرف می‌کند** (باز):
- `engine.paths.set_workspace` (خط ۱۵۲) — و از این رو به‌طور غیرمستقیم قرارداد `paths.artifact()/workspace()` را برای فراخوان‌ها فعال می‌کند.
- قرارداد duck-typing: `config.base_dir` (خط ۱۷۲) — پیاده‌سازی واقعی `core.config.Config`.

---

## به‌روزرسانی STATE — MRT-05: pointer و session با temp یکتا (2026-10-16)

> نویسنده: عامل STATE · PR: agent/state/mrt05-project-context (پشته‌ای روی cp002-atomic-lock)

`set_current()` و `write_json()` از `core.atomic.atomic_write_text` می‌گذرند: نام ثابت `.current.tmp`/`session.json.tmp` حذف شد — دو thread هم‌زمان دیگر در replace با FileNotFoundError به 500 نمی‌خورند (پروب ممیزی: ۲×۵۰ نوشتن بدون خطا). فایل نهایی 0600.

## بسته‌شدن MRT-06 (PR #56)

برخورد slug حل شد: `_name_key` (sha1 متن کامل نرمال‌شدهٔ نام، ۱۲ رقم) کلید بی‌اتلاف نام است و `create()` آن را در متاداده ثبت می‌کند (متادادهٔ موجود بازنویسی نمی‌شود — legacy فرم خودش را نگه می‌دارد). `get()` پیش از استفادهٔ مجدد از دایرکتوری موجود هویت را می‌سنجد؛ نام متفاوت → slug متمایز (پیشوند + digest) — پایداری «همان نام → همان پروژه» حفظ شد. `load()` به‌جای round-trip مقتصدِ `slug == slugify(slug)` (که هر slug پسونددار را رد می‌کرد) شکل را ساختاری می‌سنجد: `_SLUG_SHAPE` + نام‌های رزرو. پروب‌ها: `tests/test_mrt06_slug_collision.py` (۹ پروب شامل جداسازی فایل‌ها و reuse legacy).
