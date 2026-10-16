# یافته‌های سخت‌گیرانهٔ تجمیع‌شده (بازبینی عمیق ۴-ناحیه‌ای)

> استخراج‌شده از بخش «۷) بازبینی سخت‌گیرانه» هر ۱۳۹ سند · commit `00c699e` · tag `v5.13.3` · 2026-10-16

> هر مورد با فایل:خط مستند شده است؛ شرح کامل در سند خودِ فایل.


## `src/`

### `src/lazarus/__init__.py`

- دو منبع حقیقت برای نسخه — رد شد: بازبینی pyproject.toml (خطوط ۷–۹ و ۲۶) نشان داد نسخهٔ بسته dynamic و attr-محور است؛ بامپ فقط یک فایل است. ریسک ناهمخوانی وجود ندارد.
- نوع سادهٔ str: `__version__` یک str خام است و `packaging.version.Version` نمی‌گیرد؛ مقایسهٔ نسخه در هیچ‌جای کد انجام نمی‌شود (Grep: فقط نمایش)، پس فعلاً مشکلی ندارد؛ اگر آینده جایی مقایسه/گسترهٔ نسخه لازم شد باید پارس اضافه شود.
- docstring تک‌خطی بدون نسخه/میتادیتا: تعمدی و بی‌خطر؛ خطر یافت نشد.
- TODO / کد مرده / ریسک امنیتی / ناسازگاری: یافت نشد.
### `src/lazarus/__main__.py`

