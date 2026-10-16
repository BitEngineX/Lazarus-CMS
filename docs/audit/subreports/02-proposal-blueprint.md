# ممیزی مستقل خط لولهٔ Proposal و Blueprint

**دامنهٔ ممیزی:** `proposal_engine.py`، `proposal_runner.py`، `blueprint_engine.py`، `blueprint_store.py`، `blueprint_units.py`، `blueprint_stages.py`، `blueprint_validate.py`، `blueprint_runner.py`، `intake.py` و `gates_vocabulary.py` در وضعیت فعلی مخزن.

**روش:** مسیرهای اجرایی و تست‌های مرتبط مستقیماً خوانده شدند؛ مستندات پیشین به‌عنوان اثبات استفاده نشدند. برای نتایج زیر، پروب‌های آفلاین با builderهای جایگزین و بدون فراخوانی API اجرا شد. هیچ فایل محصولی تغییر نکرد. شماره‌خط‌ها شماره‌خط‌های فعلی فایل‌های مذکورند.

## جمع‌بندی اجرایی

**۴ مورد High، ۵ مورد Medium و ۱ مورد Low** تأیید شد. خطرهای اصلی عبارت‌اند از:

1. لغو (`should_stop`) در مسیر استاندارد به مرحله‌های واحدی منتقل نمی‌شود؛ بنابراین توقف کاربر می‌تواند همچنان همهٔ واحدهای صف‌شده و پرهزینه را اجرا کند.
2. تغییر ناموفق proposal، پیش از اعتبارسنجی کامل، brief تأییدشده را در حافظه تغییر می‌دهد و مسیر CMS همان داده را بی‌قیدوشرط ذخیره می‌کند.
3. قابلیت resume تنها نام پروژه را برای هم‌هویتی منبع مقایسه می‌کند؛ با هر اصلاح proposal که نام را ثابت نگه دارد، blueprint کهنه به‌عنوان blueprint جدید پذیرفته می‌شود.
4. گذار Quick به Standard، marker و telemetry حالت Quick را نگه می‌دارد؛ لایهٔ session در نتیجه می‌تواند اجرای استانداردِ ناقص را به‌صورت Quick کامل اعلام کند.

---

## کنترل‌های مثبت مشاهده‌شده

این کنترل‌ها واقعی‌اند و در درجه‌بندی شدت لحاظ شده‌اند:

- نوشتن artifactها با `atomic_write()` انجام می‌شود (`lib.py:578-592`) و checkpoint موفق هر واحد فوراً ذخیره می‌شود (`blueprint_units.py:294-298`).
- proposal با JSON نامعتبر پشتیبان `.broken` می‌سازد (`proposal_engine.py:88-102`) و test موجود نیز این رفتار را پوشش می‌دهد (`tests/test_artifacts.py:116-132`).
- خود `_run_units()` در صورت دریافت `should_stop`، cancel/return/refund درستِ آینده‌های صف‌شده را پیاده‌سازی کرده است (`blueprint_units.py:221-264`) و test مستقیم آن وجود دارد (`tests/test_blueprint_split.py:134-190`). نقص اصلی در **انتقال ندادن** این callback از orchestrator است، نه در primitive.
- quota-wall، refund واحدی که هرگز شروع نشده و سقف تلاش‌های واحدها کنترل شده‌اند (`blueprint_units.py:203-308`، `blueprint_store.py:34-44`) و تست‌های متمرکز برای آن‌ها موجود است (`tests/test_budget_gates.py:34-178`).
- اعتبارسنجی نهایی standard در حضور خطاها fail-closed است (`blueprint_engine.py:431-442`)؛ اما دامنهٔ اعتبارسنجی، که در یافته‌های PB-06 و PB-07 آمده، ناکافی است.

---

# یافته‌های تأییدشده

## PB-01 — لغو در هفت مرحلهٔ استاندارد به unit driver منتقل نمی‌شود

- **شدت:** High
- **محل دقیق:** `src/lazarus/engine/blueprint_engine.py:318-326, 332-340, 345-356, 363-371, 376-383, 387-395, 400-408`؛ قرارداد مورد انتظار driver در `src/lazarus/engine/blueprint_units.py:157-184, 219-247`.
- **پیش‌شرط:** اجرای standard blueprint در یکی از مراحل inventory/classes/methods/tables/ui/api/usecases و ارسال درخواست توقف از CMS یا caller.

### شواهد و مسیر اجرا

`build_blueprint()` برای هر هفت فراخوانی `_run_units()`، پارامتر آخر را `retry_failed` می‌دهد، اما `should_stop=should_stop` را نمی‌دهد. بنابراین آرگومان اختیاری driver مقدار پیش‌فرض `None` دارد؛ با وجود آنکه خود `build_blueprint()` callback معتبر دریافت کرده است.

پروب آفلاین یک blueprint دارای ۱۰ module و `MAX_WORKERS=2` را اجرا کرد. بعد از شروع دو builder اول، flag توقف `True` شد. نتیجه:

> `thread_alive=False; units_started=10; names=['m0', ..., 'm9']`

یعنی هر ده واحد شروع شدند؛ در حالی که primitive برای callback صحیح باید فقط wave فعال را تمام و کارهای صف‌شده را cancel کند. پروب سبک‌تر نیز نشان داد فراخوانی واقعی inventory به `_run_units` با `argc=9` و `kw={}` می‌رسد؛ یعنی callback اصلاً ارسال نشده است.

در CMS نیز همان callback به engine داده می‌شود (`src/lazarus/modules/session.py:706-713`) و لایهٔ session فرض می‌کند engine در مرز امن بازمی‌گردد (`session.py:755-763`)، پس این صرفاً API مرده نیست.

### اثر

لغو کاربر در پروژهٔ چند-module می‌تواند تا پایان کل مرحله ده‌ها درخواست مدل، زمان و quota را مصرف کند و checkpointهای ناخواسته ایجاد کند. پس از آن session پیام «متوقف شد» می‌دهد، ولی هزینه و تغییر وضعیت پیش از آن رخ داده است.

### اصلاح پیشنهادی

1. در **تمام** فراخوانی‌های `_run_units()`، `should_stop=should_stop` را به‌صورت keyword ارسال کنید.
2. submission را به پنجره‌ای حداکثر برابر با `MAX_WORKERS` محدود کنید (submit بعدی فقط پس از complete شدن قبلی) تا حتی در صورت regression، صف نامحدود شکل نگیرد.
3. یک تست integration برای `build_blueprint()` اضافه کنید: ۱۰ unit، دو worker، toggle توقف بعد از wave اول؛ انتظار حداکثر دو worker شروع‌شده و صفر call برای queue باقیمانده.

---

## PB-02 — `apply_change()` ناموفق brief تأییدشده را mutate می‌کند و CMS آن را ذخیره می‌کند

- **شدت:** High
- **محل دقیق:** `src/lazarus/engine/proposal_engine.py:1293-1310, 1380-1388`؛ مصرف خطرناک نتیجه در `src/lazarus/modules/session.py:560-572`.
- **پیش‌شرط:** مدل یک `brief` قابل‌قبول ولی `affected_ids` تهی/نامعتبر برگرداند؛ یا پس از mutate شدن brief تغییر متوقف/ناموفق شود. این حالت با پاسخ مدل ناقص یا انتخاب نادرست ID کاملاً محتمل است.

### شواهد و مسیر اجرا

تابع در خطوط 1293-1303، `data["project_brief"]` را فوراً با `merged` جایگزین می‌کند. فقط بعد از آن، در خطوط 1305-1310، وجود `affected_ids` را بررسی کرده و در صورت تهی بودن `{"ok": False, ...}` برمی‌گرداند. در این مسیر rollback وجود ندارد و خطوط 1380-1381 نیز اجرا نمی‌شوند؛ لذا `confirmed` و `user_confirmed` قبلی می‌توانند همچنان `True` بمانند.

پروب با proposal تأییدشده و پاسخ مدل زیر اجرا شد:

```json
{"brief":{"project_name":"New","has_payments":true},"affected_ids":[]}
```

خروجی تابع `ok: false` بود، ولی همان شیء در حافظه این وضعیت را داشت:

```text
project_brief = {'project_name': 'New', 'has_payments': True, ...}
confirmed = True; user_confirmed = True
```