- رقابت خواندن/نوشتن Config هنگام استارت (خط ۳۳–۳۶): `Config()` سپس `config.save()` بلافاصله — اگر دو پروسهٔ lazarus هم‌زمان روی یک دیتادیر بالا بیایند، آخرین save می‌برد؛ محدودیت مستند کد، نه باگ.
- شکاف منطقی کوچک در `_debug_allowed` (خط ۱۸): `"localhost"` به‌عنوان رشته پذیرفته می‌شود اما اگر کاربر `--host localhost` بدهد، Werkzeug همان رشته را bind می‌کند و عملاً loopback است — درست؛ با این حال IPv6 به‌صورت `[::1]` در متن URL چاپی نم
- گزارش شکست پورت output فقط در stdout (خط ۶۷–۷۱): اگر هیچ پورتی در 5200–5299 آزاد نباشد، سرور ادمین بالا می‌آید ولی سایت‌های ساخته‌شده unreachable می‌مانند؛ کاربر فقط با خواندن ترمینال متوجه می‌شود — بدهی UX (مسیر دیگری از `create_app` این ر
- رمز first-run در stdout (خط ۵۹): تعمدی و هشدار-دار («NOT saved anywhere»)؛ در محیط لاگ‌جمع‌کننده (systemd journal و امثال آن) رمز در لاگ می‌ماند — ریسک پذیرفته‌شدهٔ onboarding؛ نشانه‌گذاری برای بازبینی آینده.
### `src/lazarus/core/__init__.py`

- تفاوت سبک با `modules/__init__.py`: اینجا re-export انجام می‌شود و آنجا صریحاً ممنوع اعلام شده است («Nothing is re-exported here»). توجیهش هزینهٔ import است: config+memory سبک‌اند و re-exportشان بی‌هزینه، درحالی‌که chain modules→engine چند 
- اثر جانبی import: `from lazarus.core import Config` پوشهٔ `~/.lazarus/` را نمی‌سازد (سازندهٔ Config است که می‌سازد)، پس import اینجا side-effect دار نیست — سالم.
- کد مرده / TODO / FIXME / ریسک امنیتی/کارایی: یافت نشد.
### `src/lazarus/core/config.py`

- خط ۱۲۱ — مهاجرت بی‌صدا password خام بدون هش: اگر `password` خام وجود داشته باشد ولی `password_hash` از قبل هم موجود باشد، فقط کلید خام pop می‌شود و هش قدیمی حفظ می‌شود — درست است. اما اگر `plain` خالی (`""`) باشد، کلید pop و `changed=True` 
- خط ۱۹۲–۱۹۳ — مقایسهٔ username با compare_digest روی متن: `hmac.compare_digest` روی str فقط برای ASCII امن است؛ با username یونیکد کاربر، Python می‌تواند `TypeError` بدهد (برای رشته‌های غیر-ASCII). چون username ذخیره‌شده یا `usr_...` یا کارب
- خط ۱۹۶ — هم‌هزینه‌سازی ناقص: `_burn_password_timing` فقط یک PBKDF2 با همان `_ITERATIONS` می‌سوزاند؛ مسیر درست علاوه بر PBKDF2 یک `compare_digest` هم دارد — تفاوت ناچیز. اما نکتهٔ ظریف‌تر: اگر `_dummy_hash()` هنوز ساخته نشده باشد، اولین miss
- خط ۹۲ و ۱۳۲ — مدل پیش‌فرض هاردکد `mimo-v2.5-free`: رشتهٔ provider در دو جا تکرار شده؛ تغییر پیش‌فرض باید هر دو خط را بگیرد (بدهی تکرار کوچک).
### `src/lazarus/core/memory.py`

- خط ۷۴ — عدد جادویی ۱۰۰: سقف پیام named constant نیست؛ تغییر سقف باید متن کد را ویرایش کند و تست‌ها به literal چسبیده‌اند (tests/test_memory.py). بدهی خوانایی.
- خطوط ۷۹، ۹۳، ۱۰۰ — خواندن بدون قفل: `get_history`/`get_fact`/`get_all_facts` خارج از `_LOCK` می‌خوانند. چون `_load_json` یک read_text اتمیک روی یک فایل که فقط با `replace` جابه‌جا می‌شود است، ریسک نیم‌خواندن عملاً صفر است (inode قدیمی کامل 
- خطوط ۹۵، ۱۰۱ — شکل‌غلط دادهٔ facts: اگر `facts.json` دستی ویرایش شده و `facts[key]` dict با کلید `value` نباشد، `get_fact` با `KeyError`/`TypeError` می‌میرد؛ `_load_facts` فقط «سطح بالای dict بودن» را چک می‌کند. برای `get_history` همین دفاع
- خط ۵۷ — نبود chmod: برخلاف `config.py` (`save` خط ۱۷۵ chmod 0600)، فایل‌های حافظه با umask پیش‌فرض ساخته می‌شوند. محتوای مکالمه شخصی/حساب است؛ روی سیستم‌های چندکاربره مجاز خواندنی می‌ماند. ریسک کم ولی ناسازگاری با قرارداد خودِ پروژه.
### `src/lazarus/engine/__init__.py`

- خط ۷ — عدد «~۵۸ structured answers»:» عدد ثابت‌شدهٔ مستندات؛ اگر proposal_engine در quick (خروجی JSON تک‌کالی 5.13.0) شکل دیگری برگرداند، این docstring از واقعیت فاصله می‌گیرد (در quick مسیر `proposal_engine.quick()` به‌جای جدول کامل ۵۸تایی
- خطوط ۴–۹ — چهار زیرماژول نام برده شده ولی نسل بعد (blueprint_stages/editor/test_runner/profiles) نه: docstring معماری چرخهٔ ۱ را توصیف می‌کند؛ ماژول‌های بعدی (تست‌رانر، editor، profiles) در نقشهٔ دروازهٔ پکیج ظاهر نشده‌اند — طبیعی برای docs
- خط ۱۱–۱۳ — ادعای «byte-identical» بدون تست ارجاع در همین فایل: تعهد در `compiler_engine` و تست‌های determinism (T7.5) پیاده شده؛ docstring فقط ادعا می‌کند. سازگار با سیستم، فقط اظهار بدون لینک.
- خط ۱۵–۱۹ — مثال `use_config(config)` فقط در docstring: هیچ self-check در import زمانی نیست (درست: نباید اثر جانبی import داشته باشد) — خطر فقط برای مصرف‌کنندهٔ بی‌احتیاط است که بدون `use_config` مرحله‌ای API-خور را صدا بزند؛ در آن صورت `lib
### `src/lazarus/engine/assembler.py`

- :۳۱۳ و :۵۵۲ و :۶۱۰ — دسترسی محافظت‌نشده به `name` با فلسفهٔ ناسازگار. `_render_class` (`node["name"]`)، `_entity_for` (`c["name"]` در dict-comprehension) و شاخهٔ EMIT_MODEL (`entity["name"]`) مستقیم ایندکس می‌کنند؛ نودی که *حل می‌شود* ولی `
- :۱۹۲ — مقدار پیش‌فرض JSON در امضای پایتون. `json.dumps(default)` حتی برای `lang="py"` مقدار JSON تولید می‌کند: `True→true`، `None→null`، `False→false`. امضایی مثل `archived: bool = true` در پرامپتِ فایل پایتون دقیقاً همان‌طور کپی می‌شود و س
- :۸۰۰–۸۱۲ — حل برخورد `EMIT_API_CLIENT` ناقص برای handler بی‌نقطه. شرط برخورد روی `base` است (`bases.count(b) > 1`) ولی entity فقط وقتی استخراج می‌شود که `len(owner) > 1`؛ دو endpoint با handler یکسانِ تک‌قطعه‌ای (مثلاً هر دو `index`) هر دو 
- :۷۶۸–۷۷۴ — `prefixes[0]` گزینش خودسرانه. در `REGISTER_ROUTE` فقط اولین پیشوندِ مرتّب‌شده (الفبایی) از مجموعهٔ پیشوندهای path یک ماژول نمایش داده می‌شود؛ ماژولی که زیر چند پیشوند سرو می‌دهد بقیه را در پرامپت از دست می‌دهد — اطلاعات گم‌شدهٔ ب
### `src/lazarus/engine/blueprint_engine.py`

- سقف ثانیهٔ quick فقط در حلقهٔ تلاش نقشه چک می‌شود (خط ۵۳۷–۵۳۸، ۵۴۲): بعد از رسیدن/ندادن نقشه، مراحل ۲–۴ (apply/گیت/validate) بدون چک deadline اجرا می‌شوند — درست است که آن‌ها کال شبکه ندارند و ارزان‌اند، ولی روی blueprintهای بزرگ (سقف ۱۲ صف
- حلقهٔ while تضمین ≥۱ تلاش ندارد اگر stop از قبل فعال باشد (خط ۵۳۴–۵۳۶): تلاش صفر با degraded «stopped by request» کاملاً قاعده‌محور پر می‌شود — سازگار با طراحی «همیشه blueprint برمی‌گردد»؛ عیب نیست اما یعنی quick با stop فعال عملاً default-
- `calls_made` در برابر `budget.total` (خط ۵۲۴، ۵۹۴–۵۹۵): اگر session بودجهٔ run-wide مشترک بدهد، `budget_total` هزینهٔ کل run را نشان می‌دهد نه فقط quick؛ فیلد جدا `calls` این را اصلاح می‌کند اما نام `budget_total` می‌تواند در تحلیل تلمتری گ
- دو آنی از AIError در context/architecture به caller پرتاب می‌شود (خط ۲۶۹، ۳۰۸) اما چون قبلش mark_failed+save شده، resume بعدی از همان‌جا ادامه می‌دهد؛ در عوض خطای تازه‌رسیده در build_quick_map بلعیده می‌شود (خط ۵۶۰–۵۶۲) — دو استراتژی متفاوت
### `src/lazarus/engine/blueprint_runner.py`

- `import sys` استفاده نمی‌شود (خط ۲۶): کد مردهٔ جزئی؛ حذف‌پذیر.
- دوبار تکرار گیت تأیید (خط ۱۲۷–۱۳۲ در `quick` و ۲۰۹–۲۱۶ در `main`): دو نسخهٔ تقریباً یکسان از SystemExit — بدهی DRY کوچک؛ اگر پیام/شرط در آینده تغییر کند ریسک واگرایی.
- `--quick` با `--only` یا `--resume` ساکت نادیده گرفته می‌شود (خط ۲۰۲–۲۰۶): quick path به هیچ‌کدام توجه نمی‌کند و همیشه از صفر overwrite می‌کند (قرارداد quick_blueprint)؛ CLI هشداری دربارهٔ فلگ‌های بی‌اثر نمی‌دهد — ابهام UX.
- در `--validate-only` نتیجهٔ validate روی فایل ذخیره می‌شود (خط ۱۹۷): یعنی «فقط چک کن» عملاً status/blueprint را بازنویسی می‌کند؛ رفتار درست اما نام فلگ کمی گمراه‌کننده.
### `src/lazarus/engine/blueprint_stages.py`

- خط ۲ — ادعای docstring «nine build/apply stage pairs» دقیق نیست: در این فایل ۹ تابع `build_*` وجود دارد ولی فقط ۶ `_apply_*` (inventory، class_detail، methods، tables، api، use_cases)؛ `build_context`/`build_architecture`/`build_ui` apply ن
- خط ۱۹–۲۲ — import نام‌های خصوصی از برادر: `_TYPE_RULE`، `_clean`، `_as_list` و … همگی پیشوند `_` دارند و از `blueprint_units` می‌آیند. درون پکیج قابل‌دفاع، ولی دقیقاً همین قرارداد ناقص بود که T7.3 «پایان import خصوصی» را خواست؛ شکستن‌شان (ت
- خط ۱۸۴۱–۱۸۴۳ — dedup route با پسوند `-2` می‌تواند زنجیره‌ای نگردد: `while route in routes: route = f"{route}-2"` — اگر `"/x"` و `"/x-2"` هر دو موجود باشند، مسیر سوم `"/x-2-2"` می‌شود نه `"/x-3"`. نادرست نیست (unique می‌ماند) ولی غیرقابل‌پیش
- خط ۱۴۸۱–۱۴۸۳ — تداخل id در fill صفحهٔ home: اگر مدل دو صفحهٔ template=home بدهد که هیچ‌کدام روی "/" نیستند، `_quick_pages` idهای `scr_home` و `scr_home_2` می‌سازد؛ سپس fill home در `apply_quick_map` `scr_home_2` دومی را انتخاب می‌کند و دو ص
### `src/lazarus/engine/blueprint_store.py`

- خطوط ۲۲ و ۲۴ — بستن مسیر در import-time: `BLUEPRINT_PATH`/`BLANK_PATH` هنگام import ماژول از `paths` گرفته می‌شوند؛ اگر پس از آن `paths.set_workspace` صدا شود (الگوی `modules/projects.py:152` → `activate()`), مقدار پیش‌فرض پارامتر `path` در
- خطوط ۲۷–۴۴ — کرش import-time روی env بد: `int(os.environ.get(...))` بدون try؛ مقدار غیرعددی در هر یک از ۵ متغیر `LAZARUS_BP_*` → `ValueError` هنگام import و مرگ کامل فرایند قبل از هر پیام خطای معنادار.
- خطوط ۵۲–۶۲ — تطبیق زیررشته‌ای `_QUOTA_MARKS`: `str(exc)` می‌تواند متنِ پرامپت/پاسخ مدل را هم حمل کند (AIError محتوای reply را ضمیمه می‌کند). وب‌سایتی دربارهٔ «HTTP status codes» یا متنی حاوی "429"/"quota" در پاسخِ parse‌نشدنی → دسته‌بندی اش
- خطوط ۱۰۰–۱۰۴ — رکورد خرابِ غیر-dict در `failed` جاودانه است: loop شفا فقط dictها را می‌بیند (`continue` روی غیر-dict)؛ چنین رکوردی نه شفا می‌یابد نه توسط `exhausted_units`/`attempts_on` دیده می‌شود (۰ attempts) — در لجر می‌ماند و در هر save
### `src/lazarus/engine/blueprint_units.py`

- تورفتگی ناهم‌تراز docstring (خط ۱۸۰–۱۸۴): بلوک `should_stop…` یک کاراکتر از چپ خارج از قالب است — صرفاً استایل؛ خطر ندارد.
- گیت `attempts_on >= MAX_UNIT_ATTEMPTS` فقط وقتی `retry_failed` نیست (خط ۱۹۰): با `retry_failed=True` واحدهای مأیوس retry می‌شوند اما شمارندهٔ آن‌ها پاک نمی‌شود — چه کسی `clear_attempts` را صدا می‌زند؟ در store است و blueprint_engine از طریق
- شرط apply بدون guard ریسک partial-write (خط ۲۸۴–۲۹۲): اگر `apply_result` نیمه‌راه تغییر در `data` بگذارد و بعد exception بدهد، لجر با state نیمه‌اعمال‌شده save می‌شود (چون بلافاصله save نمی‌کنیم — mark_failed روی data می‌نویسد و بعداً save)
- `stopped()` سه‌بار در هر دور (خط ۲۱۴، ۲۲۴، ۲۴۱): poll مکرر باید ارزان باشد؛ اگر should_stop تماس وب سنگین بدهد گلوگاه می‌شود — در session فقط چک فلگ است، پس فعلاً بی‌خطر.
### `src/lazarus/engine/blueprint_validate.py`

- خط ۳۴۲ در برابر ۳۵۵–۳۵۸ — drift قرارداد گیت quick: `QUICK_GATE_CHECKS` فقط `("duplicates","references","endpoint_handlers")` را اعلام می‌کند، اما `validate_quick` همچنین `_check_structure` را اجرا می‌کند که علاوه بر duplicate، خطاهای `unkno
- خطوط ۲۱۶–۲۱۹، ۳۹۱–۳۹۵، ۴۰۷، ۴۲۵، ۴۳۴ — بازتولید رستر وابسته به env: `_table_batches(data)[int(rest)]` و همتاهایش فرض می‌کنند split امروز همان splitِ روزِ نوشتن چک‌پوینت است؛ اما `TABLE_BATCH`/`METHOD_BATCH`/`USECASE_BATCH` از env در import-
- خطوط ۳۸۶–۳۹۲ — parse بدون گاردِ کلید واحد: `rest.rpartition(":")` برای `methods:`؛ کلید بدشکل (مثلاً `methods::0` یا `methods:X:abc`) → `int(index)` ValueError یا `class_id=""`؛ و `batches[int(index)]` IndexError. این‌ها در `_run_units` به 
- خطوط ۴۰۰–۴۰۱ و ۴۲۷ — ایندکس مستقیم `data["architecture"]["modules"]`: اگر `architecture` غایب/بدشکل باشد، `_rebuild` با `KeyError` خام می‌میرد (در حالی که همان تابع برای «module ناموجود» `AIError` معنادار می‌سازد — ۴۰۳)؛ فقط در `_apply_rebu
### `src/lazarus/engine/compiler_engine.py`

- خطوط ۶۳ و ۶۵ — کد مرده: `SCRIPT_DIR` و `WORKBENCH` تعریف می‌شوند و هیچ‌جا (نه در این فایل، نه در کل src) مصرف نمی‌شوند؛ Grep تأیید کرد فقط نسخه‌های homonym در proposal_runner.py:50 و lib.py:36 به‌کار می‌روند. حذف بی‌خطر است؛ تا آن موقع خوان
- خط ۱۳۸۱ و ۱۶۵۴ — استثنای rom/PRELOADED: readهای `fs:` و `ram:` بدون نویسنده در `_edges` → CompileError؛ ولی بین `_prune_reads` (که فقط `ram:` گمشده را می‌برد) و `_edges`، هیچ حفاظی برای readهای `fs:` گمشده نیست. اگر selectی read `fs:x` بدهد
- خط ۱۶۱۲ — deep-copy با JSON: `json.loads(json.dumps(draft))` برای copy؛ اگر روزی داخل draft مقدار غیر-JSON-serializable باشد (مثلاً tuple در forbid — در `_draft` با `list()` تبدیل شده، سالم)، می‌شکند یا تبدیل نامرئی رخ می‌دهد (tuple→list). 
- خطوط ۱۲۸۳ و ۱۵۰۵ — وابستگی به ترتیب `isa.SECTIONS`: هر دو گروه‌بندی/زمان‌بندی روی ترتیب این tuple بنا شده‌اند؛ تغییر SECTIONS در isa بدون توجه به اینجا، گیت‌ها را بی‌ترتیب می‌کند.
### `src/lazarus/engine/compiler_runner.py`

- خط ۳۲ — `import sys` بی‌مصرف: هیچ ارجاعی به `sys` در فایل نیست (SystemExit مستقل است). کد مرده؛ حذف بی‌خطر.
- خط ۹۴ — استخراج `issues` قبل از شرط: `validation.get("issues")` همیشه خوانده می‌شود حتی اگر گزارش به آن نیاز نداشته باشد — بی‌ضرر، فقط نکتهٔ سبک.
- خطوط ۲۶۹ و ۲۷۲ — تفکیک override با مقایسهٔ رشته‌ای: `args.blueprint != BLUEPRINT_PATH` یعنی اگر کاربر دقیقاً همان مسیر پیش‌فرض را صریحاً بنویسد، به‌عنوان override تشخیص داده نمی‌شود و به `program.source.blueprint_path` رجوع می‌شود. لبهٔ خیل
- خط ۲۸۶ — exit code verify: `SystemExit(1 if problems else 0)` — برای اسکریپت‌پذیری درست است؛ اما سقف چاپ ۴۰ مشکل (۲۸۲) با `_ISSUE_CAP=200` موتور فرق دارد؛ آمار کامل در فایل می‌ماند.
### `src/lazarus/engine/editor.py`

- خط ۲۸۵ — کارایی O(N) در هر create: `_check_room` برای هر فایل جدید `self.files()` (walk کامل) صدا می‌زند؛ در پروژهٔ نزدیک به MAX_FILES=2000، این ۲۰۰۰ walk کامل است — هزینهٔ O(N²) در buildهای بزرگ. تسک T7.10/C-phase2 «کش شمارندهٔ `_check_roo
- خط ۴۷۲ — `_stamp` بدون timezone: مهرهای journal بین UTC و ساعت محیط ابهام دارند؛ در دیباگ بین ماشین‌ها گمراه‌کننده. (بدهی جزئی)
- خط ۳۹۳ — تشخیص backup-missing با تطبیق رشته: `if "backup" in str(exc).lower() and "missing" in str(exc).lower()` — شکننده: هر EditorError دیگری که کلمهٔ backup/missing داشته باشد rollback را زودتر قطع می‌کند و هر تغییر متن خطا (خط ۴۴۸) این 
- خط ۳۷۰ — `self._entries.remove(entry)`: حذف برابری دیکشنری (نه index)؛ اگر دو entry دقیقاً برابر باشند (وقوع تقریباً ناممکن به‌خاطر at/backup)، remove اولین برابر را حذف می‌کند. عملاً بی‌خطر، ولی index-based امن‌تر بود.
### `src/lazarus/engine/gates_vocabulary.py`

- هم‌پوشانی FILLER با YES/NO (خطوط ۹۴–۱۰۵ در برابر ۶۵–۸۷): `"no"`، `"yes"`، `"nope"`، `"yeah"`، `"yep"`، `"ok"`، `"okay"`، `"sure"`، `"maybe"`، `"آره"`، `"اره"`، `"اوکی"`، `"باشه"`، `"بله"`، `"حله"`، `"نه"` هم در FILLER هستند هم در YES/NO. ای
- خط ۴۳ — dict union هر بار: `{_ARABIC_TO_PERSIAN, _ARABIC_INDIC, _PERSIAN_DIGITS}` در هر فراخوانی `normalize` ساخته می‌شود (سه dict merge). فراخوانی‌های داغ (هر پیام چند بار) هزینهٔ ناچیز ولی قابل حذف (ثابت ماژولی). بدهی کارایی جزئی.
- خط ۴۷ — regex نگاه به `\w`: با `re.UNICODE`، `\w` حروف همهٔ زبان‌ها را نگه می‌دارد — درست برای فا/en/ar؛ اما حروف ترکیبی مثلZWJ یا علامت‌های نادر حذف می‌شوند. سالم.
- خط ۷۲–۷۳ — تایپوهای سوری «ادامه بذه»/«انجام بذه» (ذ به‌جای ه): انتخاب آگاهانه برای گرفتن تایپ رایج؛ ولی تایپ معکوس «بده→بذه» در مسیرهای دیگر (مثلاً «بده») پوشیده نمی‌شود — پوشش نمونه‌ای است نه کامل؛ همین heuristic بودن را deep-analysis §۲.۴
### `src/lazarus/engine/intake.py`

- کد مرده — `USEFUL_KINDS` (خط 49): در کل `src/` و `tests/` هیچ ارجاعی ندارد (راستی‌آزمایی با Grep). در `prompts/agent-B.md:39` (کارت T6.1) رسماً در فهرست «حذف مرده‌های تأییدشده» است. بدهی شناخته‌شده، هنوز حذف نشده.
- import بی‌مصرف درون-ماژول — `_CANNED` (خط 54): تنها مصرف‌کنندهٔ آن تست `tests/test_gate_vocabulary.py:107` است؛ یعنی یک API خصوصیِ ماژول عملاً به قرارداد تست گره خورده و بدون `noqa`-صرح فقط به لطف کامنت 53 از lint نجات یافته. `review_nudge`
- reply دورریز در شاخهٔ مدل (خطوط 570–575): `_register_useless` یک `_result("ask", nudge)` می‌سازد که nudge را در `self.exchanges` ثبت و `self.last` را ست می‌کند؛ سپس در شرط 573–574 یک `_result` دوم با replyِ مدل همان را بازنویسی می‌کند. نتیج
- سقف زمانی مرحلهٔ intake عملاً مرده است (خطوط 646–649 در برابر `lib.py:651/717–727`): `quick_summary` متر را `start()` نمی‌کند و `beat()`/`stop()` هم صدا نمی‌زند؛ `_started_at` همیشه `None` می‌ماند، پس `seconds` در snapshot صفر می‌ماند و سقف
### `src/lazarus/engine/isa.py`

- خطوط ۵۲، ۱۲۷، ۲۲۴–۲۲۷ — ثابت‌های اعلامی بی‌مصرف: `SEGMENTS`، `EFFECTS` و `EMITTERS` در کل `src/` و `tests/` هیچ مصرف‌کننده‌ای ندارند (Grep: تنها ردپا تعریفشان است؛ مقایسه‌های segment همه لفظی‌اند، مثلاً ۴۸۲ و ۴۹۱). `EMITTERS` به‌ویژه ظاهراً
- خطوط ۴۹۱–۴۹۶ در برابر docstring ۲۴–۲۶ — پوشش ناقص قانون «one designated owner»: `CONST_OWNER` فقط دو آدرس را قفل می‌کند؛ یک دستور می‌تواند `const:هرچیز-دیگر` را یک‌بار بنویسد و `check_protection` فقط write-once را تضمین می‌کند نه «مالک desi
- خطوط ۵۰۷–۵۰۸ — کرش روی ورودی بدشکل در `check_protection`: `parent >= addr` با addr غایب (`None`) → `TypeError` به‌جای مشکل گزارش‌شده. مسیر بروز: `compiler_runner.py:280` و `test_runner.py:906` فایل program.json روی دیسک را دوباره validate م
- خطوط ۴۶۷–۴۷۱ — addr غایب دوبار: دو دستور بدون `addr` → «two instructions share address None»؛ پیام گمراه‌کننده است (هیچ addr مشترکی در کار نیست، فیلد غایب است).
### `src/lazarus/engine/json/blueprint_blank.json`

- `load_blueprint` برای سازگاری پسین فقط `setdefault` سطح اول + `progress` را عمیق می‌کند (store خط ۸۹–۹۴): اگر اسکیمای آینده زیرشیئی مثل `data_model` کلید جدید بگیرد، `setdefault` سطح اول کل `data_model` را عوض نمی‌کند (چون از قبل dict موجود
- `schema_version = 1` و هیچ reader: کلید آینده‌نگر است اما هنوز هیچ منطق نسخه‌بندی به آن گره نخورده؛ اگر روزی v2 شود بدون dispatcher، setdefault کلیدهای v2 را به چک‌پوینت‌های v1 می‌ریزد — بدهی کوچک، ثبت‌شده.
- `progress.failed` به‌صورت object و `completed` به‌صورت list: این عدم‌تقارن عمدی است (رکورد در برابر مجموعه)؛ همهٔ مصرف‌کننده‌ها (store، runner، session) با همین شکل کار می‌کنند — ناسازگاری یافت نشد.
- ترتیب کلیدها ترتیب مراحل pipeline است (source/progress/context/architecture/classes…/validation) — خوانایی از خودِ فایل؛ هیچ مصرف‌کننده‌ای به ترتیب وابسته نیست (JSON unordered برای Python dict تا حد نگاشت key→value).
### `src/lazarus/engine/json/program_blank.json`

- program_blank.json:۲۷ — رشتهٔ جادویی `"not run"` بدون ثابت مشترک. همان پیش‌فرض در `blueprint_blank.json:35` تکرار شده و در کد با fallback خام خوانده می‌شود: `blueprint_engine.py:121` (`validation.get("status", "not run")`)، `compiler_runner
- program_blank.json:۲ در برابر proposal_blank.json:۲ — ناهم‌خوانی شمارهٔ schema (1 در برابر 2). drift نیست (شمای Proposal جداگانه ارتقا یافته) اما هیچ مستند مشترکی نسخه‌بندی سه قالب را کنار هم نگه نمی‌دارد؛ خواننده ممکن است «1» را کهنگی بپند
- program_blank.json:۹-۱۲ — قرارداد null-in/-out نامتقارن. `target.profile: null` و `target.stack: {}` در قالبند، اما مصرف‌کنندهٔ assembler (`:1000`) با `(program.get("target") or {}).get("profile")` از برنامهٔ خالی `None` می‌گیرد و به `profi
- program_blank.json:۲۴ — `est_tokens` بدون واحد/سقف در قالب. معنای واقعی‌اش فقط در کد روشن است (`_estimate`، سقف split؛ compiler_engine.py:۳۳۴ «biased high on purpose»)؛ قالب هیچ اثرگذاری ندارد، صرفاً placeholder.
### `src/lazarus/engine/json/proposal_blank.json`

- دو پرچم تأیید موازی (خطوط ۶–۷): `confirmed` و `user_confirmed` هر دو false پیش‌فرض‌اند؛ معنای تفکیک‌شان در این فایل مستند نشده و فقط از مصرف‌کننده (proposal_engine/session) قابل فهم است — سوراخ سند‌سازی شِما؛ اگر یکی deprecate شود، blank هم
- متن پرسش‌ها فقط انگلیسی: برای کاربر فارسی/عربی، این پرسش‌ها هرگز مستقیم نمایش داده نمی‌شوند (مدل پاسخ‌ها را به زبان کاربر تولید می‌کند)؛ اما اگر روزی UI بخواهد پرسش خام را نشان دهد، ترجمه‌پذیری (i18n key به‌جای رشته) لازم می‌شود. ریسک آینده
- idهای رشته‌ای ثابت: apply_change و گیت‌ها به id (`ts3`، `dm1`) تکیه دارند؛ حذف/جابه‌جایی یک آیتم در این فایل = شکست مرجع‌ها در proposalهای ذخیره‌شده. نسخه‌بندی `schema_version=2` مکانیزم مهاجرت دارد ولی هیچ کدی نسخهٔ پایین‌تر را باز-نگاشت ن
- تقارن فیلدهای گیت (sufficient/consistent/issues) روی همهٔ ۵۸ آیتم: برای آیتم‌های متا مثل «budget چیست» هم حکم سازگاری محاسبه می‌شود — طراحی ساده و یکنواخت؛ هزینه: فیلدهای خالی فراوان. بی‌ضرر.
### `src/lazarus/engine/lib.py`

- lib.py:27 — import مرده. `unicodedata` وارد شده و در کل ۲۸-۸۸۹ هیچ ارجاعی ندارد (بررسی شد). کد مردهٔ import؛ حذف بی‌خطر.
- lib.py:۱۴۰-۱۴۱ در برابر ۱۴۲-۱۴۳ — ناهمتایی `configure` روی رشتهٔ خالی. `key=""` (not-None) کلید ذخیره‌شده را پاک می‌کند و `url=""` به `DEFAULT_URL` برمی‌گردد (۱۳۹)، اما `model=""` به‌خاطر گیت `model.strip()` (۱۴۲) نادیده گرفته می‌شود. زنجیر
- lib.py:۶۵۰-۶۵۹ — شش سطر از هشت سطر `QUICK_STAGE_LIMITS` در src/ مصرف نمی‌شود. تنها `meter("intake")` (`intake.py:646`) و `meter("proposal")` (`proposal_engine.py:1147`) وجود دارد؛ blueprint/compile/assemble/build/runtime_agent/edit یا از پر
- lib.py:۸۲۶-۸۴۴ — watchdogِ سقف ۲۰۰۰ ثانیه هرگز در src/ مسلح نمی‌شود. `watchdog_start`/`watchdog_stop`/`total_over` خارج از lib فقط در `test_quick_mode.py:145-163` صدا زده می‌شوند؛ `proposal_engine.py:1146-1220` meter و `budget.save()` را دا
### `src/lazarus/engine/paths.py`

- paths.py:۳۱ و ۳۷ — `LAZARUS_WORKSPACE` فقط در import-time خوانده می‌شود. تغییر متغیر env در حین پروسه اثری ندارد؛ تنها مسیر رسمی تغییر، `set_workspace` است. با فلسفهٔ call-time در `lib.py:96-106` ناسازگار است (اینجا مسیرها فریزند، آنجا cred
- paths.py:۵۲-۵۳ — جهش `global _workspace` بدون قفل/اتمیک‌گارینتی در سطح قرارداد. خواننده‌ها (`artifact` در call-time — lib.py:886) می‌توانند در میانهٔ یک buildِ جاری workspace را عوض‌شده ببینند (`projects.activate`). امروز این رفتار مطلوبِ «
- paths.py:۵۷-۶۴ — ادعای docstring مبهم است. نقل‌قول: «Both writers in the engine (`lib.atomic_write`) already create their parent directory» — «هر دو نویسنده» گفته می‌شود اما فقط یک نام برده می‌شود؛ نام دوم (احتمالاً نویسندهٔ دیگر موتور) نام
- paths.py:۵۶-۷۱ — `artifact` هیچ‌چیز نمی‌سازد؛ قرارداد فقط برای `lib.atomic_write` برقرار است. هر نویسندهٔ مستقیم (`open()` خام) باید خودش `makedirs` کند؛ امروز همهٔ مسیرهای artifact با `atomic_write` نوشته می‌شوند، ولی گاردی در کد نیست.
### `src/lazarus/engine/profiles/__init__.py`

- بازصادراتِ تک-پروفایلی (خطوط 24–25): `LAUNCHER_FILE`/`PROTECTED_FILES` هاردکد به `flask_react_sqlite` است. قرارداد docstring («استک دوم = ماژول تازه») را در نظر بگیریم، روزی که پروفایل دوم واقعی با مجموعهٔ حفاظت‌شدهٔ متفاوت اضافه شود، این د
- KeyError به‌جای استثنای دامنه‌ای (خط 39): `get` خطای دامنه‌محور ندارد؛ فراخوانی با نام اشتباه از مسیر داده (مثلاً `program["target"]["profile"]` ساخته‌شده توسط نسخهٔ دیگر موتور) KeyError خام را در عمق `compile_blueprint`/`assemble` بلند می‌
- اثر جانبی import سنگین (خطوط 12–13): import کردن پکیج هر دو پروفایل را کامل اجرا می‌کند (شامل re/typing و ساخت همهٔ جدول‌های مپینگ پایه). برای پردازه‌های کوتاه CLI هزینه ناچیز اما غیرصفر است؛ چرخهٔ import نیست چون `quick` فقط به `_base` ارج
- ناهمگونی سبک نام (`"flask-react-sqlite"` در برابر `"flask_react_sqlite_quick"`): عمدی و در quick.py:27–29 مستند («Distinct NAME so a compiled program records which mode built it»)؛ با این حال sorted() پایه را اول می‌آورد و در `--help` CLI ن
### `src/lazarus/engine/profiles/flask_react_sqlite.py`

- خط ۵۵۱ — CORS هاردکد به `http://localhost:5173`: گام app.py «CORS restricted to http://localhost:{FRONTEND_PORT}» می‌خواهد؛ سایت publish‌شدهٔ واقعی (روی output origin 5200–5299 یا domain) از این CORS محروم می‌ماند مگر دستی تغییر — در مود st
- خط ۵۳۱–۵۳۶ — requirements بدون lock: must_include «exact versions، not ranges» است ولی تولیدشده مدل است؛ پذیرش نسخهٔ pin واقعی تست نمی‌شود (assertions فقط Flask/Flask-Cors/SQLAlchemy). ریسک reproducibility قبول‌شده.
- خط ۲۱۷–۲۲۶ — `datetime→String` در SQLAlchemy: تصمیم آگاهانه (مطابق schema) ولی معنای «String، نه DateTime» فقط در RULES.model هست؛ اگر مدل‌نویس با DateTime بنویسد، تست استاتیک assertion آن را نمی‌گیرد (assertions مدل فقط class/tablename/tab
- خط ۶۵۵–۶۵۸ — describe بدون depth: `describe()` عمق‌آگاه نیست؛ برای quick هیچ فایلی از frontend ساخته نمی‌شود ولی `target.frozen` همچنان فایل‌های فرانت را می‌شناسد — سازگار (فریز روی فایل‌های ناموجود بی‌اثر است) ولی خوانندهٔ program.json ممک
### `src/lazarus/engine/profiles/quick.py`

- quick.py:۸-۹ و ۳۲-۳۴ — docstring منسوخ دربارهٔ مصرف `NO_VENV`. نقل‌قول: «Agent C's `toolchain.build()` quick path reads `NO_VENV` off this module». واقعیت کد فعلی: `toolchain.py:244-268` (`_is_quick_build`) پرچم را از برنامهٔ کامپایل‌شده می
- quick.py:۲۳-۲۶ — آلودگی سطح. حلقه بر `dir(_base)` است: علاوه بر قرارداد واقعی، `re`، `NamedTuple` و `annotations` هم به نام‌های public این ماژول اضافه می‌شوند. بی‌ضرر امروز (شبیه importهای base می‌مانند) اما هر نام public آیندهٔ پایه — حتی 
- quick.py:۲۴ — exclude-list شکننده. فقط `NAME` و `describe` فیلتر می‌شوند؛ اگر پایه روزی ثابت هویتی دیگری اضافه کند (مثلاً `MODE`)، quick آن را عیناً با مقدار پایه re-export می‌کند و هیچ گیت/تستی هشدار نمی‌دهد (`test_quick_mode.py:348-349` ف
- quick.py:۴۱ — override بدون assert. `info["profile"] = NAME` مستقیم روی خروجی پایه می‌نشیند؛ اگر پایه کلید `profile` را شرطی کند یا نامش را عوض کند، اینجا KeyError نمی‌دهد بلکه کلید اضافی/کم‌شده بی‌صدا می‌ماند (assembler خوانندهٔ target است
### `src/lazarus/engine/proposal_engine.py`

- Import مرده — خط ۳۳: `tempfile` وارد می‌شود و در هیچ سطری استفاده نمی‌شود (تنها وقوع در کل فایل همان خط import است). بدهی آرایشی.
- `quick` پارامتر `should_stop` را می‌پذیرد و هرگز poll نمی‌کند — خط ۱۱۲۸ در برابر ۱۱۲۶-۱۲۲۳: session آن را پاس می‌دهد (session.py:583) ولی بدنهٔ quick هیچ `stopped()`/`should_stop()` ندارد؛ نتیجه: درخواست توقف در طول کالِ یک‌جابه کل کال تا ا
- شِکاف fail-safe در quick با الگوی گم‌شده — خط ۱۱۶۲: `_quick_prompt` به `blank_proposal()` (دیسک) تکیه دارد؛ اگر `proposal_blank.json` غایب باشد `FileNotFoundError` پیش از `ask_json` بالا می‌آید و چون `except` سطر ۱۱۸۸ فقط `(AIError, BudgetE
- load_proposal روی شکل بدِ JSON ممکن است کرش کند — خط ۱۰۶: نگهبان سطر ۹۹ فقط «وجود کلید» را می‌بیند؛ اگر `project_proposal` مقدار غیر-dict (مثلاً list) باشد، `.get(section, [])` در حلقهٔ ارتقای شما `AttributeError` می‌دهد و به‌جای fallback ب
### `src/lazarus/engine/proposal_runner.py`

- خط ۱۲ — import مردهٔ `sys`: در کل فایل هیچ استفاده‌ای ندارد (فقط `SCRIPT_DIR` از `os` می‌آید). کد مردهٔ قطعی.
- خط ۵۰ — ثابت مردهٔ `SCRIPT_DIR`: محاسبه می‌شود و هرگز خوانده نمی‌شود — بقایای نسخه‌های قدیمی‌تر؛ حذف امن.
- خط ۲۴ (TOKEN)-نظیر: خط ۷۶ — نام tmp ثابت `MEMORY_PATH + ".tmp"`: دو فرایند CLI هم‌زمان روی همان فایل tmp می‌نویسند؛ `os.replace` اتمیک است ولی آخرین‌نویسنده برنده و محتوای tmp ممکن است مخلوط باشد. همان الگوی ریسک هم‌زمانی که برای `modules/p
- خروج با Ctrl+C/EOF حافظهٔ مکالمه را رها می‌کند (خطوط ۲۶۹–۲۷۰، ۳۳۸–۳۴۱، ۴۲۲–۴۲۵، ۴۷۹–۴۸۲): در هیچ‌کدام `end_conversation` صدا زده نمی‌شود؛ `current` (تا ۵۰ پیام) در فایل می‌ماند و در مکالمهٔ بعدی ادغام و خلاصه می‌شود — آمیزش بین-نشستی در حاف
### `src/lazarus/engine/reference_rom.py`

- دو منبع حقیقت برای تعداد units (progress.completed در برابر grammar واقعی unit): `completed` (خط ۱۱۴۸–۱۱۵۰) کلیدهای مرحله‌ای است ("classes"، "methods"…) نه کلیدهای unit واقعی (`class:Post`، `methods:Post:0`، `inventory:m_content`…). کامنت `
- `proposal_score: 100` (خط ۱۱۴۴): فرمت با proposal واقعی که audit.status رشته است ("approved") فرق دارد؛ blueprint_engine `source.proposal_score` را از `audit.status` می‌گیرد؛ یعنی ROM در این فیلد شکل متفاوتی دارد — مصرف‌کننده‌ای که انتظار ر
- `built_at` ثابت ۲۰۲۶-۰۱-۰۱ (خط ۱۱۴۵، ۱۱۵۳): عمدی برای قطعیت (test_program_determinism به آن تکیه دارد)؛ نه باگ.
- کاور ناقص عمدی admin (خط ۹۰۱–۹۰۲): Account هیچ endpoint نوشتن ندارد؛ اگر چک پوشش admin در validate/gates نباشد این شکاف بی‌سروصدا می‌گذرد — اینجا «برنامهٔ تست» است، در کامپایلر `program.gaps` باید بگوید.
### `src/lazarus/engine/test_runner.py`

- test_runner.py:46 + 49–53 — وضعیت سراسری `results`: لایه‌ها بدون پاک‌سازی روی هم انبار می‌شوند (به عمد، برای شمارش نهایی)؛ اما اگر لایه‌ای در میانهٔ کار exception بدهد، partial-results می‌ماند و در pytest (`test_engine_selftest.py:44`) آن p
- test_runner.py:445–448 — چک دیوار یک‌طرفه است: شرط `len(calls) <= ceiling` است؛ رگرسیونی که کلاً هیچ کالی نفرستد هم سبز می‌گذرد (جبران فقط از چک بعدیِ `retried==20` می‌آید). سقف نیز از ثابت‌های env-محور `QUOTA_WALL` (blueprint_store.py:44، 
- test_runner.py:393/407/482 — AssertionError داخل worker: `blueprint_units._run_units` فقط `_Stopped/BudgetSkipped/AIError` را می‌خورد (blueprint_units.py:250-۲۶۵)؛ پس اگر یونیتِ done دوباره ساخته شود، AssertionError از `future.result()` می‌
- test_runner.py:786 — `next(...)` بدون default: یافتن instruction ورودِ چرخه با تطبیق `label.split(".part")[0] == pair["entry"]`؛ تغییر قرارداد نام‌گذاری label در کامپایلر → `StopIteration` و کرش لایهٔ کامپایلر به‌جای چک FAIL.
### `src/lazarus/modules/__init__.py`

- __init__.py:۸–۱۴ — فهرست ماژول‌ها از تاریخ مانده: چهار ماژول موجود در 5.13.3 (`runtime_agent`، `budget`، `quickbuild`، `live_edit`) در نقشهٔ docstring غایب‌اند؛ خوانندهٔ تازه از همین سند شناخت پکیج را شروع می‌کند و نیمی از محتوا را نمی‌بیند
- __init__.py:۱۶–۱۹ — ادعای «چند صد میلی‌ثانیه» بدون سنجه: هزینهٔ import زنجیره به‌عنوان انگیزهٔ سیاست ذکر شده اما عدد در ریپو سنجه ندارد؛ سیاست درست است (هر زیرماژول importهای خودش را دارد و رفتار با import تنبل درون‌تابعی تقویت می‌شود — مثل
- ریسک نقض قرارداد در آینده: هیچ تستی «خالی‌بودن این پکیج» را قفل نکرده (Grep: تستی که `dir(lazarus.modules)` یا `__all__` را ببیند وجود ندارد)؛ یک re-export سادهٔ آینده می‌تواند بی‌هشدار هزینهٔ import همهٔ مصرف‌کنندگان سبک (`projects`-only) 
- غیر-کد بودن مطلق: هر خطای syntax در سایر ماژول‌ها از این فایل عبور نمی‌کند (چیزی را import نمی‌کند) — یعنی این فایل خودش هیچ ریسکی ندارد؛ «یافت نشد» برای باگ/لبه/امنیت/کارایی.
### `src/lazarus/modules/budget.py`

- budget.py:۱۴ — ارجاع docstring به تابعی که وجود ندارد: `_from_engine()` («adapts A's object when it is importable») در هیچ‌جای این فایل (و کل ریپو) تعریف نشده است؛ کامنت ۱۶۹–۱۷۶ هم فقط از «سازنده‌ها adapter می‌شوند» می‌گوید. ادعای سازوکار ا
- budget.py:۱۴۴–۱۵۰ — کالِ شکسته هم شارژ می‌شود: `spend(1)` قبل از `ask(...)` انجام می‌شود؛ اگر `ask` استثنا بدهد (شبکه/کوتا — حتی اگر lib.ask_ai از قبل backoff زده باشد)، بودجه پس گرفته نمی‌شود؛ docstring عبارت «the call itself is charged wh
- budget.py:۴۱–۴۳ و ۱۵۷ در برابر ۱۶۵ — شکل telemetry «دقیقاً» نیست: docstring دو جا می‌گوید خروجی دقیقاً `{stage, calls, retries, seconds, degraded}` است؛ بدنه کلید ششم `degradations` را هم می‌دهد. تست‌ها با `>= set(...)` می‌سنجند (`test_fast
- budget.py:۸۲–۸۴ — خوانش `_degraded` بدون قفل: بقیهٔ خوانش‌های حساس یا زیر قفل‌اند (`telemetry`، `spend`) یا تدافعی کپی می‌شوند (`reasons`)؛ `degraded` بدون قفل می‌خواند. در CPython خواندن bool اتمیک است و اثر عملی ندارد، ولی نقض دیسیپلین خو
### `src/lazarus/modules/executor.py`

- executor.py:۸۸۹-۸۹۲ — false positive گیت نسبی برای from-import پرانتزی. `from . import (a, b)` توسط `_RELATIVE_IMPORT` می‌گیرد `group(3) = "(a, b)"` و شاخهٔ else آن را با `names.split(",")` می‌شکند ⇒ targetهای `"(a"` و `"b)"` ⇒ `exists("(a.
- executor.py:۸۵۲-۸۵۴ — کوربودن گیت ساده به import چندتایی. `_PLAIN_IMPORT` به `$` لنگر است و `[\w.]*` کاما نمی‌پذیرد ⇒ `import a.b, c.d` اصلاً match نمی‌شود و از گیت می‌گذرد (همان خانوادهٔ حفره‌ای که خط ۸۵۰-۸۵۱ فیکس‌اش را شرح می‌دهد، برای فر
- executor.py:۳۱۳-۳۱۵ — AnnAssign بدون value هم bind حساب می‌شود. `x: SomeType` (فقط annotation) در زمان اجرا `x` را bind نمی‌کند ولی `_module_level_binds` آن را bound می‌گیرد ⇒ false negative در گیت کلاس B (نامِ مصرف‌شده که فقط annotation-on
- executor.py:۱۰۳۲-۱۰۴۶ — annotationها و بدنهٔ lambda به‌عنوان بار import-time. نام‌های Load درون annotation ماژول-سطح و بدنهٔ lambda (که فقط هنگام call ارزیابی می‌شود) گیت می‌شوند؛ با `from __future__ import annotations` در فایل تولیدشده، نا
### `src/lazarus/modules/jobs.py`

- مسابقهٔ ظریف بین `finished()` و poll route (خط ۲۲۲–۲۳۹): بازگشت job تمام‌شده فقط از `_jobs` زندهٔ پروسه است؛ اگر پروسه ری‌استارت شود پاسخ‌های جمع‌نشده برای همیشه می‌روند — در docstring پذیرفته شده؛ محدودیت محصولی.
- `snapshot()` وقتی `finished` صفر است (خط ۱۵۳): elapsed را از `time.time()` می‌گیرد — درست؛ اما اگر `work` هرگز `plan` نکمنت، `total=0` می‌ماند و نوار 0/0 می‌شود؛ مصرف‌کننده‌های فعلی همیشه plan می‌کنند — فرض اسنادشده نیست، فقط عادت.
- `_finish(DONE)` با `total` و بدون `_numbered` اگر آخرین step هنوز باز باشد: قاعدهٔ «done += 1 اگر now بوم» فقط وقتی جواب می‌دهد که آخرین گام با step آغاز شده و هرگز با گام پایانی جایگزین نشده باشد؛ رفتار درست اما وابسته به نیم‌باز بودن now 
- توقف فقط با polling (خط ۲۰–۲۲): درخواست توقف بین دو گام اجرایی؛ یک گام طولانی (مثلاً install 960s) نمی‌تواند قطع شود — طراحی انتخابی؛ `should_stop` موتورها همین را به مراحل ریزتر می‌برند.
### `src/lazarus/modules/live_edit.py`

- حلقهٔ تلاش در واقع می‌تواند تا ۴ کال بخواهد (خط ۳۰۴–۳۳۷ در برابر MAX_CALLS=2): حلقهٔ بیرونی روی دو target و حلقهٔ درونی دو تلاش — ولی شارژ واقعی کال را `capped_ask = budget.wrap_ask(ask)` می‌شمارد؛ بعد از دو کال `calls_left<=0` می‌شود و تلا
- `_probe_routes` روی `localhost` فقط وقتی سرور در همین پروسه/میزبان اجراست کار می‌کند (خط ۲۴۴): در deployment واقعی اگر سرور output روی host دیگر باشد پروب می‌شکند به «no answer» — فعلاً معماری یک-پروسه‌ای است؛ ریسک آینده.
- `_parse_patch` وقتی PATH نامعتبر است به `next(iter(current))` fallback می‌کند (خط ۱۷۴): یعنی مدل با PATH اشتباه، محتوایش روی target پیشنهادی نوشته می‌شود؛ اگر مدل در fence محتوای فایل *دیگری* را داده باشد، فایل اشتباه overwrite می‌شود — گار
- `_html_ok` سطحی است (۱۹۷–۲۰۱): `<div` تک‌تکه کافی است؛ سند HTML ناقص ولی دارای div قبول می‌شود و «HTML must be a whole document» پرامپت فقط وصیت مدل است نه چک — چک واقعی در رندر و سِموک نیست (صفحه فقط منتشر می‌شود).
### `src/lazarus/modules/projects.py`

- projects.py:200–202 — tmp با نام ثابت در `set_current`: دو درخواست هم‌زمان (دو کاربر/دو تب) هر دو در `.current.tmp` می‌نویسند؛ interleave ممکن است باعث `FileNotFoundError` در `tmp.replace` شود (tmp را thread دیگر replace کرده) یا برنده‌ی آخ
- projects.py:151–152 — `activate` state global پروسه را تغییر می‌دهد: `paths.set_workspace` global است؛ دو بیلد هم‌زمان در یک پروسه (job threads) workspace یکدیگر را بازنویسی می‌کنند. docstring خودش می‌گوید فراخوان‌ها مسیر را صریح می‌گذرانند
- projects.py:108–120 — `create(name=...)` نام جدید را ذخیره نمی‌کند: اگر متادیتا از قبل باشد، `name` پاس‌شده فقط `_name` حافظه را عوض می‌کند و دیسک کهنه می‌ماند؛ فراخوانی بعدیِ `load()` + `name` property نام قدیمی را برمی‌گرداند. `session._b
- projects.py:134–139 — `set_name` read-modify-write بدون قفل: rename هم‌زمان با `create` اولِ پروژه‌ای دیگر روی همان فایل نمی‌افتد (هر پروژه متادیتای خودش را دارد) اما rename هم‌زمانِ دوتایی آخرین‌نویس برنده است؛ فیلدهای آیندهٔ متادیتا در ای
### `src/lazarus/modules/quickbuild.py`

- تداخل slug «index» و overwrite صفحهٔ خانه — `_slug`:۲۱۱ + `page_plan`:۲۳۹-۲۵۴ + `render_site`:۵۲۱-۵۲۲. صفحهٔ خانه مستقیماً با `slug="index"` به plan می‌رود و `used` را پر نمی‌کند؛ گارد `while slug in used and slug != "index"` عمداً اجازه می
- دوبار `_context` در هر render — `render_site`:۵۱۸-۵۱۹ + `page_plan`:۲۲۸. `page_plan` خودش `_context` را صدا می‌زند؛ `render_site` اول خودش یک بار صدا می‌زند → ۶ فایل‌خوانی JSON به‌جای ۳ در هر build و دو snapshot از blueprint؛ اگر blueprint 
- `_body_home`:۳۸۵-۳۸۶ کد مرده. `[(…) for … in enumerate(ctx["features"])] or []` — comprehension روی لیست تهی خودش `[]` می‌دهد؛ `or []` بی‌اثر است (در `_body_about`:۴۱۰-۴۱۱ هم بدون `or []` همان معناست). نشانهٔ منشأ copy-paste.
- `_body_auth`:۴۶۰-۴۷۳ بدون `_api_section`. نُه سازندهٔ دیگر بخش API/وضعیت زنده را دارند؛ صفحهٔ auth ندارد. احتمالاً عمدی (فرم ورود بی‌نیاز از جدول API) اما با قرارداد ضمنیِ «هر صفحه صداقت API را نشان می‌دهد» ناسازگار است و در تست‌ها هم قفل ن
### `src/lazarus/modules/repair.py`

- repair.py:70–72 — کامنت یتیم (کد مردهٔ مستنداتی): بلوک کامنت «Files that must never be rewritten by a repair…» دیگر هیچ ثابتی زیرش تعریف نشده؛ فهرست واقعی از `profiles.PROTECTED_FILES` می‌آید (خط ۴۸). تست `test_shared_tools.py:63-64` نبودِ 
- repair.py:284–285 — stem-matching نام فایل با پسوند را می‌شکند: در `_locate`، برای `where` بدون `/` (مثل `"auth.py"`)، `text.rsplit(".", 1)[-1]` مقدار `"py"` می‌دهد → `_snake("py")="py"` → تطبیق stem با `"py"` عملاً هیچ‌وقت فایلی پیدا نمی‌ک
- repair.py:359 — `lstrip("./")` بیش از حد حذف می‌کند: هر توالی نقطه و اسلش پیشرو را می‌خورد؛ مسیر `"../x.py"` یا `".../x.py"` به `"x.py"` تبدیل و ممکن است فایل اشتباهی مقصر اعلام شود (لبهٔ خطای نادر اما واقعی). فیلتر ضد-مطلق بعدش (خط ۳۶۰) فق
- repair.py:142/158/224 + بخش ۵ — معنای `fixed` در خروجی `run`/`from_todo` تاریخی است: `self.fixed` از state دیسک بار می‌شود (خط ۱۵۹) و هرگز بین jobها خالی نمی‌شود؛ پس `outcome["fixed"]` که `session.py:951-958` برای پیام «N فایل اصلاح شد» می‌
### `src/lazarus/modules/runtime.py`

- سرور یتیم در timeout بوت — `start`:۵۶۷ در برابر `stop`:۵۸۵-۵۹۸. در مسیر timeout، پروسه هنوز زنده است اما `_running` هرگز پر نشده (ثبت فقط در موفقیت، خط ۵۵۹) و `_record` هم نشده (۵۶۰). پس `stop(src)` نه handle‌ای می‌یابد و نه pidfile‌ای → Fa
- نشت fd log در مسیر موفق — `start`:۵۳۶ و ۵۵۹-۵۶۴. `log = open(...)` در هر سه مسیر شکست بسته می‌شود (۵۴۶/۵۵۳/۵۶۸) اما در مسیر موفقیتِ بازگشتی در ۵۶۴ هرگز `close` نمی‌شود؛ هر start موفق یک فد باز در فرایند لازاروس می‌گذارد (تا GC/C lose تفسیری
- بلع `TypeError` واقعی در seed — قالب `_prepare`:۱۳۴-۱۴۱. `try: entry() except TypeError: entry(app)` هر `TypeError` پرتاب‌شده از *درون* seed را هم «امضای نادرست» پنداشته با `app` دوباره صدا می‌زند؛ خطای دوم (و پیام `[serve] … did not comple
- شکستن هویت با مسیرهای دارای فاصله — `_process_identity`:۳۰۴ ↔ `_is_ours`:۳۱۷-۳۲۱. مسیر fallback `ps` خروجی را با `.split()` (whitespace) می‌شکند؛ در پروژه‌ای با فاصله در مسیر، توکن/`serve.py` به‌عنوان المنت دقیق پیدا نمی‌شود → `_is_ours`=Fa
### `src/lazarus/modules/runtime_agent.py`

- runtime_agent.py:113 — `Repair(project_src.parent.parent)` دو خطا در یک خط: (الف) `Repair.__init__` روی ورودی `project.src` را می‌خواند (`repair.py:131-132`)؛ اینجا یک `Path` پاس می‌شود → `AttributeError: 'PosixPath' object has no attribute
- runtime_agent.py:216 + 151 — حلقه «ری‌استارت» ندارد و premise حلقه برقرار نیست: با `_site_process=None` (وضعیت wiring استاندارد، چون `toolchain.py:803` فقط url می‌دهد) `_restart_site` no-op است و Flaskِ در حال اجرا کد بازنویسی‌شده را نمی‌بی
- runtime_agent.py:328-349 ↔ 102 — wiringِ quick هرگز عامل را اجرا نمی‌کند: `_run_runtime_agent_quick` فقط kwargs از فهرست `("max_rounds","rounds","ask","job","project","src")` می‌سازد (`toolchain.py:337-343`)، ولی امضای `run(project_src, ask
- runtime_agent.py:29 — `RESERVE` کد مردهٔ نام‌دار: هیچ مصرف‌کننده‌ای در `src/` و `tests/` ندارد (Grep)؛ کامنتش («رزرو توسط Repair اعمال می‌شود») نادرست است — Repair چیزی از این ثابت نمی‌داند؛ بودجهٔ نمونهٔ Repair ساخته‌شده در خط ۱۱۳ از پیش‌ف
### `src/lazarus/modules/session.py`

- مسابقهٔ read-modify-write در غیاب job (خطوط ۳۸۷-۳۹۰، ۲۹۹-۳۰۳، ۳۱۸-۳۲۲، ۴۱۴-۴۱۶): «تنها نویسنده بودنِ نخ job» فقط تا وقتی job اجراست برقرار است. دو POST هم‌زمانِ `/api/chat` در سرور threaded (بدون job فعال) هر دو همان `session.json` را می‌خو
- کلید مردهٔ `starting` (خطوط ۱۲۹ و ۲۰۳): در کل فایل هیچ `_text("starting")` وجود ندارد (grep کل فایل: فقط تعریف). کد مردهٔ بی‌ضرر ولی باید حذف یا وصل شود.
- وضعیت جادویی `"done"` (خطوط ۹۶۰ و ۱۰۳۲): سه وضعیت ثابت‌شده داریم (`CHAT/WORKING/ERROR`، خطوط ۵۶-۵۹) اما وضعیت موفقیت پایان job رشتهٔ خام `"done"` است — همان چیزی که صفحه رویش انشعاب می‌کند (کامنت ۵۶). typo-پذیر؛ یک ثابت `DONE` باید اضافه شو
- خلاصه‌سازها دوزبانه (خطوط ۱۲۸۵-۱۲۹۱، ۱۳۰۲-۱۳۱۰، ۱۳۳۰-۱۳۳۸): بولت‌های `_describe_proposal/_describe_blueprint/_describe_program` انگلیسی سخت‌کد‌شده‌اند («failed the quality gates…»، «⚠ N units did not finish») حتی برای کاربر فارسی. همین ردهٔ
### `src/lazarus/modules/toolchain.py`

- `_program_source` بدون مصرف‌کننده (خط ۲۳۹–۲۴۱): تعریف شده و در هیچ‌جای src/tests نامش نیست (Grep) — کد مردهٔ احتمالی از دورهٔ فیکس 8486d8c؛ فقط `_program_record` مصرف می‌شود.
- گام "serve" با نام ضمنی: `_build_quick` و `build` بر `s.name == "serve"` تکیه دارند در حالی که Stepهای serve در `runtime.py:519–569` ساخته می‌شوند — کوپلینگ رشته‌ای بین دو ماژول بدون ثابت مشترک؛ تغییر نام در runtime این دو را بی‌صدا می‌شکند
- تکرار دوباره‌ای `record(imported)` بعد از converge در quick (خط ۴۱۹–۴۲۴): `_quick_converge` نتیجهٔ آخر را برمی‌گرداند و دوباره record می‌شود؛ قبلش `import_check` اولیه record نشده — پس در لگ فقط نسخهٔ نهایی می‌نشیند؛ درست اما جزئی: تاریخچهٔ
- `converge` در standard بدون سقف دور مستقل (خط ۷۱۶–۷۳۸): فقط بودجه (calls_left) و «هیچ فایلی فیکس نشد» متوقفش می‌کند؛ در برابر `_quick_converge` که کپ دور صریح دارد — عمدی (spec: استاندارد بودجهٔ بلندتر دارد) اما ناهم‌ساخت دو حلقه، خواننده ر
### `src/lazarus/skills.md`

- بی‌خوانندهٔ کامل در کد (یافتهٔ اصلی): هیچ فایل py به آن ارجاع نمی‌دهد؛ در wheel هست (pyproject خط ۴۶) اما محتوایش هرگز توسط موتور خوانده نمی‌شود؛ وضعیت رسمی «memo کوچک» (prompts/agent-B.md خط ۴۱). ریسک: خوانندهٔ بیرونی ممکن است گمان کند موت
- هم‌پوشانی/واگرایی ظریف با قالب‌های واقعی: مهارت‌های ۸ نوعی نام می‌برد (داشبورد با نمودار/جدول) که در ۱۰ قالب صفحهٔ `PAGE_TEMPLATES` (blueprint_stages) و بستهٔ quickbuild به همین شکل یک‌به‌یک نیستند؛ سند پیش از quick نوشته شده و به‌روزرسانی 
- قرارداد «یک فایل کامل» (خط ۶۷): در مود quick هنوز رفتار سمتِ صفحه‌ها است؛ اما از 5.13.0 سایت‌های quick چندفایلی‌اند (backend/ + frontend/dist)؛ جملهٔ سند فقط دربارهٔ فایل صفحهٔ HTML صادق است — ابهام مفهومی کهنه.
- OpenCode Zen در فهرست API (خط ۱۰۰): نام ارائه‌دهندهٔ پیش‌فرض فعلی lib؛ سازگار با lib.py — ناسازگاری یافت نشد.
### `src/lazarus/web/__init__.py`

- هیچ re-exportی ندارد: برخلاف `core/__init__.py`؛ یعنی `import lazarus.web` هیچ چیز کاربردی نمی‌دهد — رفتار عمدی و سازگار با سبک `modules/`؛ مشکل یافت نشد.
- هیچ گارد نسخه/خطر importی: import کردن `lazarus.web` حتی بدون flask بی‌هزینه است (وابستگی flask فقط هنگام import `lazarus.web.app` لود می‌شود) — رفتار درست برای `--version` سبک در `__main__`.
- TODO / کد مرده / ریسک امنیتی / ناسازگاری: یافت نشد.
### `src/lazarus/web/app.py`

- عدم وجود SSE — ناهم‌خوانی مفهومی (کل فایل): نظارت بر پیشرفت فقط با polling (`GET /api/build/<job_id>`، خط 888–944) پیاده شده؛ هیچ route `text/event-stream` یا `EventSource` وجود ندارد. هر poll کل snapshot + بلاک `fm` را از نو می‌سازد (خط 91
- گم‌شدن پیام کاربر در خطا (خط 859–865): `_remember("user", msg)` (خط 866) فقط بعد از موفقیت `handle` اجرا می‌شود؛ اگر `Session.handle` استثنا بدهد، پیام کاربر هرگز وارد تاریخچه نمی‌شود و ترانسکریپت نوبتِ خراب را از دست می‌دهد.
- ناسازگاری قرارداد خطای HTTP (خطوط 954، 959، 968، 996، 1002، 1016، 1033، 1036، 1047، 1050، 1071، 1092، 1105، 1146): اکثر خطاهای APIهای تنظیمات با HTTP 200 + فیلد `error` برمی‌گردند، در حالی که `/api/chat` از 400/401/429/500 و `/api/build` از
- `/api/add-model` گارد مقصد ندارد (خط 1085–1094): می‌توان کلید API را برای URL `http` غیرلوکال ذخیره کرد؛ `_key_destination_error` فقط در لحظهٔ *ارسال* (خط 957، 1000) اعمال می‌شود. اگزفیلوشن مسدود است ولی کلید روی URL نامطمئن انبار می‌شود؛ ب
### `src/lazarus/web/static/fonts/JetBrainsMono-Variable.woff2`

- نبود نسخهٔ TTF پشتیبان برای این خانواده: برخلاف دو خانوادهٔ دیگر (TTF)، فقط woff2 وجود دارد؛ مرورگرهای بسیار قدیمیِ بدون پشتیبانی woff2 (مثلاً IE11) به فونت پشتیبان عمومی `monospace` می‌افتند. با پشتیبانی امروزی woff2 تقریباً فراگیر، ریسک ع
- ادعای پوشش وزنی کامنت fonts.css:8 («300..900») با بازهٔ این نما (`100 800` در fonts.css:33) نمی‌خواند: اگر UI روزی مونو با وزن 900 بخواهد، در 800 کلمپ می‌شود (+ احتمال synthetic-bold). امروز هیچ `font-weight ≥ 800` در قالب‌ها نیست (Grep: بد
- آستانهٔ تست >۵۰,۰۰۰ بایت (test_fonts.py:44) فاصلهٔ زیادی با حجم واقعی دارد: فایل ۱۱۳,۶۷۲ بایتی حتی اگر نیمه‌اش خراب/جایگزین شود باز هم تست را می‌گذرد؛ گیت حافظه‌ای قوی نیست (ایراد تست است نه فایل).
- چیز باندل‌نشده: طبق README.md:3–4 متن لایسنس OFL کنار فونت‌ها باندل نشده («license text lives with each upstream project») — برای شرط توزیع مجدد OFL 1.1 بهتر است متن لایسنس کنار باینری‌ها یا پیوند پایدار در README باشد؛ بدهی لایسنسی خفیف مش
### `src/lazarus/web/static/fonts/README.md`

- شکاف لایسنسی بالقوه (README.md:3–4): متن می‌گوید «متن لایسنس نزد هر پروژهٔ بالادستی زندگی می‌کند» — یعنی `OFL.txt` در همین پوشه باندل نشده (LS پوشه تأیید می‌کند: فقط ۵ فایل). متن OFL 1.1 در بند ۱ برای توزیع مجدد مشروط است به اینکه «هر نسخه 
- ناسازگاری ظریف بین README.md:13 و واقعیت آزمون: ادعا «`fonts.css` تنها فایلی است که به آن‌ها ارجاع می‌دهد» — در محدودهٔ `src/` درست است (Grep تأیید: تنها `fonts.css:19,27,35`)، اما `tests/test_fonts.py:18–19` نام هر سه فایل را می‌شناسد و آن
- ادعای «هر وزنی که UI استفاده می‌کند» بدون عدد (README.md:5): سند بازهٔ وزنی را نمی‌گوید؛ `fonts.css:8` بازهٔ «300..900» را می‌گوید ولی descriptor واقعی Space Grotesk ‏`300 700` است (fonts.css:17) و JetBrains Mono ‏`100 800` (fonts.css:33). 
- عدم اشاره به قرارداد fallback فارسی: fonts.css:10 نقش Vazirmatn را «اولین fallback متن RTL» می‌گوید، اما فقط `base.html:29,103,114` زنجیرهٔ کامل `'Space Grotesk', 'Vazirmatn', sans-serif` را دارند؛ `login.html:12`، `setup.html:12` و بقیه فق
### `src/lazarus/web/static/fonts/SpaceGrotesk-Variable.ttf`

- عدم انطباق بازهٔ وزنی اعلام‌شده با کامنت (fonts.css:17 و :8): نما `300 700` است ولی کامنت «300..900» ادعا می‌کند؛ این فایل اگر وزن 800/900 بخواهد پوشش ندارد و مرورگر synthetic اعمال می‌کند. Grep قالب‌ها: امروز هیچ `font-weight: 800|900` وجو
- حجم بزرگ‌تر از حد لازم برای لاتینِ صرف: 136,676 بایت فونت لاتینِ تک‌اسکریپت است؛ با `unicode-range` (مثلاً فقط Latin/لاتین پایه) می‌شد بار شبکه را کاهش داد. نبود `unicode-range` در fonts.css یعنی هر مصرف‌کنندهٔ واقعیِ این خانواده کل فایل را
- فرمت legacy در fonts.css:19: رشتهٔ `format('truetype-variations')` سینتکس قدیمی است (استاندارد جدید: `format('ttf') tech('variations')`)؛ همهٔ مرورگرهای فعلی می‌پذیرند، فقط نکتهٔ نگهداشت آینده.
- بدهی لایسنسی مشترک: متن OFL 1.1 کنار فونت باندل نشده (README.md:3–4 آن را به مخزن بالادستی واگذار می‌کند؛ LS پوشه: فایل لایسنس در پوشه نیست) در حالی که `pyproject.toml:45` باینری را داخل wheel توزیع می‌کند — برای انطباق کامل OFL، همراه‌داشت
### `src/lazarus/web/static/fonts/Vazirmatn-Variable.ttf`

- قرارداد «اولین fallback برای RTL» نیمه‌باجرا است (fonts.css:10 در برابر قالب‌ها): فقط `base.html:29,103,114` زنجیرهٔ `'Space Grotesk', 'Vazirmatn', sans-serif` را دارند؛ `login.html:12`، `setup.html:12`، `settings.html:22` و `chat.html:27,9
- هزینهٔ انتقال بدون `unicode-range` (fonts.css بلوک ۲۲–۲۸): فونت بدون تعریف زیرمجموعهٔ یونیکدی است؛ نخستین نیاز فارسی یعنی دانلود کامل ۲۴۱,۳۲۸ بایت (تبدیل به woff2 می‌توانست ≈ ۵۰–۶۰٪ کوچک‌تر شود — مقایسه با مونو: TTF بد نیست اما woff2 پروژه 
- ناسازگاری ظریف کامنت/دیسکریپتور (fonts.css:8 در برابر :17,:25,:33): کامنت «300..900» می‌گوید؛ این نما واقعاً `100 900` است پس «900» فقط اینجا معنا دارد — بازهٔ پایینِ 100/300 هم با وزن‌های به‌کاررفتهٔ UI (≥300) هم‌خوان نیست؛ ادعای کلی کامنت
- بدهی لایسنسی مشترک: متن OFL کنار فونت باندل نشده (README.md:3–4؛ LS پوشه: ۵ فایل، بدون لایسنس) در حالی که `pyproject.toml:45` آن را در wheel توزیع می‌کند.
### `src/lazarus/web/static/fonts/fonts.css`

- ناسازگاری کامنت با descriptor (fonts.css:8 در برابر :17 و :33): کامنت ادعا می‌کند بازهٔ «300..900» پوشش داده می‌شود، اما Space Grotesk فقط `300 700` است و JetBrains Mono ‏`100 800`؛ فقط Vazirmatn واقعاً `100 900` است. امروز (Grep: هیچ `font
- قرارداد fallback فارسی فقط در base.html برقرار است (fonts.css:10 در برابر قالب‌ها): کامنت Vazirmatn را «اولین fallback متن RTL» می‌نامد، اما فقط `base.html:29,103,114` زنجیرهٔ `'Space Grotesk', 'Vazirmatn', sans-serif` را دارد؛ `login.html:
- سینتکس قدیمیِ `format('truetype-variations')` / `format('woff2-variations')` (خطوط ۱۹، ۲۷، ۳۵): این رشته‌ها نسخهٔ legacy سینتکس CSS Fonts 4 هستند؛ نگارش استاندارد جدید `format('ttf') tech('variations')` / `format('woff2') tech('variations')
- نبود `unicode-range` (کل فایل): هیچ descriptor محدودهٔ یونیکدی تعریف نشده. پیامد عملی مثبت: مرورگر فونت را فقط وقتی می‌گیرد که خانواده واقعاً برای رندر گلیفی انتخاب شود (در base.html چون Vazirmatn دومین fallback است، فایل ۲۴۱KB فقط برای متن
### `src/lazarus/web/templates/admin.html`

- خط ۸۱۴ (`app.py`) / متغیر مردهٔ `config`: روت `admin()` در `app.py:813-814` مقدار `config=cfg().public_data()` را پاس می‌دهد ولی هیچ `{{ config... }}` در این قالب نیست — بار اضافی و بالقوه گمراه‌کننده در context (اگر روزی `public_data` چیزی
- خط ۱۱۳ — نبود `url_for` و نبود کدگذاری URL: همهٔ مقصدها hardcode اند (`/admin/chat` ×۳، `/admin/settings`، `/admin/settings/api`، `/logout`)؛ تغییر نام روتهای `app.py:816/822/828/795` این صفحه را بی‌صدا می‌شکند. ضمناً `{{ site.file }}` فقط 
- خط ۱۴۳ — `style="all:unset"`: حذف کامل استایل پیش‌فرض دکمه، outline فوکوس را هم می‌برد → ریسک دسترس‌پذیری کیبورد در تنها اکشن تغییردهندهٔ حالت.
- خطوط ۸۶–۸۸ و ۹۶–۹۸ — آمارهای نمایشی: «Online / Server Status» و «AI / Engine» ثابت‌اند و هیچ health-check پشتشان نیست؛ فقط «Sites Built» واقعی است. گمراه‌کننده نیست (کامنت ۱۴۹–۱۵۲ فلسفه را اعلام می‌کند) اما کارت اول ادعای وضعیت زنده می‌نمای
### `src/lazarus/web/templates/api_settings.html`

- خط ۲۸۹ — `location.reload()` بی‌قید و شرط در `useSaved`: reload داخل `.then` و بعد از ست‌کردن متن نتیجه اجرا می‌شود و روی مسیر خطا (`d.ok` falsy) هم اتفاق می‌افتد؛ یعنی پیام `d.error` هرگز دیده نمی‌شود و کاربر «چیزی نشد» می‌بیند. reload بای
- خط ۲۹۲ — `removeSaved` بدون confirm و بدون error-path: تنها عمل مخرب صفحه هیچ تأییدی ندارد (برخلاف test/use که `confirm` دارند)؛ `.then(()=>loadSaved())` هم `d.ok`/`d.error` را نادیده می‌گیرد — خطای سرور (مثل «ایندکس نامعتبر است» در `app.py
- نبود `.catch()` در هر ۶ زنجیرهٔ fetch (۱۵۸–۱۶۲، ۱۹۹–۲۰۳، ۲۰۶، ۲۷۴–۲۷۷، ۲۸۶–۲۹۰، ۲۹۲): قطع شبکه یا پاسخ غیروجسون، UI را در حالت loading رها می‌کند («Fetching models...»، «Testing X...» برای همیشه)؛ در `testSaved`/`useSaved` وقتی `d` شیء نباش
- خطوط ۱۹۵–۲۰۴ / روتهٔ `app.py:1085-1094` — ذخیرهٔ بی‌گیت: `add-model` فقط حضور سه فیلد را چک می‌کند و گیت `_key_destination_error` را رد می‌کند (ذخیره ارسال نیست — ناهماهنگی عمدی ولی مستندنشده)؛ نتیجه: می‌توان مدلی با URL غیرمجاز ذخیره کرد ک
### `src/lazarus/web/templates/base.html`

- CSS مرده (خطوط ۱۲۲–۱۲۵، ۱۲۷–۱۳۱، ۱۳۲، ۱۳۴–۱۳۵): Grep در کل `templates/` نشان می‌دهد هیچ قالبی از `.btn-blue`، `.btn-red`، `.error`، `.success`، `.card`، `.row`، `.text-center`، `.mt-1`، `.mb-1` استفاده نمی‌کند (login/setup خودشان `.error-ms
- بلاک مردهٔ `{% block scripts %}` (خط ۲۲۵): هیچ‌یک از ۷ فرزند آن را override نمی‌کند — تمام JS فرزندان داخل `content` است؛ نقطهٔ الحاق نام‌استفاده.
- خط ۸۸ — `.blob { transform: scale(0.5) }` بی‌اثر در موبایل: هر چهار بلاب با `animation: blobMoveN infinite` حرکت می‌کنند و keyframeها در هر فریم `transform` را بازنویسی می‌کنند؛ پس scale ثابتِ media-query هرگز دیده نمی‌شود (فقط ابعاد کاهش‌ی
- خط ۲۱۱–۲۲۱ — wrapper با ورودی Request-object می‌شکند: اگر کسی `fetch(new Request(url,{method:'POST'}))` بزند، `opts` خالی است و `opts.method` تعریف‌نشده → 'GET' → هدر CSRF اضافه نمی‌شود → `csrf_protect` (app.py:589-591) با 400 رد می‌کند. در
### `src/lazarus/web/templates/chat.html`

- Context مردهٔ رندر (app.py:820 ↔ کل فایل): سرور `config=cfg().public_data()` می‌فرستد اما قالب هیچ `{{ }}` ندارد (فقط ۴ تگ Jinja در ۱/۲/۴/۷۰۱ — راستی‌آزمایی Grep). کل داده از fetch می‌آید؛ نتیجه: رندر اولیه همیشه اسکلت خالی است، state درون 
- متغیر CSS تعریف‌نشده — chat.html:106: `background:var(--surface-1)` در `:root` پایه (base.html:12-26) وجود ندارد → پس‌زمینهٔ ستون پیش‌نمایش به transparent fallback می‌کند و رنگ قصدشده هرگز اعمال نمی‌شود. بی‌صدا و بدون تست.
- `job.over_budget` هیچ تولیدکننده‌ای ندارد — chat.html:480: Grep کل `src/`: تنها وقوعِ `over_budget` همین خط است؛ `Job.snapshot()` (jobs.py:143-154) چنین فیلدی نمی‌فرستد و app.py هم اضافه نمی‌کند → کلاس `over` روی گره هرگز ست نمی‌شود و fill 
- خطای خام/انگلیسی به‌جای پیام فارسی سرور — chat.html:569 و ۶۳۲: ترتیب `data.error||data.response` خطا را مقدم می‌دارد؛ اما سرور در poll پایان‌یافته `error=job.error` خام (app.py:۹۴۱) و پاسخ فارسی دوستانهٔ `❌ …` را در `response` می‌گذارد، و د
### `src/lazarus/web/templates/error.html`

- دوزبانه‌ی ناهماهنگ (خطوط ۷ و ۸): تیتر انگلیسی «Something broke» درست بالای پیام فارسی «خطای داخلی سرور؛ لطفاً دوباره تلاش کنید.» می‌نشیند — کاربر فارسی‌زبان صفحه‌ای می‌بیند که نیمی از پیامش را نمی‌فهمد؛ نشانهٔ این است که `message` فقط از یک
- لینک «Back home» گمراه‌کننده ممکن است (خط ۹): مقصد `/` است که وقتی سایتی تولید شده باشد لندینگِ سایت کاربر را سرو می‌کند نه داشبورد (`app.py:724-726` و رفتار `/`)؛ پس از یک خطای ۵۰۰ در میانهٔ کار ادمین، «Back home» ممکن است به سایت تولیدشده
- بدون هدایت خطا به context (خط ۸): `message` همیشه همان رشتهٔ ثابت `app.py:710` است؛ قالب ظرفیت نمایش نوع خطا (مثلاً تفاوت ۴۲۹ throttle و ۵۰۰) را دارد ولی روت هیچ تمایزی نمی‌فرستد — قابلیت استفاده‌نشده، نه باگ.
- ۴۰۴ بدون صفحهٔ اختصاصی: خطای مسیر ناشناخته به این قالب نمی‌رسد (فقط `errorhandler(500)` در `app.py:694` وجود دارد؛ «Not found»های `app.py:480/487/906` پاسخ‌های داخلی API/اجرا هستند) → کاربر ۴۰۴ پیش‌فرض Flask (مونوکروم، خارج از برند) می‌بیند
### `src/lazarus/web/templates/index.html`

- خط ۱۲ — ساخت لینک با الحاق رشته‌ای و بدون encoding: `{{ output_url }}preview/{{ site.file }}` نه `url_for` است و نه percent-encoding؛ `site.file` از `relative_to(...).as_posix()` می‌آید (app.py:719-720) و می‌تواند شامل `/` (زیرپوشه) یا فاصل
- خطوط ۱۵۶-۱۵۷ — کد مردهٔ CSS: قواعد `.home-icon` و `.home-icon svg` در media query هیچ عنصر متناظری در مارک‌آپ ندارند (هیچ `home-icon` دیگری در فایل نیست) — باقی‌ماندهٔ نسخهٔ قبلی هیرو.
- خط ۲۳۸ — مقداردهی مردهٔ `delay = 80`: اولین مصرف `delay` داخل `type()` پیش از هر `setTimeout` بازنویسی می‌شود؛ initializer بی‌اثر است.
- خطوط ۵-۱۸ — پنهان‌شدن کامل ناوبری محتوایی در حالت گالری: به‌محض وجود یک فایل html در output_dir، هیرو، CTA و هر سه چیپ لینک حذف می‌شوند و کاربر فقط فهرست سایت‌ها را می‌بیند؛ رفتار عمدی و قفل‌شده با تست (test_cleanup.py:49-59) اما ناوبری به 
### `src/lazarus/web/templates/login.html`

- خطوط ۱۳۴-۱۴۲ و ۱۵۲-۱۶۰ — بازاریابی ناهمسو با کد (C1 در docs/reviews/zone-4-crosscheck.md:34): «Ghost Mode ensures your prompts are never stored. Zero-retention by design» در حالی که هر پیام چت در `~/.lazarus/memory/conversations.json` ذخیره
- خطوط ۱۲ و ۸۰ — fallback فونت فارسی ناقص در برابر `{{ error }}` فارسی: زنجیرهٔ فونت فقط `'Space Grotesk', sans-serif` است؛ ولی این صفحه در runtime رشتهٔ فارسی رندر می‌کند (app.py:784 «تلاش زیاد. ۵ دقیقه دیگر امتحان کنید.» و app.py:792 «نام ک
- خط ۱۰ — کپی پالت از base.html: ۱۳ متغیر تکرار شده؛ هر تغییر پالت در base.html باید دستی اینجا هم اعمال شود و هیچ گیت تستی هم‌خوانی را نمی‌سنجد (ریسک drift دوپاره‌شدن هویت بصری). ضمناً `--surface-3` و `--border` هر دو `#27272a` — یکی احتمالا
- خطوط ۸۲-۸۶ و ۱۹۹ — کد مردهٔ پس از حذف اسپینر: `.security-check`، `.spinner`، `@keyframes sh`، `@keyframes sp` بدون هیچ عنصر متناظر؛ `id="submitBtn"` (خط ۱۹۹) هم دیگر از JS مصرف نمی‌شود (کامنت ۲۱۲-۲۱۶ تأیید می‌کند مصرف‌کنندهٔ قبلی حذف شده).
### `src/lazarus/web/templates/settings.html`

- خطوط ۱۵۹ و ۱۶۸ — fetch بدون `.catch()` در changePassword/changeUsername: برخلاف `saveDepth` (۱۵۲) و `loadStats` (۱۴۳)، شکست شبکه/پاسخ غیر-JSON اینجا unhandled rejection است؛ کاربر هیچ بازخوردی نمی‌گیرد و فیلدها سر جای خود می‌مانند. الگوی در
- خطوط ۱۱۸-۱۱۹ — پیش‌فرض «standard» فقط از ترتیب DOM استنباط می‌شود، نه از بک‌اند: مقدار واقعی `build_depth` در data از لحظهٔ ساخت کانفیگ وجود دارد و پیش‌فرضش «quick» است (config.py:99؛ بازنویسی با `/api/save-depth` در app.py:1147)، پس حالت ع
- خطوط ۲۹-۳۰ و ۳۶-۴۰ — کد مردهٔ CSS: `.btn-secondary` و تمام بلوک `.settings-link` (۴ قاعده) هیچ عنصر متناظری در مارک‌آپ ندارند — باقی‌ماندهٔ نسخه‌ای که لینک‌های ناوبری در همین صفحه بود.
- خطوط ۱۳-۱۵ — انتخابگر nth-child ناسازگار با DOM فعلی: `.settings-card:nth-child(2/3/4)` فرزندان ۲ تا ۴ ظرف `.settings` را هدف می‌گیرند؛ چون `.settings-header` فرزند ۱ و کارت‌ها فرزندان ۲-۵ هستند، کارت چهارم (Build Depth) هرگز تأخیر نمی‌گیرد
### `src/lazarus/web/templates/setup.html`

- پوشش تست صفر برای این مسیر/قالب (یافتهٔ مهم): Grep در tests/ هیچ `client.get/post("/admin/setup")`ای پیدا نمی‌کند؛ تنها اشاره، کامنت docstring در test_web_security.py:58 است. جریان first-run (گیت is_first_run، اعتبارسنجی سه‌مرحله‌ای، comple
- متغیر مردهٔ context — `success`: روته در هر چهار نقطه `success=False` پاس می‌دهد (app.py:755/758/761/769) اما قالب هیچ `{{ success }}`ای ندارد (Grep در فایل: فقط error/csrf_token) — پارامتر بی‌مصرف که reader را به دنبال حالت موفقی می‌فرستد 
- خطوط ۱۲ و ۱۳۲ — پیام خطای فارسی بدون fallback فونت فارسی و بدون bidi: زنجیرهٔ فونت صفحه فقط `'Space Grotesk', sans-serif` است، ولی `{{ error }}` در runtime رشتهٔ فارسی می‌گیرد (app.py:755 «اطلاعات ورود اشتباه است»، ۷۵۹ «یوزرنیم حداقل ۲ کارا
- نبود rate-limit روی POST setup: روتهٔ setup برخلاف login (app.py:781 `guard.is_limited`) هیچ `LoginGuard`/limiterای ندارد؛ `gen_password` را می‌توان در پنجرهٔ first-run بی‌نهایت brute-force کرد. پنجره کوتاه است (تا اپراتور setup را تمام کند
### `src/lazarus/web/templates/user.html`

- فایل کاملاً مرده (یافتهٔ اصلی): هیچ `render_template("user.html")`ای در src/ نیست (Grep: بدون نتیجه) و هیچ تستی به `/user` یا این قالب ارجاع ندارد؛ روتهٔ `/user` (app.py:1172-1174) index.html را رندر می‌کند. یعنی ۱۷ خط، ۶۷۲ بایت کد مردهٔ کا
- خط ۷ — تضاد مستقیم با مرز امنیتی T1.2 و XFO خودِ ادمین: اگر روزی این قالب رندر شود، iframe به `/preview/…` روی مبدا ادمین می‌زند؛ `after_request` سراسری (app.py:689-692) روی همهٔ پاسخ‌های ادمین — از جمله 302ِ روتهٔ preview (app.py:738) — `X
- خط ۷ — iframe بدون `sandbox` و بدون `title`: حتی اگر XFO برداشته شود، embed محتوای تولیدشده توسط مدل (غیرمطمئن) بدون sandbox یعنی اجازهٔ top-level navigation و اجرای اسکریپتِ فریم در تبی که ادمین باز کرده؛ نبود `title` هم نقض a11y برای ifra
- خطوط ۱۲-۱۴ — پالت بیگانه: `#58a6ff/#8b949e/#484f58` از GitHub Dark است نه سیستم indigo پروژه — بازماندهٔ تم قدیمی پیش از یکپارچه‌سازی پالت (هم‌خانوادهٔ ذرات نارنجی login/setup).

## `.github/`

### `.github/pull_request_template.md`

- خط ۱۷ — عدد `221` منجمد شده: عدد تست‌های پایه در قالب هاردکد است، در حالی که در تاریخچهٔ ریپو مجموع تست‌ها با رشد فیچرها به ۴۳۶→۴۵۸→۵۱۴→۵۳۵ رسیده است (worklog، Task 24–29). هر فیچر جدید باید این عدد را دستی ویرایش کند؛ وگرنه قالب گمراه‌کنند
- خط ۱۸ — شرط «در صورت مرتبط بودن» مبهم: معیارِ «مرتبط بودن» تغییرات با selftest موتور تعریف نشده؛ در عمل تشخیص با نویسنده است و ممکن است selftest برای تغییرات engine رد شود.
- خط ۴ — دو الگوی Issue در یک سطر: «Closes #…» و «Part of #…» هم‌زمان به‌صورت placeholder باقی‌اند؛ PR نیمه‌کاره ممکن است هر دو را با کامنت‌های HTML رها کند و لینک‌شدن خودکار GitHub (close on merge) اتفاق نیفتد.
- کد مرده / TODO / ریسک امنیتی: جز موارد فوق یافت نشد — فایل صرفاً قالب متنی است و اثر اجرایی/امنیتی ندارد (کامنت‌های HTML عمداً رندر نمی‌شوند).
### `.github/workflows/ci.yml`

- خط ۲۴ vs خط ۳۰ — هم‌پوشانی عددیِ خطرناک: کامنت خطوط ۲۵–۲۸ خودش اعتراف می‌کند عدد «221» در دو context (تعداد تست‌های pytest پایه و تعداد چک selftest) یکسان‌به‌نظر می‌رسید و سبز بودن pytest پوشش selftest را پنهان می‌کرد. در تاریخچهٔ واقعی (wo
- خط ۳–۵ — push به شاخه‌های غیر main بدون CI: push روی `agent/*` یا `review/*` workflow اجرا نمی‌کند (فقط PRها اجرا می‌شوند)؛ عادت کاری تیم «دروازه روی شاخهٔ عامل» را پوشش نمی‌دهد و به باز کردن PR وابسته است.
- خط ۱۴ — نبود 3.11 (و 3.13) در ماتریس: این نسخه‌ها تست نمی‌شوند؛ کاربر نهایی روی آن‌ها پوشش CI ندارد. (ریسک کم، ثبت شدنی)
- نبود lint/type-check/بیلد wheel در CI: workflow فقط تست است؛ هیچ `ruff/flake8/mypy` و هیچ `python -m build` ندارد — خطای بسته‌بندی فقط در چرخهٔ انتشار کشف می‌شود. (بدهی فنی)

## `<root>/`

### `.gitignore`

- خط ۱۸ — عدم هم‌خوانی با واقعیت runtime: `test_runner.py` خروجی خود را در پوشهٔ `test_output/` می‌سازد، اما الگوی gitignore با اسلش انتهایی فقط پوشه را می‌گیرد؛ این درست است، ولی اگر test_runner مسیر نسبی دیگری از CWD بسازد (مثلاً هنگام نصب 
- خط ۵ — پوشش ناقص سِر: الگوی `.env` فقط نام دقیق `.env` را می‌گیرد؛ واریانت‌هایی مثل `.env.local` یا `env/.env` پوشیده نمی‌شوند. با توجه به اینکه تنظیمات API مدل در وب‌اپ داخل دیتابیس ذخیره می‌شود (نه فایل)، ریسک فعلی کم است اما الگو سخت‌گیر
- خط ۱۱–۱۲ — برخورد با دادهٔ نمایشی: اگر پروژه بخواهد دیتابیس seed (مثلاً demo) را همراه ریپو نگه دارد، الگوی سراسری `*.db` آن را می‌بلعد و نیاز به `!` استثنا دارد؛ فعلاً چنین فایلی در درخت وجود ندارد، پس تعارض بالفعل نیست.
- کد مرده / TODO / FIXME: یافت نشد.
### `ANALYSIS_CORE_MODULES.md`

- خط ۳ — نسخهٔ مرجع منقضی: سند خودش را «نسخه: 5.10.3» می‌نامد؛ در 5.13.0–5.13.3 تغییرات بزرگی (quick mode، budget، runtime_agent، retry visibility) به همین ماژول‌ها آمده و در سند نیامده — مثلاً §۳ هیچ اشاره‌ای به dispatch مود quick یا `_settl
- خط ۴ — مسیر پروژه قدیمی: `~/lazarus/src/lazarus/` با مسیر واقعی فعلی (`src/lazarus/` در ریپوی github-latest) و مهاجرت به اکانت BitEngineX هم‌خوان نیست؛ ارجاع محیطی کهنه.
- خط ۱۶ — ادعای رفتار LAZARUS_DEBUG: گزارهٔ «اگر host=0.0.0.0 باشد دیباگر نادیده گرفته می‌شود حتی اگر LAZARUS_DEBUG=1 تنظیم شده باشد» رفتار کد را توصیف می‌کند؛ بازبینی این سند آن را به‌عنوان قرارداد امنیتی ثبت می‌کند اما خود سند تست/مرجع خطی 
- خط ۲۲۶–۲۲۹ — اعداد «تقریبی» verdict sets: سند خودش می‌گوید «تعداد تقریبی» (~77/~30/~12/~55)؛ هر تغییری در جدول‌ها این اعداد را بی‌اعتبار می‌کند. منبع دقیق: `gates_vocabulary.py` (فایل مستندشدهٔ همین بسته در project-map).
### `CONTRIBUTING.md`

- خط ۴۳ — آدرس مخزن منقضی (جدی‌ترین یافته): دستور clone به `https://github.com/MohannaFateh/Lazarus-CMS.git` اشاره دارد؛ طبق worklog (Task 24) ریپو به `BitEngineX/Lazarus-CMS` مهاجرت کرده و ریپوی قدیمی «منقضی» اعلام شده است. هر تازه‌واردی که 
- خط ۴۳/۵۹ — نام مالک قدیمی: خط ۵۹ هم «به مالک (MohannaFateh) اطلاع دهید» می‌گوید؛ با مهاجرت اکانت، مسیر گزارش امنیتی نیز باید به‌روز شود (در PR عمومی نوشتن یافتهٔ امنیتی ممنوع است و مسیر جایگزین صریح نشده).
- خط ۴۶ — عدد تست «۲۲۱» کهنه/مبهم: عدد ۲۲۱ با تعداد selftest آفلاین موتور (221/221 در worklog) یکی است اما تعداد suite pytest در نسخهٔ فعلی ۵۳۵+ تست است؛ یک عدد بدون تفکیک «selftest» از «pytest» گمراه‌کننده است.
- خط ۶۶ — فرض CI بدون سند: الزام status check با نام `CI / test` در سند آمده؛ وجود/نام workflow باید با `.github/workflows` بازبینی شود (خارج از محدودهٔ این فایل — نامشخص در همین سند).
### `LICENSE`

- خط ۳ — کهنگی نام دارنده: کپی‌رایت فقط به «MohannaFateh and Lazarus CMS contributors» است؛ طبق worklog (Task 24) ریپو به اکانت `BitEngineX` مهاجرت کرده و ریپوی قدیمی منقضی اعلام شده، اما اعلان کپی‌رایت به‌روز نشده. این باگ سندی (نه حقوقی فور
- خط ۳ — سال ثابت ۲۰۲۶ بدون بازه: اگر انتشار در سال‌های بعد ادامه یابد، الگوی رایج `2026-YYYY` یا فهرست سال‌ها نیاز است؛ در وضعیت فعلی تعارضی وجود ندارد.
- ناهماهنگی با `pyproject.toml`: کلید `license = { text = "MIT" }` سازگار است؛ اما از آن‌جا که `license-files` صریح تعریف نشده، inclusion خودکار فایل `LICENSE` در sdist/wheel به رفتار پیش‌فرض backend بسته‌بندی وابسته است (در setuptools رایج ا
- تعارض با لایسنس فونت‌ها: فونت‌های self-host شده (پوشهٔ `src/lazarus/web/static/fonts/`) لایسنس‌های مستقل دارند؛ فایل LICENSE ریپو ادعایی دربارهٔ آن‌ها نمی‌کند و سند جداگانهٔ فونت‌ها این تفکیک را بر عهده دارد — سازگار ولی شایان توجه.
### `README.md`

- خط ۴۳ — کهنگی نسخه (جدی‌ترین یافته): سند می‌گوید «نسخهٔ ۵٫۱۰٫۳» در حالی که worklog و tag ریپو نشان می‌دهند 5.13.0 → 5.13.1 → 5.13.2 → 5.13.3 (تگ فعلی v5.13.3) منتشر شده‌اند. خوانندهٔ جدید نسخهٔ اشتباهی از بلوغ پروژه می‌گیرد؛ باید در بامپ‌ها
- خط ۴۵ — ادعای منقضی «تثبیت نشده روی سخت‌افزار واقعی»:» بعد از سری hotfixهای 5.13.1–5.13.3 (که همه بر اساس گزارش‌های اجرای واقعی مالک روی سرور زنده بودند)، این ادعا دست‌کم نیاز به بازنویسی دارد؛ گزارهٔ منبع («گزارش بازبینی فنی») نیز بدون مسی
- خط ۱۰ — عدد «۲۷ opcode» بدون منبع داخلی: در خود README هیچ لینکی به تعریف ISA نیست؛ اگر تعداد opcodeها در ISA تغییر کند این عدد خاموش خراب می‌شود (ریسک نگهداری).
- خط ۱۴ — نام‌گذاری ناقص modules/:» فهرست modules فقط Session/Executor/Repair/Jobs را می‌آورد؛ پوشهٔ واقعی شامل runtime_agent، budget، projects، toolchain، quickbuild، live_edit و … نیز هست (فهرست در pyproject و imports). غلط نیست، ولی نقشهٔ 
### `lazarus-deep-analysis.md`

- خط ۱ و ۴۰ — نسخهٔ مرجع منقضی: سند برای 5.10.3 نوشته شده؛ سری 5.13.x (Fast Mode: بودجه‌ها، quick proposal/blueprint، runtime_agent، retry visibility) را ندارد. مثال عینی: §۳.۱ هیچ اشاره‌ای به `proposal_engine.quick()` تک‌کالی ندارد و §۵ مرحل
- خط ۱۶۲ — «limit پیش‌فرض ۲۰»: عدد get_history=20 با سند ANALYSIS_CORE_MODULES (خط ۳۷۵) هم‌خوان است؛ برای نسخهٔ فعلی باید با `core/memory.py` تطبیق شود (در مستند همان فایل پوشش داده شده؛ اینجا صرفاً نقل است).
- خط ۱۷۵ — «سقف ۳ round و ۱۵ call» repair: عددی دقیق ولی بدون نام ثابت کد؛ در `modules/repair.py` فعلی باید معادل آن (ثابت‌های round/call) راستی‌آزمایی شود — این سند مرجع خطی نمی‌دهد.
- خط ۲۶۲ — فهرست APIها از دور 5.10.3: endpointهای جدید (مثلاً مربوط به resume/poll فصل 5.13.x) در فهرست نیستند؛ سند به‌عنوان مرجع route نباید بدون نسخه خوانده شود.
### `pyproject.toml`

- خط ۱۳ — فرم قدیمی `license` بر حسب SPDX: `{ text = "MIT" }` فرم جدول است؛ PEP 639 فرم رشته‌ای `license = "MIT"` را ترجیح می‌دهد و setuptoolsهای جدید هشدار deprecation می‌دهند. کارکردی نیست ولی چرخهٔ build آینده را نویز می‌کند.
- خط ۱۳ — نبود `license-files`: فایل `LICENSE` صراحتاً به wheel/sdist معرفی نشده؛ setuptools از نام استاندارد حدس می‌زند. با PEP 639 می‌شد `license-files = ["LICENSE"]` نوشت.
- خط ۲۶ — وابستگی build به import‌پذیری پکیج: `attr = "lazarus.__version__"` اگر `src/lazarus/__init__.py` چیزی سبک‌سنگ بکند که در محیط build تمیز import نشود (مثلاً وابستگی به flask هنگام import)، build می‌شکند. الان `__init__.py` فقط نسخه د
- خط ۲۰ — tomli فقط برای dev زیر 3.11: درست و دقیق است؛ تنها نکته این است که خود `pyproject.toml` به tomllib/tomli برای تست نیاز دارد و اگر تستی مستقیماً این فایل را بخواند و marker درست باشد، در 3.11 از tomllib داخلی استفاده می‌شود — با `< "

## `docs/`

### `docs/AGENT_BRIEFING.md`

- خط ۲۶ — URL منقضی: آدرس کلون `https://github.com/MohannaFateh/Lazarus-CMS.git` دیگر معتبر عملیاتی نیست؛ طبق worklog (Task 24) ریپو به `BitEngineX/Lazarus-CMS` مهاجرت کرد و ریپوی قدیمی «منقضی» اعلام شد. سند هرگز به‌روز نشد (C3 — سندِ کهنه).
- خط ۳۱ — baseline منقضی: «۲۲۱ passed» به لحظهٔ نوشتن سند تعلق دارد؛ بعد از Fast Mode و سری 5.13.x تعداد تست‌ها به ۵۱۵+ رسیده (طبق worklog: ۵۳۵ passed +1 xpassed در Task 29). عدد در سند ثابت مانده (C3 — گمراه‌کننده برای بازبین جدید).
- خطوط ۱۱، ۸۷-۱۳۴ — شمارش‌های زمان‌مند: «۲۷ opcode»، «compiler_engine.py (۱٬۸۶۶)»، «lib.py (۵۱۶)»، «session.py (۹۶۸)» و بقیهٔ شمار خطوط مربوط به لحظهٔ سند هستند؛ در commit فعلی `engine/lib.py` ۸۸۹ و `modules/session.py` ۱۳۵۳ خط است (تغییرات F
- خط ۴۲ در برابر خط ۱۹۸ — تناقض جزئی: خط ۴۲ نوشتن گزارش در `docs/reviews/` را «و روی برنچ» ذکر می‌کند، ولی تکلیف کامیت/push فقط در DoD (خط ۱۹۸) روشن می‌شود؛ عبارت مبهم‌تر از لازم است (C3، ظاهری).
### `docs/AGENT_WORKFLOW.md`

- خطوط ۴۵، ۵۳-۵۷، ۱۱۴، ۱۱۷ — ریپوی منقضی: همهٔ endpointهای `api.github.com/repos/MohannaFateh/Lazarus-CMS/...` به ریپوی قدیمی اشاره دارند؛ بعد از مهاجرت به `BitEngineX/Lazarus-CMS` (worklog Task 24) این دستورات بدون تغییر URL شکست می‌خورند. س
- خط ۹۱ — عدد «۲۲۱ pytest» زمان‌مند: مثل AGENT_BRIEFING، این baseline بعد از سری 5.13.x منقضی است (۵۳۵+ در commit فعلی). جملهٔ «اگر تستی اضافه می‌کنید عدد جدید را در PR بنویسید» خودش به‌روزرسانی سند را لازم می‌کند (C3).
- خط ۸۸ — غلط تایپی عنوان بخش: «قوانین آهنان اجرا» به‌جای «آهنین» (C3).
- خطوط ۹۹-۱۰۶ — تخصیص بر اساس ساختار قبل از Fast Mode: جدول مالکیت فایل‌ها (مثلاً B مالک فقط ۴ فایل blueprint) با وضعیت فعلی درخت (افزودن `blueprint_store.py`، `blueprint_validate.py`، `proposal_runner` به A، ماژول‌های quick و runtime_agent و
### `docs/REVIEW_PLAN.md`

- خطوط ۲۲-۲۷ — جدول مسئولان هنوز placeholder است: «_(نام ۱)_» تا «_(نام ۴)_» هرگز پر نشد؛ سند خودش می‌گفت «در PR همین فایل را به‌روز کنید» ولی این PR هرگز داده نشد (C3 — سند نیمه‌کاره؛ نتیجهٔ واقعی تخصیص در AGENT_BRIEFING.md §۵ با حروف A-D آم
- خطوط ۳۷-۱۱۳ — همهٔ شمار خطوط زمان‌مند: مثلاً `session.py` ۹۶۸ (فعلاً ۱۳۵۳)، `lib.py` ۵۱۶ (فعلاً ۸۸۹)، `compiler_engine.py` ۱٬۸۶۶. بعد از سری 5.13.x اعداد منقضی‌اند (C3).
- خط ۱۲۱ — «کل ۱۱ فایل تست»: تعداد فایل‌های `tests/` در commit فعلی بیشتر است (۱۶+ فایل پس از تست‌های جدید). عدد بدون نسخه‌بندی گمراه‌کننده است (C3).
- خط ۴۶ — «۲۷ opcode»: عدد مبنای مأموریت A است؛ اگر تعداد opcodeها بعداً تغییر کند سند رد می‌شود. در commit فعلی `isa.py` هنوز ۵۷۲ خط است (۵۷۱+۱)، پس عدد opcode ظاهراً ثابت مانده — صحت عدد فعلی: نامشخص (زمان‌مند).
### `docs/T8.2_LIVE_BUILD_PLAYBOOK.md`

- خط ۲۶ — بیس‌لاین زمان‌مند «429 passed + 1 xpassed»: در commit فعلی تعداد تست‌ها ۵۳۵ passed +1 xpassed است (worklog Task 29). عدد سند مربوط به دورهٔ فاز ۸ِ پس از بازبینی است و به‌روز نشده — اجرای چک‌لیست §۳ با عدد سند، هشدار کاذب می‌دهد (C3)
- خطوط ۵۱ و ۸۸ — وضعیت T1.3 («recompile نزن — هنوز باز است») و ج۱۱: این وضعیت‌ها به زمان سند تعلق دارند؛ در commit فعلی نمی‌توان صحت «باز بودن» را از سند تأیید کرد (نامشخص — وضعیت Issueها خارج از ریپو است). سند بدون تاریخِ اعتبار وضعیت‌ها نوش
- خط ۴۲ — پارادوکس «quick» در سند: صادقانه اعتراف می‌کند «تا زمان 👍 مالک روی memo ج۱۷ (T3.6)، quick فقط در compile+install سریع‌تر است و proposal/blueprint در هر دو عمق یکسان‌اند»؛ بعداً Fast Mode (5.13.x) دقیقاً همین گپ را حل کرد (proposal ت
- خط ۲۷ — نام ماژول خودآزمایی: `python3 -m lazarus.engine.test_runner --offline` — به ماژول `test_runner` اشاره دارد که در commit فعلی موجود است؛ اما اگر CLI فعلی `lazarus selftest` است، دو مسیر برای یک کار در اسناد وجود دارد (در AGENT_WORKFL
### `docs/TASKS.md`

- ناسازگاری وضعیت با واقعیت مخزن — مهم‌ترین نکته: سند «نسخهٔ ۱ پس از بازبینی» است و تسک‌های `[ ]` باقی‌مانده‌اش (T1.3، T2.5، T3.4، T3.6، T4.3، T4.4، T5.1، T5.3، T5.6، T5.7، T6.2، T7.4، T7.7، T7.8، T7.9، T7.10، T8.1–T8.3 و T0.2–T0.5) به‌روزرسا
- خط ۴ و ۷۹ — عدد «۲۲۱» دوگانه: قانون تیک «pytest -q (۲۲۱) + خودآزمایی موتور» و T2.1 «تقارن فریبندهٔ ۲۲۱==۲۲۱» — در commit فعلی pytest=۵۳۵+ و selftest=۲۲۱ (دیگر برابر نیستند). قاعدهٔ تیک با عدد ثابت نوشته شده و منسوخ است (C3).
- خط ۵۷ — T1.3 بدون Issue: «Issue #—» نشان می‌دهد کارت GitHub هرگز برای این C1-پیوست ساخته/پیوند نشد؛ به‌علاوه طبق worklog (Task 27، فیکس 5.13.1) dispatch بر اساس build_depth اضافه شد که بخشی از سطح ریسک recompile را تغییر داده؛ اما پیوند این
- خط ۱۰۱ — غلط تایپی: «refund/sharچ» (share). (C3)
### `docs/fast-mode-spec.md`

- خط ۳۳ — «watchdog کل: ۲۹۰s» ناسازگار با متن همان ردیف: مقدار ردیف ۲۹۰s نوشته شده ولی شرحش می‌گوید «اگر کل از ۲۰۰۰s گذشت → هرچه هست منتشر شود»؛ جمعِ ستون سقف‌های زمان (۶۰+۱۸۰+۴۲۰+۹۰+۷۲۰+۲۴۰=۱۷۱۰ + ۲۹۰=۲۰۰۰) نشان می‌دهد ۲۹۰s «باقیماندهٔ بودجه
- خط ۲۹ — «۱–۳ کال» نقشهٔ quick در برابر پیاده‌سازی فعلی: در کد فعلی quick_blueprint تک‌کالی (۱ کال + یک retry schema → degrade قاعده‌محور) است؛ «۳» ممکن است ری‌ترای schema را بپوشاند ولی سند تعریف نمی‌کند (نامشخص جزئی — C3).
- خط ۳۱ — «≤۸ کال» ساخت quick و «بستهٔ ۱۰ قالب wheel»: پیاده‌سازی install در QUICK_STAGE_LIMITS (طبق config: build 90s + install 960s = 720+240 در نگاشت مایلستون D) و «۱۰ قالب» دقیقاً همین‌قدر در profiles/quick قابل ردیابی است؛ اعداد سند با ک
- خط ۴۶ — تعریف «تمام» quick (همهٔ روت‌ها بدون 500): سنجهٔ اجراییِ مشخص برای «همهٔ روت‌ها» (نحوهٔ کشف روت‌ها، تعداد probe، timeout) تعیین نشده؛ در پیاده‌سازی به smoke/runtime-agent سپرده شد (نیمه‌مشخص — C3).
### `docs/reviews/.gitkeep`

- زائد بودن در وضعیت فعلی: چون `docs/reviews/` حالا حداقل ۸ فایل گزارش دارد، `.gitkeep` عملاً بی‌نقش است؛ حذفش تغییر رفتاری ندارد (C3 بهداشتی، البته بی‌ضرر و عادت رایج).
- ریسک امنیتی/کارایی: هیچ. فایل ۰ بایتی است.
- کد مرده/TODO: مفهومش ندارد؛ فایل سرشتی است که «بودنش» وظیفه‌اش است.
- تکرار قرارداد نام‌گذاری خروجی مستندسازی (پسوند `.md` به نام کامل فایل) دقیقاً از روی این فایل در worklog PM-0 مثال زده شده بود: «docs/reviews/.gitkeep → project-map/docs/reviews/.gitkeep.md».
### `docs/reviews/crosscheck-A.md`

- ناسازگاری شمارشی درونی (خط ۱۲ در برابر جدول خطوط ۷-۱۰): متن می‌گوید «هر شش گزارش» ولی جدول ۴ اصلی + ۳ بازخوانی = ۷ گزارش را فهرست می‌کند؛ پانوشت هم «هر ۶ گزارش ناحیه‌ای» می‌گوید («چهار گزارش اصلی + سه crosscheck» را در همان جمله جدا می‌شمار
- خط ۳۳ — «عملاً صفر فراخوانی واقعی»: عبارت «عملاً» با قاعدهٔ «حدس = یافته نیست» سند مادر در تنش است؛ اما در ادامه probe اجرایی ارائه شده، پس مدرک کافی است (ظاهری).
- خط ۵۵ — تعیین نهایی شدت SSRF «C2 به‌تنهایی، C1 به‌عنوان حلقهٔ زنجیره»: تصمیم درست است اما دوگانه‌گویی شدت می‌تواند در ردگیری TASKS.md (که XD-5 را C2 ثبت کرده ولی T1.2 شاملش کرده) گیج‌کننده باشد؛ توضیح «فیکس واحد دارد» حلقه را می‌بندد (C3 ظر
- خط ۶۵ — «۴۵/۴۵ تست وب» و خط ۷۲ «یک ساعت، صفر ریسک»: برآوردها/اعداد زمان‌مند؛ قابل تأیید از کد فعلی نیستند بدون شمارش فعلی تست‌های وب (نامشخص برای commit فعلی).
### `docs/reviews/zone-1.md`

- خطوط ۱۵-۱۶ — خطای تایپی «blueپرینت»: ترکیب «blue» + «پرینت» (C3). همین واژه در خط ۳۰ هم تکرار شده.
- خط ۹۱ — ادعای «زنده‌بودن extract_json_array در test_runner» به‌عنوان ادعای راستی‌آزمایی‌شده: این آیتم به ناحیهٔ ۲ (blueprint) مربوط است نه ناحیهٔ ۱؛ به‌عنوان «شاهد بین‌ناحیه‌ای» ذکر شده ولی در فهرست ۷ ادعای اجرایی آمیخته با یافته‌های ناحیهٔ
- خط ۴۱ — اسکریپت census «کامیت نشد»: طبق briefing درست است (کامیت اسکریپت ممنوع)، ولی همین باعث شد سرشماری غیرقابل تکرار در CI باشد؛ بعداً T6.3 «سرشماری zone-1» را به‌عنوان مرجع عددی (standard=۸۴/۲۷، quick=۴۷/۱۸) در docstringها به‌کار برد — 
- خط ۷۷ — MAX_RETRIES/TIMEOUT «env-تغییرپذیر ✅»: در commit فعلی سری 5.13.3 این مقادیر هنوز در lib.py هستند ولی «env-پذیری» دقیقِ تک‌تک‌شان از خود این گزارش قابل تأیید نیست (نیاز به lib.py فعلی؛ در md این فایل جداگانه بررسی می‌شود). گزارش بدون
### `docs/reviews/zone-2-crosscheck.md`

- خط ۹ — «C3=9» در برابر جدول که ۱۰ ردیف C3 دارد: جدول یافته‌ها ۱ C1 + ۳ C2 + ۱۰ C3 دارد؛ خلاصهٔ اجرایی «C3=9» نوشته و TASKS الف-۵ هم «C3=9» را ثبت کرده — یکی از ردیف‌های C3 جدول (احتمالاً conftest.py:8/112 «eighty-one» که مشترک با T6.3 است) 
- خط ۵ — شمار خطوط test_runner ۱٬۷۷۱ در برابر خط ۵۱ِ گزارش اصلی ۱٬۷۷۲: اختلاف یک‌خطی بین دو گزارش (احتمالاً newline پایانی)؛ بی‌اثر ولی نشانهٔ متد شمارش (C3 ظریف).
- خط ۱۳۵ — «CLI از آن عبور می‌کند و می‌تواند کال بسوزاند»: درست؛ اما پیشنهاد --yes-unconfirmed هرگز در کد فعلی پیاده نشد (T7.12 تیک خورده با شرح فلگ؛ وضعیت پیاده‌سازی واقعی فلگ در blueprint_runner فعلی باید از کد تأیید شود — نامشخص از سند).
- خط ۷۸ — «۵۵٪ ناحیهٔ ۲» و خط ۱۴ «۲٬۹۶۸ خط»: با ۵٬۴۱۲ سازگار (۵۴.۸٪). صحیح.
### `docs/reviews/zone-2.md`

- خط ۷ — جمع C3: خلاصه می‌گوید «C3=5» ولی جدول یافته‌ها ۴ ردیف C3 دارد (reference_rom، import خصوصی، progress گرامر، next بدون default، budget-zero = در واقع ۵ ردیف C3؛ درست است). شمارش: 1 C1 + 4 C2 + 5 C3 = 10 یافته — با TASKS الف-۲ (C1=1، C
- خط ۱۱ — «~۷۵ فراخوانی؛ jobs.py:4-5»: عدد زمان‌مندِ docstring «75 model calls» است که خودش بعداً در T6.3 «افسانه» خوانده شد (واقعیت standard=۸۴)؛ گزارش این عدد را از docstring نقل کرده بدون علامت‌گذاری (تناقض ظریف بین گزارش B و یافتهٔ T6.3 —
- خط ۵۴ — «خطای YAML در ci.yml:6 (branches: ain])»: این ادعا بعداً در crosscheck-A §۴-۱ رد شد (آرتیفکت نمایش ترمینال؛ فایل سالم). گزارش B خودش هشدار «برای ناحیهٔ D ثبت شود» داده بود ولی از خروجی ترمینال برای ادعای بایتی استفاده کرده بود — درس
- خط ۴۲ — «۱۰٪ حجم ناحیهٔ ۲»: با ۱٬۷۷۲ از ~۵٬۴۰۰ خط، ~۳۲٪ ناحیه است نه ۱۰٪؛ عدد احتمالاً منظور «۱۰٪ کل ناحیه‌ها/کدبیس» را می‌رساند ولی عبارت مبهم است (C3).
### `docs/reviews/zone-3-crosscheck.md`

- خط ۱۴ — فهرست کلاس‌ها «بدنهٔ تابع، سطح ماژول، star-import، دکوراتور تو در تو، JSX» = ۵ کلاس ولی جدول یافته‌ها کلاس‌های A/B/C/E/F می‌شمارد (حرف D پریده): شکل‌بندی حروف ناپیوسته است (A, B, C, E, F) — احتمالاً D در میان حذف/ادغام شده بدون توضی
- خط ۵۰ — «rg "depth" blueprint_engine.py proposal_engine.py → خالی»: ادعای منفی قوی؛ با کد فعلی (بعد از Fast Mode) دیگر برقرار نیست — build_depth در session و quick Blueprint مسیرهای عمق‌دار دارد؛ این یافته نقطهٔ زمانی است و بعداً با T3.6/Fa
- خط ۶۲ — شمار خطوط فایل‌ها +۱ (intake 825، session 971 و…) در برابر zone-3.md (824، 970): اختلاف قرارداد شمارش newline پایانی بین دو گزارش (C3 ظریف).
- خط ۷۰ — «tests/test_executor.py:140» در برابر zone-3.md خط ۱۲۹ «:143»: دو گزارش دو شمارهٔ خط برای فراخوانی executor.reset می‌گویند (۱۴۰ vs ۱۴۳) — یکی از دواشتباه است؛ نسخهٔ فعلی فایل را باید چک کرد (نامشخص؛ تناقض بین‌سندی).
### `docs/reviews/zone-3.md`

- خط ۱۲ و ۱۱۸ — «~۶۰ call پولی»: عدد زمان‌مند (وابسته به اندازهٔ blueprint آن دوره)؛ بدون «~»-فهمی می‌تواند بیش‌برآورد امروز باشد؛ ولی صیغهٔ تقریبی دارد (قبول).
- خط ۱۵۷ — «تreat»: غلط تایپی threat (C3).
- خط ۱۲۸ — شمارش C2 در خلاصه «C2=9» در برابر جدول که ۱۰ ردیف C2 دارد (به‌علاوهٔ ردیف پوشش تست): شمارش جدول: C1=1؛ C2 ردیف‌ها: _verify، repair، گیت import، false positive، decorator، _describe_proposal، model_index، استثنای خام، quick/demo، پو
- خط ۵۴ — «_run_blueprint … session.py:571» و خط ۲۲ «session.py:375»: این شماره‌ها مربوط به نسخهٔ 970-خطی آن دوره‌اند؛ در commit فعلی (۱۳۵۳ خط) جای توابع جابه‌جا شده — نقشهٔ جریان برای خوانش کد فعلی باید با شماره‌های جدید به‌روز شود (طبیعت زم
### `docs/reviews/zone-4-crosscheck.md`

- خط ۶۵ — «۱۱ فایل tests» و «۲۱۰-۲۲۱ تست»: عدد زمان‌مند؛ در commit فعلی تعداد فایل‌های tests بیشتر است (۱۶+) و تست‌ها ۵۳۵+. با خود گزارش TASKS هم‌خوان نیست که T2.3 بعداً دو فایل جدید ساخت؛ طبیعت نقطه‌ای گزارش (C3).
- خط ۱۹ — «enumeration ممکن نیست (تک‌کاربره)»: استدلال درست است اما به فرض تک‌کاربره بودن وابسته است؛ اگر مدل چندکاربره شود این فرض ساکت می‌شکند — سند فرض را اعلام نکرده (ریسک پنهان فرض، C3 جزئی).
- خط ۲۱ — شمار «۱۲ route تغییردهنده»: قابل ردیابی با routeهای فعلی app.py؛ اگر بعداً routeی اضافه شود این فهرست کهنه است — فهرست درون گزارش بدون مکانیزم نگهداری (C3).
- خط ۳۸ — «تازگی در toolchain.py:324»: عبارت مبهم («کل بودجه ۱۵ کال به‌ازای هر install (تازگی در …)») — احتمالاً «تعریف/تازه‌سازی شمارنده در :324» است؛ واژه‌سازی نامشخص (C3).
### `docs/reviews/zone-4.md`

- خط ۶۷ — «دیسکiplین»: غلط تایپی (discipline با حروف فارسی مخلوط) (C3).
- خط ۷۰ — ادعای «سقف max_tokens=8000»: با table zone-1 (خط ۷۷) سازگار است (lib.py:181-188 MAX_OUTPUT_TOKENS=16000 در آن دوره؟ — zone-1 می‌گوید 16000، این می‌گوید 8000). تناقض عددی بین دو گزارش: MAX_OUTPUT_TOKENS 16000 (zone-1) vs «سقف max_tok
- خط ۹۵ — «SSRF خود-مستعد نیست»: همان ارزیابی‌ای که crosscheck با اجرا رد کرد (کلید فعال رفت به attacker.example → C1 جمع‌بندی شد). این گزارش خودش C1-۱ را برای زنجیره کامل می‌کند ولی عبارت «فقط ادمین — خود-مستعد نیست» در جدول باقی مانده و با 
- خط ۱۲۷ — «۱۱ فایل تست» و خط ۱۴۹ «۱۱/۱۱»: عدد زمان‌مند؛ در commit فعلی ۱۶+ فایل (C3).

## `prompts/`

### `prompts/agent-A-fastmode.md`

- خط ۳۱ — خطای تایپی در واژهٔ فارسی: «در sقف کل» — کلمهٔ «سقف» جدا از «s» نوشته شده (حرف لاتین s داخل واژهٔ فارسی). اثر عملی: صفر؛ ولی نشانهٔ ویرایش دستی/سرسری است.
- خط ۳۹ vs خط ۲۳ — ناسازگاری جزئی تاریخ M1: خط ۲۳ «merge تا ۱۶ اکتبر (M1)» و خط ۳۹ «M1 = ۱۶ اکتبر» می‌گوید؛ اما در worklog (Task 24) مایلستون‌ها «+۲ روز شیفت» شدند (M1=۱۰-۱۶) و در Task 25 تاریخ ۱۰-۱۶ تأیید است — سازگارند؛ نکتهٔ واقعی این است 
- خط ۸ — الگوی کلون با PAT در URL: توصیهٔ «`git clone https://<PAT>@github.com/...`» عملاً توکن را در تاریخچهٔ shell و remote لوکال جا می‌گذارد (کارنامهٔ worklog Task 24: «remote لوکال origin به URL جدید (با توکن) ست شد»). خط ۱۱ فقط «در فایل 
- خط ۲۰ — دو سند در ریشهٔ ریپو: «سندها را در همان مسیر ریشه اضافه کن» (`lazarus-deep-analysis.md`, `ANALYSIS_CORE_MODULES.md`) — اسناد تحلیلی در ریشه، جدا از `docs/`؛ بدهی سازمان‌دهی اسناد.
### `prompts/agent-A-phase2.md`

- منقضی‌بودن ارجاع‌های مخزن (خط ۶ و ۱۵): این پرامپت به `MohannaFateh/Lazarus-CMS` و کلون با `<TOKEN>` در URL متصل است؛ از ۲۰۲۶-۱۰-۱۵ (worklog Task 24) مخزن رسمی `BitEngineX/Lazarus-CMS` است و ریپوی قدیمی «منقضی» اعلام شده. خود سند هرگز به‌روز
- خط ۲۳ — «جهش‌آزمایی هر تست جدید» بدون enforce: الزامی اعلام شده ولی هیچ دروازهٔ CI آن را چک نمی‌کند (`ci.yml` فقط pytest + selftest است)؛ انطباق به صداقت عامل وابسته است.
- خط ۳۰ — تناقض عملیاتی ظریف در T0.5: «بدون نام‌ها شروع نکن — فقط درخواست را ثبت کن» دوگانه است: یا PR زده می‌شود (بدون نام‌ها نمی‌شود پرش کرد) یا فقط درخواست؛ دستور نهایی «فقط درخواست را ثبت کن» مرز را حل می‌کند ولی صیغهٔ اول «شروع نکن» ابها
- خط ۴۰ — دو گزینهٔ نامعین برای T5.7: «URL فقط از env/تنظیمات ادمین (fail-closed)» — انتخاب نهایی بین env یا تنظیمات ادمین در memo ج۵ است؛ پرامپت هر دو را نگه می‌دارد (عمدی، ولی برای مجری باید memo خوانده شود).
### `prompts/agent-A-research.md`

- منقضی‌بودن مخزن ارجاعی (خط ۷): «مخزن خصوصی `MohannaFateh/Lazarus-CMS`» — از Task 24 (worklog) مخزن رسمی `BitEngineX/Lazarus-CMS` است و قدیمی منقضی اعلام شد. سند به‌روز نشده؛ فقط تاریخی معتبر است.
- خط ۱۳ — عدد پایهٔ pytest منجمد: «436 passed + 1 xpassed» snapshot روز اسپرینت است؛ با سری 5.13.x این عدد به ۵۳۵ رسیده. ماتریس شکاف اگر بر همین اعداد بسازد، زنده نمی‌ماند. (snapshot، نه باگ)
- خط ۱۴ — «ضعف‌های فرضی» بدون راستی‌آزمایی همراه: خود سند درست خواسته «باید راستی‌آزمایی شوند»، ولی هیچ چک‌لیست اجرایی (فایل/خط برای هر ضعف) ضمیمه نکرده — بار اثبات کامل روی شانهٔ عامل است. (ابهام فرایندی کوچک)
- خط ۳۹ — «Letta» بدون معرفی: در بند حافظهٔ سه‌بخشی «درس Voyager و Letta» آمده ولی Letta در جدول مطالعهٔ فاز الف (خطوط ۲۳–۲۸) وجود ندارد — یک مرجع استفاده‌شده ولی هرگز نیاموخته. ناسازگاری درون‌سندی.
### `prompts/agent-A.md`

- منقضی‌بودن مخزن/توکن‌گذاری (خطوط ۱۶، ۵۴): ریپوی `MohannaFateh/Lazarus-CMS` از ۲۰۲۶-۱۰-۱۵ منقضی است (worklog Task 24). علاوه بر آن خط ۱۷ «توکن را از مالک در متغیر محیطی GH_TOKEN بگیرید» درست است ولی خط ۵۴ الگوی API با توکن در header می‌سازد 
- خط ۱۱ — اعداد snapshot: «۲۲۱ passed» و «۵۴ تسک در ۹ فاز» snapshot روز انتشارند؛ در PR template هم ۲۲۱ منجمد شد. زنجیرهٔ اعداد هاردکد در اسناد فرایند، بدهی نگهداری است.
- خط ۴۵ — وضعیت نیمه‌جزئی T7.7: «⏸ memo — ج۴ (فقط بخش env؛ مستندسازی ✅)» — یعنی بخش env بلاک است و مستندسازی آزاد؛ تفکیک ظریفی است که خوانندهٔ عجول ممکن است کل تسک را بلاک بپندارد. (ابهام کم)
- خط ۴۶ — T7.8 دوگانه: «⏸ memo + اجرا پس از تأیید» — برخلاف بقیهٔ ⏸ که فقط memo دارند؛ عمدی است (اجرای فیکس opcode جدید باید پس از تأیید باشد) ولی قالب سلول با بقیهٔ جدول ناهماهنگ است.
### `prompts/agent-B-fastmode.md`

- خط ۹ — الگوی کلون با PAT در URL: همان ریسک عملیاتی پرامپت A: توکن در shell history و remote config لوکال می‌ماند؛ خط ۱۱ فقط «فایل کامیت‌شده» را ممنوع کرده است. (در Task 24 واقعاً remote با توکن ست شد.)
- خط ۱۹ — عدد «۱۰ قالب» wheel بدون مرجع: تعداد templateهای موجود در wheel با هیچ فایل کدی/سندی درون‌سند راستی‌آزمایی نمی‌شود؛ اگر تعداد قالب‌ها تغییر کند این عدد منقضی می‌شود. (عدد سخت‌شدهٔ فرایندی)
- خط ۱۹ vs بودجهٔ نهایی — «حداکثر ۳ در بدترین حالت»: سقف کال ۳، ولی DoD (خط ۲۸) فقط «≤۳» را می‌پذیرد؛ حالت‌های degrade قاعده‌محور کال صفر دارند و این تفکیک (کال مدلی vs کال کل) در سند باز نشده — عامل B باید از spec بردارد. (ابهام کم)
- خط ۲۲ — «degraded=true» در تلمتری: نام دقیق فیلد تلمتری به کارت FA (پرامپت A) و spec وابسته است؛ در اجرای واقعی `{stage, calls, retries, seconds, degraded}` شد — سازگار، ولی سند B تعریف تلمتری را تکرار نمی‌کند و به spec ارجاع است. (وابستگی 
### `prompts/agent-B-phase2.md`

- منقضی‌بودن مخزن و توکن (خطوط ۶، ۱۵): `MohannaFateh/Lazarus-CMS` و کلون با `<TOKEN>` در URL — بعد از مهاجرت ۲۰۲۶-۱۰-۱۵ به `BitEngineX` منقضی (worklog Task 24). سند تاریخی است.
- خط ۳۲ — انحراف اعداد نقشهٔ تجزیه با واقعیت نهایی: سند `blueprint_stages` را «~۱٬۰۵۰L» برآورد کرده؛ فایل فعلی ۱۸۶۳ خط است (رشد بعدی از فیچرهای بعدی مثل quick stages). `test_runner` «۱٬۷۷۱L» در خط ۳۹ vs ۱۷۶۶ خط فعلی (کاهش جزئی). این اعداد sna
- خط ۳۳ — «رفتار بایت‌یکسان» قابل‌اندازه‌گیری نیست به‌طور کامل: قید درست است ولی ابزار سنجش «بایت‌یکسان بودن رفتار» تعریف نشده (تست هویت import فقط نمادها را می‌گیرد، نه رفتار). در عمل همان «هر ۴۲۹ تست سبز» پروکسی شده. (ابهام کیفی)
- خط ۳۵ — پاک‌سازی شرطی مبهم: «SCRIPT_DIR و کامنت `:501` اگر در T6.1/T6.4 باقی مانده» — مرجع «کامنت `:501`» بدون نقل متن کامنت است؛ فقط مجریِ چرخهٔ ۱ می‌داند منظور چیست. (قطعیت سند برای بیرونی‌ها کم)
### `prompts/agent-B-research.md`

- منقضی‌بودن مخزن (خط ۷): `MohannaFateh/Lazarus-CMS` منقضی است از Task 24؛ سند تاریخی.
- خط ۲۱ — پیش‌فرض وجودی `research/_digest1_coding_agents.md`: سند فرض می‌کند دایجست از قبل «راستی‌آزمایی‌شده» است؛ اگر فایل نبود یا ناقص بود، هیچ مسیر جایگزین (ساخت دایجست توسط B) تعریف نشده. (وابستگی سند پژوهشی به سند دیگر بدون fallback)
- خط ۲۵–۲۹ — اعداد بی‌تاریخ (ستاره‌ها/درصدها): «~70k ستاره»، «SWE-bench Verified ~53%»، «65%» — خود قانون سند (خط ۴۶) می‌گوید «هر عدد با URL» اما اعداد جدول خود سند URL ندارند؛ در زمان مطالعه باید دوباره راستی‌آزمایی شوند. (تناقض کم‌عمق درونی
- خط ۲۹ — املای دوزبانهٔ «هرمس/هرمس‌ی»:» نویسهٔ ترکیبی فارسی-لاتین («هرمس‌ی») — صرفاً تایپی/سبکی، اثر عملی صفر.
### `prompts/agent-B.md`

- منقضی‌بودن مخزن (خطوط ۱۶، ۴۹): `MohannaFateh/Lazarus-CMS` منقضی از ۲۰۲۶-۱۰-۱۵ (worklog Task 24). سند تاریخی.
- خط ۳۵ — T2.1 «سیم‌کشی selftest به CI»:» مستند می‌کند که `ci.yml` قبلاً selftest نداشت — امروز step دوم وجود دارد و کامنت خطوط ۲۵–۲۸ `ci.yml` تاریخچهٔ همین را می‌گوید. سازگار؛ ولی عدد `ci.yml:24` به نسخهٔ روز انتشار قفل است و بعداً جابه‌جا ش
- خط ۳۶ — probe: «۶ کال واقعی/۲۰ شارژ»:» عدد راستی‌آزمایی‌شدهٔ quota در زمان بازبینی؛ اگر دیوار quota بعداً تغییر کند منقضی می‌شود (در 5.13.x دیوارها با Budget بازنویسی شدند). (snapshot)
- خط ۳۹ — فهرست حذف مرده‌ها طولانی و بدون دابل‌چک اینجا: «فهرست کامل در TASKS.md» ارجاع می‌دهد — درست؛ ولی در همین سطر `ToolchainError` هم «مرده» اعلام شده که برای نوع‌محوری پایتون ریسک‌دار بود (اگر استفاده‌ای پنهان بود). اجرای واقعی T6.1 (PR
### `prompts/agent-C-fastmode.md`

- خط ۲۰ — تخصیص دوگانهٔ سیگنال quick، ریشهٔ باگ ادغام: «مصرف پرچم `no_venv` از پروفایل quick (عامل A)» + اجرای واقعی نشان داد C سیگنال دوم `_is_quick_build` را «import ماژول پروفایل quick + NO_VENV ماژولی» ساخت؛ بعد از merge FA هر پروژهٔ بدون
- خط ۲۳ vs spec نهایی — بودجهٔ build ۷۲۰ ثانیه: «≤۸ کال / ۷۲۰ ثانیه»؛ در بازبینی Task 25-Bis ادعای نگاشت D «build 90 + install 960=720+240» بحث شد و نهایتاً در 5.13.0 کلید `edit:120` به `stage_budgets` اضافه شد (PR #14) و بدهی «تلفیق دو سیستم
- خط ۲۲ — تعریف «تمام» وابسته به spec: «همهٔ روت‌ها بدون 500 + smoke سبز» اینجا هم هست ولی سند می‌گوید تعریف اصلی در `docs/fast-mode-spec.md` است — دوبه‌یک احتمالی در آینده اگر spec عوض شود.
- خط ۹ — PAT در URL: همان ریسک عملیاتی خانوادهٔ fastmode (توکن در shell history/remote config).
### `prompts/agent-C-phase2.md`

- منقضی‌بودن مخزن/توکن (خطوط ۶، ۱۵): `MohannaFateh/Lazarus-CMS` منقضی از Task 24؛ کلون با `<TOKEN>` در URL ریسک نشتی لوکال دارد. سند تاریخی.
- خط ۳۴ — عدد «~۴۵۰ خواندن دیسک» بدون فرمول: ادعای متریک بدون نشان دادن محاسبه (poll هر ۲s × چند Session-ساز؟). اگر دورهٔ poll بعداً عوض شود عدد منقضی است؛ سند ملاک را TASKS.md می‌داند ولی خودش عدد را هاردکد تکرار کرده. (snapshot عددی)
- خط ۳۳ — ارجاع خط شکننده: `executor.py:442` و `compiler_engine.py:1736-1739` به نسخهٔ `247a21d` قفل‌اند؛ با هر refactor بعدی (و شد!) خطوط جابه‌جا می‌شوند. الگوی رایج و شکنندهٔ کل خانوادهٔ phase2.
- خط ۳۶ — تعریف «ترتیب وقایع قابل‌مشاهده» ذهنی: قید درست است ولی هیچ تعریف ماشینی (مثلاً لاگ-ترتیب چت بدون درون‌یابی) پیوست نشده؛ در عمل همان «همان پیام و همان refund» پروکسی شد. (ابهام کیفی)
### `prompts/agent-C-research.md`

- منقضی‌بودن مخزن (خط ۷): `MohannaFateh/Lazarus-CMS` منقضی از Task 24؛ سند تاریخی.
- خط ۲۸ — ستارهٔ MetaGPT خودش «تأییدنشده» است: «~60k ستاره (تأییدنشده)» — نمونهٔ خودانسجاری سند با قاعدهٔ unverified؛ درست ولی نشانهٔ اینکه جدول با اعداد خام نوشته شده و باید هنگام مطالعه دوباره چک شود. سازگار با خط ۴۵.
- خط ۲۵ — «41.9k ستاره» و مشابه: اعداد snapshot روز گشایش (۰۹-۱۹)؛ امروز منقضی‌اند. همان الگوی اعداد سخت‌شده.
- خط ۲۱ — وابستگی به دایجست بدون fallback: اگر `_digest2_frameworks_aima.md` ناقص/ناموجود باشد مسیر جایگزین تعریف نشده (همان نقص R1).
### `prompts/agent-C.md`

- منقضی‌بودن مخزن (خطوط ۱۶، ۵۱): `MohannaFateh/Lazarus-CMS` منقضی از Task 24؛ سند تاریخی.
- خط ۳۶ — تناقض ظریف بین دو سطر T2.4: شرح می‌گوید `_YES` در `intake.py:525,528` vs `session.py:60-77` — یعنی دو جدول واژگان موازی؛ ولی T7.2 (خط ۴۳) بعداً «واگرایی «نعم» بین session/intake/proposal_runner» را ریشه‌کن می‌کند و `gates_vocabulary
- خط ۳۹ — T3.5 بدون شمارهٔ خط: برخلاف بقیهٔ تسک‌ها، «اقتصاد toolchain/repair» بدون `فایل:خط` شرح داده شده (فقط مفاهیم). قانون آهنان ۳ (هر ادعا با فایل:خط) به خود سند هم اعمال نمی‌شود. (ناسازگاری کوچک درونی)
- خط ۴۶ — T8.1 «✅ (در نوبت)»:» وضعیت ترکیبی — آماده ولی نوبتی؛ یعنی گارد «فقط پس از گاردهای فاز ۲». با T8.1-phase2 (شرط برآورده: #32+#26+#23+#24) سازگار؛ ولی در این سند گاردها نام برده نشده‌اند، فقط «فاز ۲» گفته شده. (ابهام کم در سند اول)
### `prompts/agent-D-fastmode.md`

- خط ۲۰ — اعداد «زیر ~۳۳ دقیقه» و «سقف ~۱۷ کال» منبع‌دار نشده: درخواست مالک «زیر ~۲۰۰۰ ثانیه» است (۲۰۰۰s ≈ ۳۳ دقیقه — سازگار)؛ «سقف ~۱۷ کال» از جمع بودجه‌ها می‌آید (کفی ۱۷ کالی که در worklog Task 28 ذکر شد: «مود quick 10-20 کال از کفی ۱۷ کالی
- خط ۲۴ — قید «از یک جا خوانده شود» که نقض شد و اصلاح شد: بازبینی A روی #6 (Task 25-Bis) برای D «APPROVED با اصلاح stage_budgets — build 720 بدون install در quick، بخوان از lib.QUICK_STAGE_LIMITS» خواست؛ یعنی نگاشت اولیهٔ D دو کلید جدایی‌ناپذ
- خط ۲۱ — «ETA» بدون مبنای محاسبه: مثل FC؛ منبع ETA (میانگین؟ ثابت؟) تعریف نشده و در اجرا ETA ساده شد. (ابهام UI)
- خط ۲۳ — «چیپ تاریخچهٔ ویرایش‌ها» بدون مرز حافظه: تعداد/پایداری چیپ‌ها (session-scoped یا persistent؟) تعریف نشده. (ابهام کم)
### `prompts/agent-D-phase2.md`

- منقضی‌بودن مخزن/توکن (خطوط ۶، ۱۵): `MohannaFateh/Lazarus-CMS` منقضی از Task 24؛ الگوی `<TOKEN>`-در-URL همان ریسک لوکال. سند تاریخی.
- خط ۳۵ — «StubModel» بدون مرجع: تکنیک فیک درخت کامل import با StubModel بدون اشاره به محل تعریف/الگو (احتمالاً در تست‌های D چرخهٔ ۱). خوانندهٔ جدید باید در TASKS.md/T1.2 دنبال کند. (ارجاع ناتمام)
- خط ۳۶ — «تشخیص scheme» بدون مشخص‌کردن مکانیزم: `SESSION_COOKIE_SECURE` شرطی — تشخیص scheme از header (`X-Forwarded-Proto`)؟ پیوند با `trust_proxy` اشاره شده ولی مکانیزم دقیق به memo ج۲۰ سپرده شده. (وابستگی قراردادی به memo — درست ولی برای ب
- خط ۳۷ — دقت دروغ‌سنجانهٔ `isinstance(idx, int) and not isinstance(idx, bool)`:» دقت خوب پایتونی (bool زیرکلاس int است) — نکتهٔ مثبت سند؛ ولی «`ok` فقط با حذف واقعی» و «`if "key" in saved` به‌جای `or`» دو قرارداد کدنویسی بدون نشان دادن کد فع
### `prompts/agent-D-research.md`

- منقضی‌بودن مخزن (خط ۷): `MohannaFateh/Lazarus-CMS` منقضی از Task 24؛ سند تاریخی.
- خط ۲۱ — «دایجست ۲» نام‌تناسب: ارجاع به «نکتهٔ راستی‌آزمایی‌شده از دایجست ۲» در حالی که دایجست فصل‌بندی AIMA طبیعتاً متعلق به ترک R3 است (در R2 دایجست «_digest2_frameworks_aima» بود — نامش «aima» دارد ولی موضوعش فریم‌ورک‌ها است). اگر منظور ه
- خط ۱۹ — «فرصت» در نقشهٔ سه‌جزئی vs «فرصت تبدیل» در DoD: دو نام‌گذاری نزدیک برای یک ستون («فرصت» خط ۱۹، «فرصت تبدیل» خط ۴۶) — یکی‌اند؛ وابستگی لفظی کم‌اهمیت.
- خط ۵۱ — مسیر بدون PDF: سند خوب «نیازمند تأیید با متن کتاب» را اجباری کرده، ولی معیار «مالک فراهم کرد/نکرد» و سررسید پاسخ مالک تعریف نشده — اگر PDF نیاید، خروجی نظری با چند «نیازمند تأیید» رقیق می‌شود و هیچ سازوکار تعقیبی ندارد. (ریسک کیفیت 
### `prompts/agent-D.md`

- منقضی‌بودن مخزن (خطوط ۱۶، ۴۸): `MohannaFateh/Lazarus-CMS` منقضی از Task 24؛ سند تاریخی.
- خط ۳۶ — T1.6 وضعیت «⏸ نیمه»:» حالت ترکیبی «کارت ✅ / اسلایدهای memo» — دقت خوب (تفکیک کار انجام‌شده از تصمیم معلق) ولی قالب وضعیت با بقیهٔ جدول (✅/⏸ کامل) ناسازگار است؛ همان الگو در T5.1 (⏸ + فلگ شرطی ✅)، T5.3 و T5.6 تکرار می‌شود. خواننده با
- خط ۶۵ — ارجاع حفرهٔ تست شکننده: `test_runtime_repair.py:345-350` به snapshot روز انتشار قفل است؛ فایل امروز ۱۱۴۱ خط است و خطوط جابه‌جا شده‌اند (تست PID بازیافت‌شده با نام/محل دیگر). مرجع تاریخی درست، مرجع جاری نادرست. (بدهی اسنادی رایج خانو
- خط ۳۴ — دو گزینهٔ معماری T1.2 بدون انتخاب: «سرو output از origin/port جدا (الگوی runtime.py) یا کوک Path=/admin + CSP سخت» — انتخاب به memo ج۱۶ سپرده شده و «فیکس مستند را اجرا کنید»؛ یعنی سند تصمیم را به سند دیگر موکول می‌کند و الگوی نهایی 

## `research/`

### `research/README.md`

- عدم‌قطعیت تاریخِ پایپ‌لاین نسبت به نسخهٔ فعلی: اعداد دو دروازه (خط ۱۱: «pytest 436 passed + 1 xpassed») مربوط به لحظهٔ نوشتن سند است؛ در tag v5.13.3 دروازه‌ها به ۵۳۵ passed + 1 xpassed رسیده‌اند. سند تاریخی است و به‌روزرسانی نشده — این انتظ
- شکاف ۳ (حافظه): خط ۱۵ ادعا می‌کند «بدون recall معنایی»؛ این عبارت سند تحقیق است نه سند معماری — وضعیت واقعی در `core/memory.py` (مثلاً حافظهٔ رزومه/چت) ممکن است بیش از «فقط یک اجرا» باشد؛ سند خودش این‌ها را «شکاف‌های فرضی» نامیده (خط ۱۱) و 
- ارجاع پرامپت با الگوی `agent-{B,C,D,A}-research.md` (خط ۴۶): ترتیب حروف در brace مطابق ترک‌هاست اما چیدمان نام‌گذاری فایل واقعی `agent-B-research.md` … `agent-A-research.md` است — تطابق دارد؛ ناسازگاری یافت نشد.
- کد مرده / TODO / ریسک امنیتی: یافت نشد (سند فرمان است).
### `research/_digest1_coding_agents.md`

- عددهای خود-برچسب unverified (سند خودش اعلام می‌کند): آخرین release دقیق OpenHands (خط ۱۱)، درصد دقیق اجرای critic+inference-scaling (خط ۱۱)، لایسنس 70B/405B در Hermes 4 (خط ۲۷)، ستارهٔ ~97k Hermes Agent — تک‌منبع (خط ۲۷)، بنچمارک smolagents
- تک‌منبعی دیگر: عدد ستارهٔ smolagents فقط از spheron.network (خط ۲۳)؛ در برابر ستاره‌های دوبدیهٔ OpenHands/SWE-agent/Aider که با بازه ذکر شده‌اند — ناهمگونی منبع عددی، ولی صادقانه گزارش شده.
- اختلاف ظریف تاریخ بین دو سرتیتر: یادداشت فارسی «۲۰۲۶-۰۹» و مهر انگلیسی «2026-09-18» (خط ۳ در برابر ۹) — ناسازگاری واقعی نیست (روز دقیق در یادداشت فارسی حذف شده) اما نقل‌کننده باید تاریخ دقیق خط ۹ را بگیرد.
- ادعای «cited by 2,628» برای مقالهٔ ACI و «15,617»/«3,429» (خط ۱۷، ۳۷، ۴۰): تاریخ‌دار و نسبت به لحظهٔ جستجو؛ رشد استناد یعنی این اعداد کهنه‌اند — سند با قاعدهٔ «trace to snippet» محافظتشان کرده.
### `research/_digest2_frameworks_aima.md`

- عددهای خود-برچسب unverified: آخرین release CrewAI (خط ۱۷)، ستارهٔ MetaGPT (~60k؛ دو tracker متضاد 59.6k/69.9k — خط ۱۹)، ستارهٔ Letta روی صفحهٔ ریپو (خط ۲۱)، ادعای 91,000 AgentScope (خط ۲۳)، نمرات برتر AgentBench (خط ۴۱)، نمرات برتر τ-bench 
- تداخل عددی صریح MetaGPT (خط ۱۹): 59.6k در Jun 2026 در برابر 69.9k در Aug 2025 — ترتیب زمانی معکوس (عدد قدیمی‌تر بزرگ‌تر)؛ سند خودش «trackers conflict» گفته؛ یکی از دو عدد قطعاً منبع‌خطاست.
- ادعای عجیب AgentScope (خط ۲۳): «an outlier 91,000 claim is unverified» — سند به‌درستی آن را دور ریخته؛ خواننده نباید 10,700+ را با آن قاطی کند.
- نقد Timeline نمرات Terminal-Bench (خط ۳۷): نمره 91.9% snapshot و 84.7% ورودی عمومی؛ بدون نسخهٔ TB مقایسه‌پذیر نیست — سند هشدار «leaderboard-version-dependent» را داده است.

## `scripts/`

### `scripts/setup_agent_board.py`

- خط ۲۴ — استخراج توکن با split زنجیره‌ای از URL ریموت: سه شکست قطعی — ریموت SSH (`git@github.com:...`، بدون `://`) → `IndexError`؛ HTTPS بدون اعتبارنامه → `IndexError`؛ HTTPS با `https://TOKEN@host` (بدون دونقطه) → `IndexError`. با خط ۲۳ که 
- خطوط ۱۹–۲۰ — `REPO` و `CWD` هاردکد: `CWD` مسیر مطلق همین ماشین است (اسکریپت غیرقابل‌حمل) و `REPO` مستقل از origin واقعی است — نگهداری دو منبع حقیقت برای «مخزن هدف».
- خط ۱۶۲ — کد مردهٔ قطعی: `have = {c["body"][:40] for c in []}` همیشه `set()` تهی است، هرگز خوانده نمی‌شود؛ بقایای منطق جایگزین‌شده با گارد نشانگر ۱۶۵.
- خط ۲۷ — پارامتر مردهٔ `ok`: امضای `api` یک قرارداد «وضعیت‌های قابل‌قبول» اعلام می‌کند (`PATCH` با `ok=(200,)` در خط ۱۰۰، `update_tracker` در ۲۰۸) ولی بدنه هرگز `ok` را نمی‌سنجد؛ `urlopen` خودش برای هر 4xx/5xx `HTTPError` می‌دهد — پارامتر حی

## `tests/`

### `tests/conftest.py`

- `file_for` خط ۷۵ — تفاوت `.py` با پسوندهای غیر شناخته‌شدهٔ «پایتون‌مانند»:
- `StubModel.__call__` خط ۹۶ — تشخیص audit با «جستجوی زیررشته» در system:
- `file_for` خط ۵۷ — `.json` با کلیدهای assertion حذف‌شدهٔ کوتیشن:
- `target_of` خط ۲۳ — regex non-greedy تا اولین `.` یا newline:
### `tests/test_artifacts.py`

- خط ۶۳/۶۸ (snapshot با فیلتر ناقص): `_walk` فقط `.pyc`/`.pyo` را حذف می‌کند؛ اگر میان دو snapshot فایل غیر-pyc دیگری در پکیج تغییری کند (مثلاً `.pyc~`، خروجی ابزارهای دیگر، یا فایل موقت کامپایلر با پسوند دیگر)، تست قرمز می‌شود بی‌ربط به save
- خط ۱۱۶–۱۳۲ (فقط شاخهٔ JSONDecodeError): از سه شاخهٔ fallback در `load_proposal` فقط خرابی JSON تست شده؛ `FileNotFoundError → blank` بدون backup (proposal_engine.py:93-94) و ساختار dict بدون کلید `project_proposal` (۹۹-۱۰۱) اینجا قفل نیستند 
- خط ۷۹–۸۵ (بلعیدن OSError در `_keep_broken_copy`): اگر خودِ backup شکست بخورد (دیسک پر/دسترسی)، بایت‌های خراب بی‌ردپا از دست می‌روند و `load_proposal` به blank می‌رود؛ تست این مسیر را ندارد و کد ریسکش را در خود دارد.
- خط ۲۴ (میان‌بُر خصوصی): fixture `_workspace` را مستقیم می‌نویسد نه از `set_workspace`؛ اگر روزی paths.py وضعیت داخلی را به جای دیگری ببرد (مثل cache)، تست بی‌اثر می‌شود؛ همچنین چون `PROPOSAL_PATH`/`MARKDOWN_PATH` هنگام import از workspace ا
### `tests/test_ask_ai.py`

- خط ۷۱ (پچ سراسری ضمنی): `monkeypatch.setattr(lib.time, "sleep", ...)` روی خودِ ماژول سراسری `time` می‌نویسد (lib.time همان time است، نه ماژول محلی) — در طول هر تست، هر `time.sleep` دیگری در پروسه (حتی از threadهای دیگر) هم بی‌اثر می‌شود. مح
- خط ۱۱۰ (شرط رشد، پوشش ناقص): فقط شاخهٔ `finish == "length"` تست شده؛ دو شاخهٔ دیگرِ همان شرط — `finish` خالی/غایب (رشد می‌کند) و `finish == "stop"` با محتوای خالی (رشد نمی‌کند و فوراً به پیام «empty content» بدون رشد می‌رسد) — بی‌تست‌اند؛ ی
- خط ۴۴–۴۵ (نیمهٔ گم‌شدهٔ گارد اسکریپت): «بیشتر از پاسخ‌های اسکریپت‌شده» گرفته می‌شود اما «کمتر» نه — اگر ask_ai در یک سناریو زودتر از اسکریپت تسلیم شود، پاسخ‌های مصرف‌نشده بی‌سروصدا می‌مانند و تنها assertهای budgets جلویشان را می‌گیرند (که د
- خطوط ۸۱–۹۳ و ۱۰۶–۱۱۹ (پین‌های عددی بدون ثابت مشترک): منحنی [2000,4000,8000,16000,16000] و ضریب ۲ هم‌زمان به دو ثابت lib (`MAX_OUTPUT_TOKENS` و منطق `min(*2)`) گره است؛ فقط سقف با `lib.MAX_OUTPUT_TOKENS` مقایسه می‌شود و ثابت شروع (2000) هر ب
### `tests/test_blueprint_quick.py`

- خط 11 (`import json`) — import مرده؛ در کل فایل هیچ `json.` وجود ندارد (فایل داده‌ها را به‌صورت dict دستی می‌سازد). باید حذف شود؛ اثر عملی جز نویز لینتر ندارد.
- خط 241-255 (`test_the_seconds_cap_goes_rule_based`) — سه ریسک ظریف: (۱) تایمینگ: `sleep(0.08)` در برابر `max_seconds=0.05`؛ اگر scheduler بسیار دیر اولین کال را اجرا کند مشکلی نیست، اما اگر `sleep` به‌دلیل بار CI زیر 0.05 واقعاً طول بکشد و 
- خط 220-238 (`test_the_call_cap_bounds_the_map_retries`) — علاوه بر `call budget of 3 ran out`، دلیل دیگری هم در reasons است (`no usable map after 3 call(s): HTTP 500...`)؛ assertها substring-اند پس شکننده در برابر بازنویسی پیام (مثل `degrad
- خط 140 (`len(...) == bp.QUICK_MAX_PAGES == 12`) — زنجیرهٔ مقایسه همزمان به مقدار literal 12 و به ثابت ماژول وابسته است؛ اگر دیوار در آینده پارامتریک شود تست همچنان literal 12 را می‌خواهد (تصمیم آگاهانهٔ قفل عددی، اما بدهی تغییر آینده).
### `tests/test_blueprint_split.py`

- خط ۷۷ — `hasattr` روی چیزی غیر از dict ماژول: `hasattr(bp, n)` برای نمادهایی که فاساد ممکن است دینامیک بدهد (مثلاً `__getattr__` ماژول-سطح) هم سبز می‌شود؛ تست ۵.۳ (`vars(bp)`) این شکاف را برای `REQUIRED` کامل می‌کند — پس ترکیب ۵.۱+۵.۳ پوشش 
- خط ۶۹ — `REQUIRED = sorted(HOME) + _FACADE_OWN + _PASSTHROUGH` شامل `_STAGES`-های سری private: هر تغییر نام داخلی در ۴ ماژول خانه (مثلاً تغییر `_apply_api`) این فایل را قرمز می‌کند حتی اگر هیچ مصرف‌کنندهٔ بیرونی آن را استفاده نکند — قفلِ سط
- خط ۱۸۰–۱۸۱ — حلقهٔ انتظار تا ۳ کال: اگر pool هرگز به ۳ نرسد (مثلاً worker قبل از ثبت کال سوم در گارد `stopped` بگیرد، تغییر آیندهٔ درایور)، حلقه با اتمام deadline رها می‌شود و تست به‌جای fail روشن، در `box["done"] == 3` (خط ۱۸۶) می‌میرد با 
- خط ۱۶۹ — `gate.wait(timeout=5)`: اگر نخی اصلی دیر برسد و worker بعد از timeout از گره آزاد شود، ترتیب «۳ کال اول متوقف‌شده» می‌لغزد (workerهای ۴+ شاید زودتر از stop اجرا شوند)؛ timeoutها (5s/5s/10s) در CI کند هم ریسک flaky-ظریف دارند. ملاحظ
### `tests/test_brief_guarantees.py`

- خط 40 + proposal_engine.py:431-439 (تشخیص از بیرون تزریق می‌شود) — هیچ تستی در این فایل اتصالِ واقعیِ «متنِ کاربر → detect_language → build_brief» را نمی‌سنجد؛ متن فارسیِ description (خط 40) هرگز مصرف نمی‌شود و اگر کسی ترتیب intake→brief را
- proposal_engine.py:952-954 (سطوح `_same_technology`) و خط 143-147 این تست — تطبیق substring است: توکنِ `react` در «React Native» هم هست، پس `_same_technology("React Native", "React (Vite)")` برابر True می‌شود و استکِ وعده‌داده‌شدهٔ «React N
- خط 100-110 — assert `"PostgreSQL -> SQLite" in assumptions[0]` به قالب دقیق رشتهٔ ledger (`f"{slot}: {declared} -> {real}"`) وابسته است؛ بازنویسی پیام assumption تست را می‌شکند (کوپل رشته‌ای، هم‌الگوی بقیهٔ فایل‌های تست این موج). همچنین تست
- پوشش‌نیافتگی قراردادی — سومین تضمینِ `_normalize_brief` (خطوط 442-449: حذف overlap بین core_features و out_of_scope و پاک‌سازی ecommerce وقتی has_payments) در این فایل بی‌تست است، با آنکه عنوان فایل «guarantees جمعِ brief» است؛ پوشش آن فقط 
### `tests/test_budget_gates.py`

- خط ۶۳ — سقف overshoot با ثابتِ patch-نشده حساب می‌شود: تست `blueprint_units.MAX_WORKERS` را ۱ می‌کند ولی سقف را `6 + bp.QUOTA_WALL + bp.MAX_WORKERS` می‌گیرد؛ `bp.MAX_WORKERS` آبجکتِ عددی re-export شدهٔ فاساد است که هنگام import بسته شده (bl
- خط ۵۵–۵۶ و ۸۶–۸۷ — `apply_result` عمداً no-op و `should_stop=None` به‌صورت positional: `None` در آرگومان هفتم جای `progress` می‌نشیند (امضای blueprint_units.py:157–168)؛ درست، ولی شکننده در برابر جابه‌جایی پارامترهای future (یعنی هر تغییر ت
- خط ۵۹ — تکیه بر رانش ThreadPool بدون همگام‌سازی صریح: ۶ success از ۲۰ به این بسته است که worker پس از served=0 با 429 بلافاصله دیوار را در نخی اصلی بالا ببرد (`hit_quota` از as_completed)؛ با `MAX_WORKERS=1` و `sleep(0.02)` قطعی در عمل، ولی
- خط ۱۲۵ و ۱۵۲ — `build_blueprint` با `resume` پیش‌فرض True و بدون `only`: مسیر stageهای بعدی (method/table/ui/...) با architecture قلابی `{"layers": [], "modules": []}` اجرا نمی‌شود چون `modules` خالی → «no architecture yet - stopping here» 
### `tests/test_cleanup.py`

- خط ۱۰ (import مرده): `Path` وارد و هرگز مصرف نشده — هر دو تست مسیرها را از `tmp_path` می‌سازند؛ تنها import زائدی که در یک فایل «پاک‌سازی» باقی مانده است (نمادین اما قابل حذف).
- خط ۳۸–۴۶ (assert ناتمام در جهت مقابل): تست فقط بقای root را قفل می‌کند؛ حذف شدن `child` (رفتار موردانتظار سویپ برای دایرکتوری خالی که مانیفست شناخته) assert نمی‌شود — اگر `_prune_empty` روزی هیچ‌چیز را حذف نکند، این تست هم سبز می‌ماند و گار
- خط ۵۹ (قفل رشته‌محور): `"url_for('preview'" not in page` به شکل دقیق صدا زدن url_for گره است؛ اگر قالب همان مرجع مرده را با URL هاردکد `/preview/...` بنویسد، assert سبز می‌ماند و شاخهٔ مرده برمی‌گردد — یک `"preview" not in page` فراگیرتر بو
- خط ۵۵ (وابستگی به محتوای fixture): unlink `index.html` به این تکیه دارد که `app_ctx` دقیقاً همان فایل را ساخته (test_web.py:52-53)؛ اگر fixture فایل دیگری بگذارد، sites خالی نمی‌شود و تست قرمزِ گمراه‌کننده می‌دهد.
### `tests/test_config.py`

- ایزولاسیون کاملاً معلق به یک پچ — بدون گارد دفاعی (خطوط ۱۱ و ۶۹). `monkeypatch.setattr("pathlib.Path.home", lambda: tmp_path)` با lambda بدون `self` تعریف شده؛ دو پیامد: (الف) اگر `Config` روزی `Path.home()` را روی یک instance صدا بزند (`p.
- حفرهٔ assert در تست مهاجرت (خطوط ۸۵–۹۱). حذف `setup_hash` فقط در حافظه assert شده (خط ۸۶)؛ روی دیسک فقط `"password"` و مقدار `oldpass123` چک می‌شود (۹۰–۹۱). اگر پیاده‌سازی `setup_hash` را در فایل دیسک باقی بگذارد، تست سبز می‌ماند.
- `remove_model(99)` فقط no-raise را می‌سنجد (خطوط ۱۱۵–۱۱۷). پس از خط ۱۱۷ هیچ assertی نیست: اگر `remove_model` با index نامعتبر به‌اشتباه لیست را خالی کند یا مدل دیگری را حذف کند، تست نمی‌گیردش (docstring داوری zone-4 هم همین را ثبت کرده: doc
- یگانگی secret_key ناقص سنجیده می‌شود (خطوط ۶۴–۷۱). فقط بین دو نصبِ تازه در یک session مقایسه می‌شود؛ اگر `secret_key` در هر بار نمونه‌سازی `Config()` روی همان home دوباره تولید شود (پایداری بین اجراها)، این تست سبز می‌ماند — هیچ تستی «دومین
### `tests/test_editor.py`

- خط ۱۱ — import مرده: `json` هیچ‌جا مصرف نمی‌شود (ژورنالِ «خراب» در ۲۰۷–۲۰۸ با `open().write` رشتهٔ خام ساخته می‌شود). فلاک فیلتر lint هم نمی‌گیرد چون تست‌ها فلاک نمی‌شوند؛ بدهی تمیزکاری صرف.
- خط ۱۳۶ — پایش `.tmp` فقط در ریشه: `os.listdir(ed.root)` زیرپوشه‌ها را نمی‌بیند؛ `atomic_write` فایل temp را کنار مقصد می‌سازد، پس اگر سناریو در `backend/` می‌نوشت، نیمهٔ «no temp left» بی‌اثر می‌شد. با کیس‌های فعلی (a.txt) بی‌اثر است ولی قر
- خط ۱۴۵ — import درون‌تابعی `MAX_FILE_BYTES`: ناهمگون با الگوی `editor_mod` برای دو سقف دیگر (۱۵۲، ۲۳۴)؛ اگر نام ثابت در src جابه‌جا شود خطا فقط در بدنهٔ همین تست ظاهر می‌شود نه در collection.
- خطوط ۲۲۸–۲۴۳ — وابستگی به متن پیام: مسیر break در `rollback` (editor.py:393–394) با تطابق رشته‌ای `"backup"` و `"missing"` روی پیام ۴۴۸–۴۴۹ تشخیص داده می‌شود. تغییر لحن پیام → rollback به‌جای توقفِ نرم، استثنا را منتشر می‌کند و همین تست مرد
### `tests/test_engine_selftest.py`

- خط ۳۹/۴۵ — پاک‌سازی `tr.results` سراسری بدون نشست‌بندی: اگر در آینده تست‌هایی موازی (`pytest-xdist`) یا تست‌های دیگری که `tr.results` را پر می‌کنند اضافه شوند، دو فراخوانی هم‌زمان روی یک list سراسری رقابت می‌کنند؛ این فایل خودش می‌تواند نتا
- خط ۴۲ — اجرای لایه‌ها مستقل از `main()` هارنس: فهرست `LAYERS` دستی از `main()` کپی شده (کامنت خط ۲۲ «same six … in the same order»)؛ اگر لایهٔ هفتمی به `main()` اضافه شود این فایل بی‌صدا از آن غافل می‌ماند — هیچ assertی نمی‌تواند «فهرست LAY
- خط ۳۷ — تزریق رشته به‌جای Path: `str(tmp_path)` جایگزین مقدار پیش‌فرض رشته‌ای `OUTPUT_DIR` می‌شود؛ سازگار با مصرف `os.path.join` در هارنس، ولی اگر هارنس روزی انتظار `Path` داشته باشد (و `.mkdir` صدا بزند) می‌شکند — جفت‌سازی نوع، قرارداد ضمن
- خط ۴۱ — `redirect_stdout` فقط stdout را می‌گیرد؛ هر چک که به stderr چاپ کند یا `logging` تنظیم‌شده هارنس مستقیم به لاگ pytest می‌رود — مشکلی نیست ولی پیام خطای ۴۹–۵۴ فقط stdout را در اختیار می‌گذارد؛ اگر علت شکست در stderr باشد در گزارش CI 
### `tests/test_executor.py`

- خط ۱۹ — import مرده. `compiler_engine` وارد می‌شود ولی هیچ‌جا استفاده نمی‌شود؛ کامپایل برنامهٔ مرجع داخل `conftest.reference` انجام می‌شود (conftest.py:۱۱۶–۱۱۸). احتمالاً بازماندهٔ نسخه‌ای که تست خودش کامپایل می‌کرد؛ فقط بار lint، بدون اثر 
- خطوط ۶۲–۶۵، ۱۱۴، ۲۱۶ — پین‌های عددی چندلایه روی برنامهٔ مرجع. `(84, 0, 0)` + `len(files) == 61` + `calls == 78` در یک تست، `audits == 8` و `calls == 12` در دو تست دیگر: هر تغییرِ کوچک کامپایلر (یک صفحهٔ تازه، یک VERIFY) سه assert را هم‌زمان
- خطوط ۱۱۵–۱۲۶ — پایداریِ `todo` روی دیسک صریحاً تست نشده. `test_audits_are_recorded_not_written` وضعیت `todo` را از کپی in-memory می‌خواند و `test_status_is_saved_to_disk_as_it_goes` فقط `instructions` را از دیسک assert می‌کند؛ «todoهای clea
- خط ۲۱۶ — عددِ ۱۲ به ترتیب دستورالعمل‌ها گره خورده. «یازده دستورالعمل تا checkpoint بوت‌استرپ + یک retry» فقط با چیدمان فعلی برنامهٔ مرجع و `MAX_ATTEMPTS == 2` (executor.py:۶۷) برقرار است؛ جابه‌جایی `backend/app.py` یا تغییر سیاست retry، پیا
### `tests/test_executor_gates.py`

- پوشش‌نیافتگی شاخهٔ relative (executor.py:877-896) — هیچ تستی در این فایل فرم `from . import x` یا `from .mod import y` را نمی‌سنجد؛ در حالی که `_missing_local_imports` منطقِ پرشِ نقطه‌ها (`dots - 1`, خط 882-883) و خود regex `_RELATIVE_IMPOR
- `_PLAIN_IMPORT` نقطه الزامی دارد (executor.py:852-854) — الگو `(?:\.\w+)+` یعنی bare `import backend` (بدون نقطه) توسط هیچ‌یک از سه regex اسکن نمی‌شود (`_ABSOLUTE_IMPORT` فقط `from ... import ...` است)؛ تستی هم این شکاف را قفل یا انکار نمی‌
- regex به‌جای ast در `_missing_local_imports` — `re.MULTILINE` خطوطِ داخل رشته‌های سه‌گیومه (docstring/مثال مستندات) را هم می‌بیند؛ فایلی که در docstringش خطی با `import backend.services.ghost` شروع شود false positive می‌گیرد. تست‌ها فقط سور
- خط 46-49 و بقیه (کوپل به فرمت پیام) — مقایسهٔ دقیق لیست‌ها با رشته‌های پیام، آگاهانه سخت‌گیرانه است ولی یعنی هر بازنویسی فونتِ پیام (مثلاً حذف پرانتز) این فایل را می‌شکند؛ با ماهیت «پیام = قرارداد» قابل‌دفاع است، فقط نگهدارنده باید بداند.
### `tests/test_extract.py`

- خط ۳۸ — بلاک نقل‌قولی snippet با تگ `python` و سطر `import os` مشترک با `PY`: تست «بزرگ‌ترین بلاک می‌برد» را با `"def main" in code` می‌سنجد؛ اگر استخراج هر دو بلاک را ادغام کند باز همین assert سبز می‌ماند (ادغام هرگز قرارداد است نیست، ولی 
- خط ۷۳ — `test_a_comment_is_a_file_and_not_prose` بر «شروع‌گر پایتون برای کامنت» تکیه دارد؛ docstring ادعا می‌کند `# ...` فایل است، اما executor `_STARTERS[".py"]` را کامنت شامل نمی‌کند (خط ۹۰–۹۵ executor: `import/def/class/...`) — سبز ماندن
- خط ۸۸ — import داخل تابع: تنها `json` این فایل داخل تست import می‌شود؛ بی‌ضرر ولی ناسازگار با سبک خط ۱۲–۱۴.
- خط ۱۰۱ — مقایسهٔ `strip()` به‌جای `rstrip()+"\n"`: قرارداد شکل نهایی خروجی (`body.rstrip() + "\n"`، executor.py:۲۱۹) در این تست دیده نمی‌شود؛ `extract_code(broken...)` می‌تواند `"\n"` وسط را نگه دارد و تست متوجه نشود — سطح assert کمتر از تض
### `tests/test_fast_mode_ui.py`

- خط ۲۹۹–۳۰۲ — پاک‌سازی کامنت ناقص در تست no-hardcode: فقط `//`خطی حذف می‌شود (`re.sub(r"//[^\n]*", "", script)`)؛ کامنت بلوکی `/* */` و محتوای رشته‌ها حذف نمی‌شوند؛ اگر قالب روزی «420» را در رشته یا URL (مثلاً پارامتر `?x=420`) بنویسد، تست f
- خط ۶۷ — `c.csrf_token` بلااستفاده در این فایل: روی کلاینت ست می‌شود اما هیچ POST بعدی این فایل توکن را با آن ارسال نمی‌کند (تنها POST فایل، `_login` داخل خودش توکن می‌سازد) — ویژگی مردهٔ منسوب به «mirrors test_web's shape» که خواننده را به 
- خط ۳۴۲ — fetch استاب هارنس `Promise.reject` بی‌گیرنده می‌سازد: هر `fetch` واقعی در اسکریپت صفحه یک unhandled rejection تولید می‌کند که در Node ≥ 15 به‌طور پیش‌فرض کرش process است؛ یعنی هارنس عملاً فقط اسکریپتی را می‌پذیرد که در این مسیرها f
- خط ۴۱۷–۴۱۸ — skipif کورِ پوشش: در runner بدون node، کل سناریوهای JS بی‌اجرای سبز می‌مانند؛ هیچ شمارش «skip» قراردادی گزارش نمی‌شود — ریسک بازگشتِ به‌عقب JS که فقط روی runner دارای node دیده می‌شود.
### `tests/test_fastmode_fc.py`

- خط ۳۱۳–۳۱۴ — assert با مسیر پیش‌فرضِ بی‌صدا: `(result.get("repairs") or {}).get("import") or {}` سپس `outcome.get("rounds", 0) <= 2`؛ اگر `toolchain` ساختار `repairs` را تغییر دهد یا کلید `"import"` جابه‌جا شود، شرط با مقدار پیش‌فرض `0 <= 2
- خط ۲۸۹ — شکنندگی عمدی استاب: `StubAsk(["still not python"] * 4)` بر فرض «هر دور حداکثر ۲ کال درون‌فایلی» (کامنت ۲۸۷–۲۸۸) است؛ هر تغییری در تعداد تلاش‌های درون‌فایلی، به‌جای assert معنادار، با `AssertionError("the stub ran out of replies")` 
- خط ۴۹۲ — قرارداد ری‌استارت فقط با `>= 2`: کامنت می‌گوید «down on the patch, up on the old code» اما assert `>= 2` ری‌استارت سوم/اضافی را می‌پذیرد؛ `== 2` دقیق‌تر بود.
- خط ۵۳۶–۵۴۴ — سقفِ قفل‌نشده: در تست قفل اعداد، `QUICK_AGENT_MAX_SECONDS` (۲۴۰.۰؛ `toolchain.py:82`) تنها سقف عددی quick است که پین نشده؛ تغییر بی‌سروصدای آن از این دروازه عبور می‌کند.
### `tests/test_fonts.py`

- جاروی تست ۴ غیربازگشتی و مقید به چیدمان تخت است (خط ۵۰). `_TEMPLATES.glob("*.html")` فقط سطح اول پوشه را می‌گیرد؛ امروز templates تخت است (۱۰ فایل: base/error/index/login/setup/settings/user/admin/chat/api_settings — تأیید با LS) اما اگر رو
- `_TEMPLATES` سورس repo را می‌سنجد نه بستهٔ نصب‌شده (خط ۱۷). مسیر از `Path(__file__).parents[1]` ساخته می‌شود؛ در اجرای pytest از checkout درست است، اما تست ۳ در docstringش ادعای wheel/package-data دارد (خط ۳۹) در حالی که موجودی wheel را مست
- تست ۲ تعداد نما را دقیق پین می‌کند (خط ۳۴: `== 3`). پیام خطا («a bundled family lost its face») لحن «حداقل» دارد، اما شرط دقیقاً برابر-۳ است؛ افزودن هر نمای چهارم (مثلاً face جدا برای وزن‌ها یا خانوادهٔ جدید) بدون ویرایش این عدد قرمز است — 
- تست ۱ فقط یک صفحهٔ رندر را می‌بیند. زنجیرهٔ رندر برای صفحات دیگر (settings/setup/chat) تست رندر ندارد؛ پوشش‌شان فقط از جاروی سورسِ تست ۴ می‌آید. اگر فونت راه‌دور در رانتایم با JS تزریق شود (بدون رشتهٔ literal در قالب — مثلاً از استرینگ چسبا
### `tests/test_gate_vocabulary.py`

- خطر AttributeError روی نقل‌قول خالی (خط ۵۴ و ۵۵). `token = match.group(1) or match.group(2)`؛ اگر یک رشتهٔ canned روزی «`«»`»» (گیومهٔ خالی) داشته باشد، `group(1)` رشتهٔ تهیِ falsy می‌شود و `group(2)` برابر `None` برمی‌گردد → `token=None` →
- تست ۴ ضعیف‌تر از ادعای docstring خودش است (خطوط ۱۴۸–۱۵۳). docstring می‌گوید «هر سه زبان باید واژهٔ confirm را از review1 بیرون بدهند»، اما خط ۱۵۱ intent را با `_` دور می‌ریزد و assert فقط «وجود هر token آموزش‌دیده از review1» را می‌سنجد؛ اگ
- مقید‌شدن به صفات private سه ماژول (خطوط ۷۳، ۸۵–۹۵، ۱۶۰–۱۶۲). `session._YES/_NO`، `proposal_runner._YES`، `intake._QUIT/_CANNED/normalize` — تست «سیم‌کشی واقعی هر استک» را می‌بندد (نیت درست)، اما refactor نام‌گذاری داخلی (مثلاً انتقال به `ga
- تست ۲ امروز ذاتاً بی‌اثر است (خطوط ۱۲۸–۱۳۳ با `KNOWN_BROKEN=set()` خط ۱۰۳). روی مجموعهٔ خالی می‌چرخد؛ ارزشش فقط مشروط به آینده است — اگر مدخلی بدون دلیل و بدون تست شکست اضافه شود هیچ گاردی بر «دلیل» ندارد (فیلد reason در نوع tuple وجود ندار
### `tests/test_isa_contract.py`

- :30-31 — fixture function-scoped در برابر `reference` جلسه‌ای. 4 تست `program` را می‌خواهند → 4 کامپایل کامل تکراری در هر اجرا؛ `tests/conftest.py:107-118` دقیقاً برای همین «پرداخت یک‌بار، deep-copy در هر تست» نوشته شده و این فایل از آن است
- :61-62 — monkeypatch از مسیر `ce.isa.validate_program`. این پچ فقط وقتی اثر دارد که `compiler_engine` در نقطهٔ فراخوانی از صفت ماژول `isa` استفاده کند (`isa.validate_program(insts)`)؛ اگر روزی به `from .isa import validate_program` ریفکتور 
- :69 — وابستگی به ثابت خصوصی `ce._ISSUE_CAP`. طول لیست را با همان ثابتی می‌سنجد که تولید می‌کند؛ اگر کلاهک بدون تغییر این ثابت هاردکد شود، تست کور می‌شود (اقتضا: به‌جای 200 literal، خود ثابت خوانده می‌شود — بدهی کم).
- :78 — `next(...)` بدون default. اگر ROM مرجع روزی دستور `EMIT_UTIL` نداشته باشد، تست با `StopIteration` (بازنمایی بی‌پیام pytest) می‌میرد نه با assert معنادار.
### `tests/test_match_transparency.py`

- خط ۱۲۳ (کد مرده): `bp["ui"]["screens"][0]["calls"] = ["POST /api/ghost"]` — `_blueprint(["POST /api/ghost"])` در ۱۱۹ همان مقدار را گذاشته؛ این انتساب هیچ‌چیز را تغییر نمی‌دهد و فقط خواننده را گمراه می‌کند که شاید تغییری رخ داده باشد.
- خط ۱۳۸ (تقارن ناقص با قرینه): assert گپ ادمین فقط `where` را می‌سنجد؛ متن `what` (مثل «POST /api/ghost» در نسخهٔ فرانت، خط ۱۰۰–۱۰۱) قفل نشده — اگر مسیر admin متن خام را از گپ حذف کند، این تست سبز می‌ماند.
- خطوط ۹۶–۹۷ و ۱۳۴–۱۳۵ (انتخاب first-match): `next(d for d in drafts if ...)` اولین draft منطبق را می‌گیرد؛ اگر `_select_frontend`/`_select_admin` روزی چند `EMIT_PAGE` برای یک screen بسازند یا ترتیب drafts عوض شود، تست بی‌سروصدا هدف دیگری را 
- خط ۹۲/۱۰۵/۱۱۷ (وابستگی به پروفایل پیش‌فرض): `profiles.get()` پروفایل DEFAULT را از دیسک می‌خواند؛ رفتار `_select_frontend` (مثلاً فریزِ `BASE_COMPONENTS` و اینکه `ContactForm` جزو پایه‌ها نیست) به محتوای پروفایل پیش‌فرض گره است — تغییر پروف
### `tests/test_memory.py`

- مسیرهای «نوع غلط» پوشش ندارند. `memory.py:51` و `:62` برای JSON معتبر اما از نوع اشتباه (dict به‌جای لیست، لیست به‌جای dict) پیش‌فرض برمی‌گردانند؛ هیچ تستی این شاخه را نمی‌زند — هر چهار تست فقط شاخهٔ `ValueError` (JSON نامعتبر) را پوشش می‌د
- ناسازگاری مستندسازی موجود: `project-map/src/lazarus/core/memory.py.md:135` این تست‌ها را «round-trip/سقف/clear» توصیف کرده و `:124` مدعی است «تست‌ها به literal ۱۰۰ چسبیده‌اند (tests/test_memory.py)» — هیچ‌کدام با محتوای فعلی فایل نمی‌خواند 
- آینه‌شدن فرمول نام بکاپ (خطوط ۱۴ و ۴۴). تست از همان `with_suffix(".json.broken")` استفاده می‌کند که پیاده‌سازی (memory.py:42) می‌سازد؛ اگر نام فایل حافظه به پسوند دیگری تغییر کند هر دو هم‌زمان تغییر می‌کنند (قفلِ فرمول، نه نام literal — قوی
- قرارداد ضمنی «class-level `Path.home()`» (خطوط ۹، ۲۰، ۲۹، ۳۹). مثل test_config.py، lambda بدون `self` پچ می‌کند؛ اگر Memory مسیر را غیر از `pathlib.Path.home()` حل کند (env/expanduser)، ایزولاسیون بی‌صدا از دست می‌رود — البته اینجا چون تست‌
### `tests/test_migration.py`

- `test_migration_is_persisted_not_just_in_memory` خط ۶۱–۷۰ — assert «حذف setup_hash روی دیسک» غایب است: تست `test_old_setup_hash_is_dropped` فقط state حافظه (`cfg.data`) را چک می‌کند؛ اگر `save()` برای آن تغییر اجرا نشود (فرض خطایی در `chang
- `test_genuine_first_run_flag_survives` خط ۳۸ — username قلابی کوتاه‌تر از تولید واقعی: `_generate_username` (config.py:280) دقیقاً `usr_` + ۱۰ کاراکتر می‌سازد؛ این تست `usr_AbCdEf1234` (۷ کاراکتر بعد از پیشوند) می‌فرستد. قفل‌شده در شرط فقط 
- خط ۱۸ — monkeypatch روی `"pathlib.Path.home"` به‌صورت رشته‌ای: تزریق مسیر-متنی مستقیماً به هدف می‌خورد و کار می‌کند، ولی اگر کدی در src به‌جای `Path.home()` از `os.path.expanduser("~")` یا متغیر `HOME` استفاده کند از قلابی می‌گریزد؛ در conf
- خط ۶۶ — `Config()` discard شده: اگر `Config.__init__` در آینده effect جانبی حیاتی‌تری (مثلاً لاگ یا قفل) بگیرد، این الگوی «ساخت و رهاکردن» هیچ گاردی ندارد؛ مشکلی فعلی نیست، سبک‌زدنی است.
### `tests/test_program_determinism.py`

- :19-21 ↔ compiler_engine.py:104-106 — شکاف بین ادعای docstring و مکانیزم. docstring می‌گوید «compare the raw bytes»، اما `_canonical` با `sort_keys=True` ترتیب درج کلیدها را ماسک می‌کند و `save_program` هم `json.dumps(..., indent=2)` بدون `
- :24-27 — دامنهٔ تک‌پردازه‌ای. هر دو کامپایل در همان فرایند و همان interpreter اجرا می‌شوند؛ `PYTHONHASHSEED` و وابستگی به نسخه/پلتفرم آزموده نمی‌شود. البته sort_keys اثر hash-seed را روی مقایسه خنثی می‌کند، پس گیت فعلی از ناپایداری key-orde
- :34-35 — `json.dumps` بدون `sort_keys` برای جست‌وجوی رشته. دو assert پایانی روی رشتهٔ ترتیب‌دار-به-درج می‌گردند؛ برای تست «غیبت زیررشته» بی‌ضرر است (غیبت، مستقل از ترتیب است)، فقط اگر روزی کلید ساعت داخل یک مقدارِ رشته‌ای تو در تو باشد باز 
- :39-40 — import داخلی `tempfile`/`Path`. سبکِ ناسازگار با :13-16؛ دلیلی (کاهش هزینهٔ import) قابل‌دفاع است ولی چون فقط یک تست مصرفش می‌کند، خوانایی را کمی می‌شکند.
### `tests/test_proposal_gates.py`

- خط ۱۳ — `import json` مرده: در کل فایل مصرف ندارد (Grep تأیید می‌کند)؛ در src هم `json.dumps` فقط داخل prompt audit است. لینتر سطح پروژه این را نمی‌گیرد یا noqa ندارد.
- خط ۱۷۹ — monkeypatch روی `ask_json` به‌عنوان attribute ماژول: در audit (:۷۰۸) و apply_change (:۱۲۸۰) فراخوانی به‌صورت نام سادهٔ ماژول است پس patch می‌گیرد؛ اما اگر روزی `ask_json` در تابع import شود (`from .lib import ask_json`)، patch بی‌ا
- خط ۲۸۹–۲۹۰ — جای‌گذاری دستی `proposal["audit"]`: تست markdown audit را به‌صورت dict دستی تزریق می‌کند و `quality_report` آن را می‌خواند؛ اگر شکل dict audit تغییر کند (کلید تازه یا تغییر `ai`)، این تست به‌جای قرمزشدنِ معنادار فقط ساکت متن پی
- خط ۶۸ — پاسخ placeholderِ ۱۱۹کاراکتری زیر آستانه نمی‌ماند: تست placeholder عمداً بلند است تا فقط گیت placeholder سیگنال بدهد؛ ولی assert `any(...)` است — اگر گیت‌های دیگر هم issue بدهند تست سبز می‌ماند؛ یعنی «تنها بودن دلیل» هیچ‌جا قفل نشده
### `tests/test_quick_mode.py`

- خط 155-156 (`import time as _t` داخل حلقه) — import داخل بدنهٔ حلقهٔ poll؛ هر ۲۰۰ تکرار تکرار می‌شود. کارکردی نیست ولی سبک‌ناشایست و فریبنده است (باید بالای فایل می‌بود؛ `time` اصلاً در سطح ماژول import نشده).
- خط 150 و 164 (`deadline = lib.QUICK_TOTAL_SECONDS` / `del deadline`) — متغیر ساخته و بلافاصله حذف می‌شود؛ کد مردهٔ محض و نشانهٔ بازماندهٔ نسخهٔ قبلی تست.
- خط 135-142 (`test_meter_time_cap_beat`) — دو ریسک: (۱) poke مستقیم `meter.max_seconds = 0.0` قرارداد سفید-جعبه با `StageMeter` است؛ اگر نام صفت تغییر کند تست با AttributeError می‌میرد نه با پیام قراردادی. (۲) شرط داخلی lib.py:710 سخت‌گیرانه
- خط 173 و 212-217 (`open(...).read()` بدون close) — فایل‌هندل بسته نمی‌شود (ResourceWarning در pytest با -W error ممکن است بشکند)؛ الگوی `with open` رعایت نشده.
### `tests/test_quick_stage_notes.py`

- خط ۱۷ (import مرده): `re` هیچ‌جا مصرف نشده؛ پارس با `S._STAGE_LINE` است — حذف‌پذیر بدون اثر.
- خط ۲۴ (import مردهٔ دوم): `projects` وارد شده و هرگز مصرف نمی‌شود (نه در fixture، نه در تست) — نشانهٔ copy-paste از سوییپ سشن.
- خط ۱۲۶–۱۲۷ (استابِ ظریف روی gate): `build_quick_map → lambda proposal: {}` یعنی نقشهٔ واقعی ساخته نمی‌شود و چهار گام بعدی (نگاشت/دروازهٔ سریع/اعتبارسنجی) روی نقشهٔ خالی می‌دوند؛ تست به «تحمل موتور نسبت به نقشهٔ تهی» وابسته است — اگر دروازهٔ
- خط ۴۵–۵۰ (polling با سقف ۵ ثانیه): چون همهٔ کارها استاب‌اند سقف دور از دسترس است؛ اما اگر روزی بخشی واقعی (مثلاً `lib.use_config`) بماند، CI کند می‌تواند ۵ ثانیه را ببلعد و assert خط ۵۰ پیام «never finished» بدهد — محدودیت پنهان اما قابل‌قب
### `tests/test_retry_visibility.py`

- تست ۶ (۱۶۸–۱۸۶) به بقای `_note` بعد از `_finish` تکیه می‌کند: `_finish` (jobs.py:161–177) فقط `now` را خالی می‌کند و `_note` را پاک نمی‌کند؛ snapshotِ job تمام‌شده بنابراین هنوز «⏳ …» را در `now` دارد و assertهای ۱۸۵–۱۸۶ دقیقاً از همین رفتا
- خط ۱۱۹–۱۲۰ — continuation داخل رشتهٔ پیام: `"...for a retry that \` + newline + `never comes"` کل whitespace تورفتگی خط بعد را داخل متنِ پیامِ assert نگه می‌دارد (پیام شکست فقط کثیف می‌شود، نه fail نادرست). nit تمیزکاری.
- خط ۱۳۴ — پارامتر `monkeypatch` بی‌مصرف: در امضای `test_without_a_listener_nothing_changes` آمده ولی بدنه استفاده نمی‌کند (به `sleeps` fixture داخلی است که monkeypatch می‌کند). nit.
- خط ۲۷۷ — re-import تابعی: `from lazarus.modules import projects, session as S` داخل `test_the_degraded_quick_message_is_one_language` در حالی که `session as S` سر-فایل (۲۷) وارد شده — سایه‌زنی بی‌ضرر ولی مرده.
### `tests/test_runner_hygiene.py`

- خطوط ۸۳–۸۴ (assert صفر در تست مثبت): `test_the_runner_builds_an_unconfirmed_proposal_only_when_asked` هیچ assertی ندارد؛ اگر روزی main() فلگ را نادیده بگیرد اما به‌جای exit مسیر دیگری برود (مثلاً warning چاپ کند و ادامه دهد — دقیقاً باگ اصل
- خطوط ۱۰۲ و ۱۱۳ (`open` بدون بستن): فایل سورس tr باز و بدون `with`/close رها می‌شود — روی CPython با refcount بسته می‌شود اما ResourceWarning می‌دهد و در پیاده‌سازی‌های دیگر نشت fd است؛ دو خط `with open(...)` ارزان بود.
- خط ۹۶ (`startswith` به‌عنوان معیار): مقایسهٔ رشته‌ای بدون normalize؛ روی macOS اگر tempdir (`/var/folders/...` symlink به `/private/var/...`) و مسیر پکیج هر دو resolve نشده باشند، مقایسه همچنان نادرست-منطقی است (هرگز start نمی‌شود) — تست جه
- خط ۱۰۵–۱۰۷ (مقادیر مرزی ناقص): رفتار `_script_ratio` فقط با سه case قفل شده؛ حالت ترکیبی (مثلاً «سلامhello» = 0.5) و_marks (U+200F که کد در ۲۰۰ پاک می‌کند) تست نشده‌اند — پاک‌سازیِ marks بی‌تست است.
### `tests/test_runtime_repair.py`

- :۲۴۹–۲۶۴ — `test_repair_gives_up_rather_than_looping` سازوکار متفاوتی را تست می‌کند از نامش. پاسخ ثابتِ خراب (`@admin_bp.route(...)` بدون تعریف) قبل از هر overwrite توسط گیت fatalِ `_undefined_decorators` رد می‌شود (executor.py:260-261)؛ `_
- :۱۳۹–۱۵۲ — `test_import_check_reports_a_missing_module_by_name` بدون `importorskip("flask")`. اگر flask نصب نباشد، `from flask import Flask` در app.py فیک (۷۸) قبل از رسیدن به import `m_admin` می‌ترکد، `detail` حاوی `m_admin` نیست و تست FAI
- :۳۰۸–۳۲۹ — نشتی sys.path در تست single-origin. قالب serve.py هنگام exec خودش `sys.path.insert(0, str(ROOT))` می‌کند (runtime.py:104-105؛ ROOT با `.resolve()`)؛ `finally` فقط یک `sys.path.remove(str(project.src))` دارد که اولین تطبیق را حذف 
- :۳۵۸–۳۶۲، ۴۳۶–۴۵۰ — پروسه‌های واقعی `sleep(120)`. اگر runner pytest بین `try` و `finally` با SIGKILE کشته شود، sleeperها تا ۱۲۰ ثانیه یتیم می‌مانند (فقط در finally کشته می‌شوند)؛ تست escalation عمداً پروسه‌ای می‌سازد که SIGTERM را نادیده می
### `tests/test_session.py`

- خط ۷۹۱–۸۰۳ — تستِ «گزارهٔ عمومی» عملاً هیچ crashی نمی‌سازد. `test_a_dead_stage_never_strands_the_conversation` فقط عضویت مجموعه را چک می‌کند و `_matches("بله", _YES)` را می‌سنجد؛ نه جدول route (session.py:۴۰۳–۴۱۱) بازرسی می‌شود و نه `handle
- خط ۴۱۳–۴۲۵ — نامِ تست از عملکردش جلوتر است. `test_only_stable_states_are_written_to_disk` فقط state پیش‌فرض (`IDLE`) را ذخیره و assert می‌کند؛ هیچ مکانیزم فیلتری در `save()` (session.py:۳۱۸–۳۲۲) وجود ندارد و state گذرایی مثل `LIVE_EDITING` 
- خط ۹۱۹–۹۳۱ — تنها تست کلیددار، ریسک race ظریف دارد. با `key="k"` هر `handle` مسیر revision → `_run_proposal` → `_launch` را می‌رود و job واقعی به `http://stub/v1/` می‌زند. اگر اتصال فوری رد شود (حالت عادی)، هر ۱۵ نوبت note را اضافه می‌کنند 
- خط ۷۰۶–۷۱۵ — حلقهٔ دوم تقریباً بی‌اثر است. `assert isinstance(state, str)` برای ثابت‌هایی که خودشان literal رشته‌اند هیچ گارد واقعی نمی‌سازد؛ به نظر می‌رسد قصد بررسیِ «این stateها کلید/جدول مربوط خود را دارند» بوده. ارزش تست فقط در مقایسهٔ 
### `tests/test_shared_tools.py`

- تست‌های ساختاری هیوریستیکِ الگو-محورند (خطوط ۶۳–۶۴ و ۷۰). جاروی سورس فقط یک رشتهٔ دقیق را ممنوع می‌کند: `"frontend/src/styles/tokens.css"` و `'order = ["bootstrap"'`. اگر repair لیست محافظت‌شده را با الگوی دیگری (مثلاً آرایهٔ چندسطری یا متغ
- تست ۴ فقط سه نام مشخص را پایش می‌کند (خطوط ۴۹–۵۴). قرض‌گرفتن private با نام جدید (مثلاً `_write_json` یا `_NEEDLES`) دیده نمی‌شود؛ این گیت مکمل linter نیست و ادعای عمومی docstring («nothing binds the private names») را فقط برای همان سه نام 
- تست ۷ هیچ assert صریحی ندارد (خطوط ۷۳–۷۵). قرارداد «idempotent» فقط از «raise ندهد» استنتاج می‌شود؛ اگر `utf8_console` روزی وضعیت را بد کند ولی کرش نکند (مثلاً encoding را بازنویسی بی‌اثر کند)، تست سبز می‌ماند.
- تست ۱ قرارداد «ساخت والد» را ضمنی قفل می‌کند (خطوط ۲۹–۳۰). مسیر `deep/nested/file.json` از قبل وجود ندارد؛ اگر پیاده‌سازی `atomic_write` والد را نسازد، تست با `FileNotFoundError` می‌میرد — این نیت مثبت است اما در docstring خود تست نام‌برده 
### `tests/test_stop_signal.py`

- خط ۷۸ و ۱۲۵ — مرز flake نظری روی CI کند: worker روی `gate.wait(timeout=5)` می‌نشیند؛ اگر بین رسیدن `len(calls)==2` (تست ۱) و ست‌شدن `stop["on"]` بیش از ۵ ثانیه فاصله بیفتد، هر دو worker برمی‌گردند، حلقهٔ submit کال سوم را می‌فرستد و assertه
- تست ۷ (۲۴۹–۲۶۹) حفرهٔ قراردادی را پنهان می‌کند: در `apply_change`، کالِ پلن (`ask_json`، proposal_engine.py:1280) قبل از اولین چک stop (src: 1326) اجرا می‌شود؛ روی استاپِ آنی، یک کال پلن واقعی خرج می‌شود ولی docstring تستِ گروه می‌گوید «the
- خط ۲۹۹ — پچ `remaining_units` به ۳ مسیرِ مرده را نمی‌آزماید: در مسیر stop واقعی (src: 755) به `remaining_units` نمی‌رسیم؛ نقش پچ فقط گارد است که اگر چک stop جا می‌خورد مسیر partial (src: 772–785) با `ERROR` می‌شد و assert وضعیت (۳۱۶–۳۱۷) مر
- پوشش‌نیافتگی‌ها: (۱) stop حین repair-round در `build_proposal` (src: 1014–1019) و حین `quick()` (کامنت ۵۸۴–۵۸۸: quick ذاتاً کامل است و «هیچ نیمه‌نوشته‌ای برای unwind ندارد» — بی‌تست)؛ (۲) مسیر mid-wave دوم `apply_change` (src: 1368–1370، حک
### `tests/test_web.py`

- :384 — glob غیربازگشتی در گیت ضد-نسخهٔ سخت‌کد. `templates.glob("*.html")` فقط سطح اول را می‌بیند؛ اگر زیرپوشه‌ای در `templates/` اضافه شود، از این گیت و گیت نمایشگری (:404) می‌گریزد — همان یافتهٔ ثبت‌شده برای `test_fonts.py:50`. اگر ساختار 
- :408 — شرط ORِ ضعیف در گیت ضد-نمایشگری. `assert "build \\" not in text or "landing page" not in text` فقط هم‌رخدادی دقیق این دو رشته را ممنوع می‌کند؛ دستور ساختگی با انگلی متفاوت (مثلاً `deploy` تنها، یا `build "shop"`) سبز می‌ماند. خطوط 40
- :609 — ارجاع رو به جلو. `test_sweep_records_no_empty_lines` در خط 609 `_finish` را صدا می‌زند در حالی که تعریفش در 620 است؛ در زمان اجرا درست است (resolve در call-time) اما خواندن ترتیبی فایل را گمراه می‌کند و اگر helper به بخش دیگری برود ب
- :610-611 — دو GET متوالی از `/api/chat-history`. اولی عمداً sweep را می‌اندازد و دور ریخته می‌شود، دومی JSON می‌خواند؛ اگر سرور sweep را در همان پاسخ ترکیب کند، تست همچنان پاس می‌شود — یعنی تست بین «sweep جدا» و «sweep درجا» تفاوت قائل نیست
### `tests/test_web_security.py`

- خط ۱۲۲–۱۲۴ (حفرهٔ عبور خلأ): در `test_active_key_never_sent_to_attacker_url` هیچ status/ok از پاسخ `_post_json` بررسی نمی‌شود؛ اگر روت `/api/test-model` حذف یا rename شود (۴۰4)، `fake_post` هرگز صدا نمی‌خورد و `seen` خالی می‌ماند — `seen.ge
- خطوط ۱۰۲–۱۰۵ (ریسک فرآیندی xfail): `strict=False` یعنی XPASS هم قرمز نمی‌کند؛ حذف مارکر به «یادآوری دستی عامل D در PR تی‌وان‌تو» گره خورده (کامنت ۹۹–۱۰۰). اگر T1.2 با متن دیگری بیاید و مارکر جا بماند، قفل برای همیشه خفته می‌ماند و هیچ سیگنا
- خط ۵۷–۶۱ (پوشش ناقصِ ادعای docstring): docstring می‌گوید «Login/setup are public but state-changing» اما تست فقط `/admin/login` را می‌زند؛ `/admin/setup` هیچ تست HTTPی در کل سوت ندارد (تنها اشارهٔ متنی همین خط ۵۸ در کل tests/). شاخهٔ setup 
- خط ۸۷–۹۱ (وابستگی پنهان به سرعت حلقه): ده POST متوالی با فرض «رفیل توکن در بازهٔ حلقه بی‌اثر است» سبز می‌ماند؛ روی CI بسیار کند `CHAT_RATE=10/60` در حلقهٔ طولانی می‌تواند توکن ۱۱ام را رفل کند و 429 نشود (flake نظری، عملاً نامحتمل). همچنین ل

---

- فایل‌های دارای یافتهٔ ثبت‌شده: 139
- فایل‌هایی که بازبینی سخت‌گیرانه‌شان «یافت نشد» برگرداند: 0
- مجموع موارد استخراج‌شده در این سند: 554