در مسیر وب، `session.py:561-564` مقدار برگشتی `apply_change()` را نادیده می‌گیرد و، اگر job متوقف نشده باشد، در `session.py:572` همیشه `save_proposal(proposal, path)` را انجام می‌دهد. بنابراین این mutation ناموفق واقعاً persist می‌شود، نه فقط یک اشکال گذرای in-memory.

### اثر

یک proposal که کاربر قبلاً تأیید کرده، می‌تواند با brief جدید و پاسخ‌های قدیمی، همچنان به‌عنوان تأییدشده ذخیره شود. سپس blueprint یا build بعدی scope/پرداخت/stack تازه را از brief و جزئیات قدیمی را از answers می‌گیرد. این نقض اتمی‌بودن revision و اعتبار تأیید کاربر است.

### اصلاح پیشنهادی

1. تغییر را ابتدا روی `deepcopy(data)` انجام دهید؛ schema، IDs و نتیجهٔ rewrite را کامل validate کنید؛ فقط در پایان موفقیت کل داده را commit کنید.
2. brief را با همان normalizer/invariantهای ساخت proposal آماده کنید و `affected_ids` را **پیش از هر mutation** معتبر و غیرتهی کنید.
3. در failure یا stop، هیچ mutation در شیء caller باقی نگذارید. در آغاز تغییر موفق، confirmation را فوراً invalidate کنید و در error rollback کنید.
4. session باید `result["ok"]` را بررسی کند و هنگام `False` نه save کند و نه پیام «proposal آماده است» بدهد.
5. تست‌های regressions لازم: brief+IDs تهی، IDهای ناشناخته، stop وسط rewrite، و تضمین byte-for-byte باقی‌ماندن proposal ذخیره‌شده در همهٔ حالات ناموفق.

---

## PB-03 — Resume فقط بر پایهٔ نام پروژه است و blueprint کهنه پس از اصلاح proposal دوباره استفاده می‌شود

- **شدت:** High
- **محل دقیق:** `src/lazarus/engine/blueprint_engine.py:195-217, 242-261, 286-301`؛ checkpoint skip در `src/lazarus/engine/blueprint_store.py:116-124`.
- **پیش‌شرط:** blueprint قبلی حداقل context یا مراحل بیشتری را تمام کرده باشد و proposal جدید همان `project_name` را داشته باشد؛ این دقیقاً حالت عادی پس از `apply_change()` (مثلاً افزودن پرداخت یا تغییر قابلیت‌ها بدون تغییر نام) است.

### شواهد و مسیر اجرا

تنها شرط پاک‌سازی دادهٔ قبلی این است:

```python
previous and data["progress"]["completed"] and previous != name
```

(`blueprint_engine.py:205-210`). نه `proposal_path` و نه hash/versionِ brief یا answers مقایسه نمی‌شود. در نتیجه اگر نام یکسان باشد، `context` که در completed است skip می‌شود و کل زنجیره روی context قدیمی ادامه می‌یابد.

پروب یک checkpoint با `source.project_name="Same"` و `design_context.project_name="OLD_CONTEXT"` ساخت، سپس proposal جدیدی با نام `Same` به `build_blueprint(..., only="architecture")` داد. builder معماری مقدار `OLD_CONTEXT` را دید و خروجی نیز context قدیمی را نگه داشت:

> `['OLD_CONTEXT'] Same OLD_CONTEXT`

اعتبارسنجی فعلی فقط سازگاری درونی blueprint را می‌سنجد، نه انطباق آن با proposal منبع؛ پس این سند کهنه می‌تواند `ok` باقی بماند.

### اثر

پس از تأیید نسخهٔ اصلاح‌شدهٔ proposal، کاربر ممکن است blueprint کاملاً قدیمی (مثلاً بدون payment/auth/feature جدید) را resume کند و آن را معتبر ببیند. این به‌ویژه خطرناک است چون ادامه دادن اصولاً به‌عنوان صرفه‌جویی در quota عرضه شده، اما در این حالت هزینه کم‌تر در ازای طراحی اشتباه به دست می‌آید.

### اصلاح پیشنهادی

1. fingerprint نسخه‌دار و canonical از **brief نرمال‌شده و answers تأییدشده** (به‌علاوهٔ schema/profile/mode) در `source` ذخیره کنید.
2. پیش از resume، fingerprint را مقایسه کنید؛ در عدم تطابق checkpoint را fresh کنید یا صریحاً انتخاب «discard / rebuild compatible units» بدهید. صرف نام و حتی صرف path کافی نیست، چون همان فایل proposal تغییر می‌کند.
3. پس از تغییر موفق proposal، blueprint وابسته را invalidate یا حداقل با `source.proposal_revision` ناسازگار علامت‌گذاری کنید.
4. تست end-to-end اضافه شود: یک blueprint کامل، تغییر `has_payments` با نام ثابت، تأیید مجدد، سپس انتظار reset context/architecture و عدم skip.

---

## PB-04 — گذار Quick → Standard markerِ Quick را نگه می‌دارد و session می‌تواند خروجی standard ناقص را کامل اعلام کند

- **شدت:** High
- **محل دقیق:** ایجاد حالت Quick در `src/lazarus/engine/blueprint_engine.py:505, 592-612`؛ resume standard در `195-217`؛ گزارش مبتنی بر وجود کلید در `105-131`؛ branch تصمیم‌گیری CMS در `src/lazarus/modules/session.py:726-754`.
- **پیش‌شرط:** همان artifact ابتدا با `quick_blueprint()` ساخته شود، سپس تنظیم depth به standard تغییر کند یا CLI standard روی همان `--out` اجرا شود.

### شواهد و مسیر اجرا

Quick از ابتدا blueprint خالی می‌سازد و `progress.completed=["quick"]` می‌نویسد (`610`)، به‌علاوهٔ کلید ریشه‌ای `data["quick"]`. اجرای standard بعدی checkpoint را load می‌کند، اما نه داده را fresh می‌کند و نه `quick` را حذف می‌کند (`195-217`). شرط mismatch نیز فقط نام پروژه است (PB-03).

`blueprint_report()` صرف وجود کلید `quick` را نشانهٔ Quick می‌داند (`126-130`) و session نیز پیش از چک توقف/کامل‌بودن standard، هر output دارای آن کلید را در branch Quick قرار می‌دهد و به `BLUEPRINT_REVIEW` می‌رود (`726-754`).

پروب پس از یک standard `only=context` روی checkpoint Quick، خروجی زیر داد:

> `quick_present=True; report_has_quick=True; completed=['quick', 'context']`

بنابراین حالت‌ها واقعاً مخلوط می‌شوند؛ این فقط telemetry قدیمی نیست.

### اثر

- UI و گزارش، هزینه/زمان/degradation Quick قدیمی را برای run standard نشان می‌دهند.
- مهم‌تر، اگر run standard بعدی به quota/stop/خطا بخورد، وجود marker کهنه session را به مسیر «Quick کامل» می‌برد و بررسی normalِ partial/resume را دور می‌زند.
- state ناقص Quick و state استاندارد در یک artifact مخلوط می‌شود؛ رفتار resume دیگر قابل‌اعتماد و قابل‌تشخیص نیست.

### اصلاح پیشنهادی

1. mode را در یک فیلد authoritative و versioned نگه دارید و در شروع هر mode transition، artifact را fresh/invalidate کنید؛ `data.get("quick")` نباید discriminator حالت فعلی باشد.
2. اجرای standard روی artifact Quick باید یا صریحاً reject شود یا ابتدا `quick`، progress و تمام اجزای derived را پاک کند؛ به‌طور امن‌تر fresh rebuild کنید.
3. branch session باید mode فعلی/نتیجهٔ execution را بررسی کند، نه presence یک key تاریخی را.
4. تست‌های Quick→Standard (موفق، quota-partial و stop) و Standard→Quick اضافه شوند و تضمین کنند تنها یک mode marker و یک completion model وجود دارد.

---

## PB-05 — JSON معتبر ولی schema-خراب باعث crash loader می‌شود

- **شدت:** Medium
- **محل دقیق:** `src/lazarus/engine/proposal_engine.py:88-122` و `src/lazarus/engine/blueprint_store.py:77-106`.
- **پیش‌شرط:** فایل persist‌شده از نظر JSON معتبر باشد، ولی شکل داخلی‌اش ناقص/غلط باشد؛ مثلاً migration ناقص، conflict دستی، نسخهٔ قدیمی بد، یا write خارجی.

### شواهد و مسیر اجرا

`load_proposal()` فقط dict بودن root و وجود کلید `project_proposal` را می‌سنجد (`99-102`) و بلافاصله `data["project_proposal"].get(...)` را صدا می‌زند (`105`). پروب با JSON معتبر زیر crash کرد:

```json
{"project_proposal": []}
```

خروجی: `AttributeError: 'list' object has no attribute 'get'`.

`load_blueprint()` نیز پس از صرف وجود `progress` (`85-87`) آن را dict فرض می‌کند و `setdefault` می‌خواند (`91-95`). پروب با:

```json
{"progress": []}
```

خروجی: `AttributeError: 'list' object has no attribute 'setdefault'`.

بعد از load هم collectionهای nested اعتبارسنجی نمی‌شوند؛ نمونه‌هایی مانند `completed="context"`، `failed=[]`، `classes=[null]` یا رکوردهای بدون `id` بعداً در report/validate/runtime crash می‌کنند.

### اثر

یک artifact خراب اما parseable می‌تواند CLI (`--report`/`--validate-only`)، resume و مسیر CMS را با exception متوقف کند. برخلاف JSON نامعتبر، برای این مسیر proposal نسخهٔ `.broken` هم ساخته نمی‌شود و recovery خودکار وجود ندارد.

### اصلاح پیشنهادی

- schema validation واقعی (حداقل type/required/shape) را **پیش از** هر `.get`/`.setdefault` پیاده کنید؛ top-level و تمام زیرساخت‌های مورد استفاده را validate کنید.
- در صورت نامعتبر بودن، مانند JSON خراب یک کپی forensic `.broken` نگه دارید و blank template سازگار برگردانید، یا خطای recoverable و قابل‌نمایش بدهید؛ نباید `AttributeError` نشت کند.
- از `dict(template)`/کپی عمیق برای defaults استفاده کنید و دادهٔ ورودی را sanitize کنید.
- fuzz/property tests برای هر فیلد persist‌شده (null/list/scalar/record ناقص) اضافه شود.

---

## PB-06 — validator dependencyهای معماری و cycleها را بررسی نمی‌کند

- **شدت:** Medium
- **محل دقیق:** قرارداد builder در `src/lazarus/engine/blueprint_stages.py:181-189`؛ implementation ناقص در `src/lazarus/engine/blueprint_validate.py:137-164, 301-328`.
- **پیش‌شرط:** پاسخ model یا checkpoint دارای `layers[].depends_on`/`modules[].depends_on` با شناسهٔ ناشناخته، تکراری یا چرخه باشد.

### شواهد و مسیر اجرا

Prompt معماری صراحتاً می‌خواهد dependencyها فقط به IDهای تعریف‌شده اشاره کنند و cycle نداشته باشند (`blueprint_stages.py:184-188`). اما `_check_structure()` فقط membership لایه/module کلاس‌ها را می‌سنجد؛ نه dependencyهای layers/modules، نه duplicate layer/module ID و نه cycle/direction لایه‌ها را. `validate()` نیز هیچ check دیگری برای آن ندارد.

پروب با یک layer `ui -> ghost` و یک module `m -> ghostmod`، بدون error اجرا شد:

```text
status='ok', issue_count=0
```

### اثر

Blueprint نامعتبر می‌تواند `validation.status="ok"` بگیرد، در حالی که graph معماری قابل build/order نیست. repair هم هرگز اجرا نمی‌شود؛ زیرا validator خطایی تولید نمی‌کند.

### اصلاح پیشنهادی

- set شناسه‌های یکتا بسازید؛ هر dependency را resolve کنید؛ self-edge/cycle را با DFS/Kahn تشخیص دهید؛ و rule جهت dependency لایه‌ها را enforce کنید.
- خطاها را به unit `architecture` نسبت دهید و برای آن مسیر rebuild در `_rebuild/_apply_rebuild` اضافه کنید؛ در غیر این صورت validator جدید خطایی غیرقابل‌repair می‌سازد.
- تست‌ها: reference ناشناخته، duplicate ID، self-cycle، cycle چندگره‌ای و dependency رو به لایهٔ بالاتر.

---

## PB-07 — callهای UI به endpointها در validation resolve نمی‌شوند

- **شدت:** Medium
- **محل دقیق:** تولید فیلد در `src/lazarus/engine/blueprint_stages.py:843-849, 858-871`؛ چک ناقص در `src/lazarus/engine/blueprint_validate.py:243-269, 301-328`.
- **پیش‌شرط:** یک screen دارای `calls` مانند `POST /api/missing` باشد و چنین endpointی در `api.endpoints` وجود نداشته باشد.

### شواهد و مسیر اجرا

Prompt UI می‌گوید `calls` باید endpointهای screen باشند (`844-849`). با این حال `_check_api_and_flows()` فقط duplicate/handler endpointها و callهای use-case به methodها را بررسی می‌کند؛ هیچ loopی بر `ui.screens[].calls` ندارد.

پروب با screenی که تنها `calls=["POST /api/ghost"]` داشت و endpointی تعریف نشده بود، `validate()` را با:

```text
status='ok', issue_count=0
```

به پایان رساند.

### اثر

Blueprintی که UI آن به API وجودنداشته اشاره دارد، معتبر گزارش می‌شود. generator یا توسعه‌دهنده بعداً با دکمه/صفحهٔ بدون backend روبه‌رو می‌شود و repair خودکار هم انجام نمی‌شود.

### اصلاح پیشنهادی

- `calls` را به شکل دقیق `METHOD path` parse کنید و آن را در set امضاهای `(method, path)` endpointها resolve کنید؛ malformed call و endpoint مفقود باید error واحد `ui` باشد.
- route/screen IDهای تکراری و actor نامعتبر را نیز هم‌زمان check کنید.
- تست‌های negative برای endpoint مفقود، verb اشتباه، call بدفرمت و duplicate screen route اضافه شود.

---

## PB-08 — Quick map قابلیت‌ها را به actor ساختگی `user` وصل می‌کند

- **شدت:** Medium
- **محل دقیق:** `src/lazarus/engine/blueprint_stages.py:1390-1408, 1516-1531, 1566-1581`.
- **پیش‌شرط:** quick map یک actor معتبر غیر از `user` بدهد؛ نمونهٔ رایج آن `writer`، `customer` یا `admin` است.

### شواهد و مسیر اجرا

`apply_quick_map()` ابتدا actorهای model را با `_quick_actors()` می‌سازد (`1390`) ولی `_quick_capabilities()` هیچ actorی دریافت نمی‌کند و در خط 1567 مقدار ثابت `actor = "user"` قرار می‌دهد. use-caseها در خطوط 1516-1531 همان actor capability را مصرف می‌کنند.

پروب map با actor یگانه `writer` و capability `publish story` این خروجی را ساخت:

```json
"actors": [{"id":"writer", "name":"Writer"}],
"capabilities": [{"id":"cap1", "actor":"user", "statement":"publish story"}]
```

پس capability و use-case به actor غیرموجود ارجاع دارند. PB-06/PB-07 و validator فعلی این رابطه را نیز نمی‌سنجند، لذا حتی full validation می‌تواند ok بماند.

### اثر

Quick blueprint از لحظهٔ تولید، مدل actor/use-case ناسازگار می‌سازد. سیستم‌های downstream که برای authorization، screen ownership یا use-case narration به actorها تکیه کنند، یا semantics نادرست می‌گیرند یا مجبور به حدس‌زدن می‌شوند.

### اصلاح پیشنهادی

- `_quick_capabilities()` باید actor انتخاب‌شده (حداقل `actors[0]["id"]`) را دریافت و استفاده کند؛ بهتر است schema quick امکان تعیین actor برای هر capability را نیز داشته باشد و آن را validate کند.
- validator باید actor هر capability، screen و use-case را در `design_context.actors` resolve کند.
- تست complete map موجود با actor=`writer` باید صریحاً actor capability/use-case را `writer` assert کند.

---

## PB-09 — Gateهای scope وجود واژه را با وجود feature یکی می‌گیرند و denial درست را رد می‌کنند

- **شدت:** Low
- **محل دقیق:** `src/lazarus/engine/proposal_engine.py:281-294`؛ رفتار مشابه cross-check در `625-656`.
- **پیش‌شرط:** brief می‌گوید حساب کاربری/پرداخت وجود ندارد و پاسخ صحیح صراحتاً این نفی را بیان می‌کند.

### شواهد و مسیر اجرا

Gate فقط substring را می‌بیند. در branch `has_user_accounts is False`، وجود `user account` بدون تحلیل نفی، contradiction تلقی می‌شود. پروب با پاسخ کاملاً سازگار زیر:

> «The service keeps **no end-user accounts**; visitors browse anonymously and no credentials are stored.»

خطای زیر را برگرداند:

> `describes end-user accounts ('user account') but the brief has none`

نکتهٔ مهم: test موجود همین false positive را به‌اشتباه به‌عنوان رفتار مطلوب قفل کرده است (`tests/test_proposal_gates.py:110-115`). منطق payment و database cross-check نیز به‌صورت مشابه می‌تواند «No payment gateway»، یا «we do not use MySQL» را صرفاً به علت keyword flag کند.

### اثر

پاسخ سازگار وارد repair می‌شود، quota مصرف می‌کند و ممکن است برای عبور از gate، نفی شفاف را حذف کند. quality score و تجربهٔ review نیز بی‌دلیل بدتر می‌شوند؛ ولی کنترل fail-closed مانع از تأیید خودکار است، ازاین‌رو شدت Low است.

### اصلاح پیشنهادی

- برای هر policy یک parser/regex نفی محدود و آزموده‌شده بسازید و feature را تنها در assertion مثبت flag کنید؛ در زبان‌های پشتیبانی‌شده (English/Persian/Arabic) نمونه‌های نفی داشته باشید.
- منطق را semantic-perfect فرض نکنید: اگر confidence پایین است warning بدهید، نه error repairable.
- test حاضر را تصحیح و cases «no accounts»، «no payment gateway»، «does not use MySQL» را به‌عنوان پاس معتبر اضافه کنید.

---

## PB-10 — Quick proposal پارامتر cancellation را هرگز بررسی نمی‌کند

- **شدت:** Medium
- **محل دقیق:** امضای `should_stop` در `src/lazarus/engine/proposal_engine.py:1126-1128`، مسیر spend و API در `1153-1193`، caller وب در `src/lazarus/modules/session.py:577-587`.
- **پیش‌شرط:** job پیش از شروع quick proposal یا در حین آن متوقف شود.

### شواهد و مسیر اجرا

برخلاف standard proposal و quick blueprint، body تابع `quick()` هیچ فراخوانی به `should_stop` ندارد: قبل از `meter.charge()`، قبل از `ask_json()` و پس از بازگشت آن. session callback `lambda: job.stopping` را می‌فرستد (`session.py:577-583`)، ولی هرگز اثر ندارد.

### اثر

درخواست توقفِ ازقبل ثبت‌شده نیز یک logical model call را شروع می‌کند و proposal جدید را ذخیره می‌کند. با timeout/retryهای client، این می‌تواند تا مدت قابل‌توجهی ادامه یابد و با انتظار کاربر از cancel ناسازگار است.

### اصلاح پیشنهادی

- قبل از charge و پس از خروج call، callback را check کنید. اگر پیش از charge متوقف شده، هیچ API call نزنید و حالت توقف/degraded صریح بسازید؛ اگر mid-call رسیده، پس از آن از ادامهٔ مراحل صرف‌نظر یا policy سند fallback را صریح و یکسان اجرا کنید.
- تست‌های «stop before first call» و «stop while call is blocked» برای quick proposal اضافه کنید.

---

# ریسک‌های تأییدنشده / محدودیت‌های پرخطر

## UR-01 — سقف‌های «call/time» در Fast Mode ممکن است سقف درخواست واقعی HTTP نباشند

**وضعیت:** ریسک طراحی با واقعیت کد مشخص؛ اینکه محصول واژهٔ «call» را logical operation یا درخواست شبکه‌ای قیمت‌دار تعریف می‌کند، در کد دامنهٔ ممیزی به‌قدر کافی صریح نیست؛ بنابراین آن را defect قطعی دسته‌بندی نکردم.

- `proposal_engine.quick()` یک بار `meter.charge()` می‌کند ولی سپس `ask_json(... attempts=2)` اجرا می‌کند (`proposal_engine.py:1160-1180`).
- هر `ask_json` برای هر parse attempt، `ask_ai` را فرا می‌خواند (`lib.py:547-565`) و `ask_ai` خودش تا `MAX_RETRIES + 1` HTTP attempt و backoff دارد (`lib.py:311-408`).
- `StageMeter.beat()` که time-cap را enforce می‌کند (`lib.py:703-714`) در quick proposal فراخوانده نمی‌شود. Quick blueprint نیز deadline را فقط **بین** `build_quick_map()` attemptها می‌سنجد (`blueprint_engine.py:533-563`)، در حالی که یک `ask_ai` می‌تواند خودش retry/backoff طولانی داشته باشد.

اگر capهای Fast Mode باید تعداد درخواست/هزینهٔ واقعی و 180/420 ثانیهٔ واقعی را تضمین کنند، یک logical charge می‌تواند آن‌ها را نقض کند. لازم است قرارداد رسمی cap روشن و سپس integration test با transport جعلیِ 429/timeout و clock کنترل‌شده نوشته شود. راه‌حل محتمل: budget را در لایهٔ request attempt اعمال کنید، deadline را به HTTP client منتقل کنید و retryها را با budget مشترک حساب کنید.

---

# پوشش تست و اجرای بررسی‌ها

## تست‌های موجودِ مفید

- `tests/test_blueprint_split.py` primitive `_run_units` و stop آن را مستقیم تست می‌کند، اما orchestrator را با callback واقعی تست نمی‌کند؛ به همین دلیل PB-01 عبور کرده است.
- `tests/test_budget_gates.py` quota wall و retry budget را پوشش می‌دهد، اما mode transition و actual transport retry را پوشش نمی‌دهد.
- `tests/test_blueprint_quick.py` happy path و fallback را پوشش می‌دهد، اما Quick→Standard، actor binding، و توقف mid-call را ندارد.
- `tests/test_proposal_gates.py` gateها را مستقیم پوشش می‌دهد، اما مورد false-positive حساب کاربری را به‌اشتباه expected کرده است.
- `tests/test_artifacts.py` فقط JSON غیرقابل‌parse proposal را پوشش می‌دهد؛ schema-valid malformed checkpointها را پوشش نمی‌دهد.

## بررسی‌های اجراشده

| بررسی | نتیجه |
|---|---|
| `python -m compileall -q` روی ۱۰ فایل حوزه | موفق؛ مشکل syntax/import-time مشاهده نشد |
| پروب malformed proposal/blueprint | هر دو با `AttributeError` تأیید شد (PB-05) |
| پروب apply_change با brief جدید و `affected_ids=[]` | mutation، حفظ تأیید و failure هم‌زمان تأیید شد (PB-02) |
| پروب cancel با ۱۰ module و دو worker | با وجود stop پس از wave اول، هر ۱۰ builder شروع شدند (PB-01) |
| پروب source هم‌نام با context قدیمی | معماری با `OLD_CONTEXT` ساخته شد (PB-03) |
| پروب Quick→Standard | marker `quick` پس از standard context باقی ماند (PB-04) |
| پروب validator برای dependency معماری و UI endpoint مفقود | هر دو اشتباهاً `status=ok` گرفتند (PB-06/PB-07) |
| پروب quick actor و scope denial | actor غیرموجود `user` و false-positive gate تأیید شد (PB-08/PB-09) |
| اجرای pytest متمرکز | **اجرا نشد:** `pytest` در محیط نصب نیست (`command not found`، exit 127). برای جلوگیری از نصب dependency یا تغییر محیط، تست جایگزین/ساختگی اجرا نشد. |

## شکاف‌های اولویت‌دار تست

1. Integration test برای propagation توقف از `build_blueprint()` تا `_run_units()`.
2. Contract test برای اتمی بودن `apply_change()` و برای خودداری session از save در `ok=False`.
3. Resume test بر پایهٔ fingerprint proposal، با تغییر feature و نام ثابت.
4. Matrix انتقال mode Quick/Standard با checkpoint کامل، partial، quota wall و stop.
5. Fuzz/schema tests برای loaderهای proposal و blueprint.
6. Negative validation tests برای architecture graph، UI→endpoint و actor references.
7. Transport-level tests برای شمارش retryهای واقعی و deadlineهای Fast Mode.
