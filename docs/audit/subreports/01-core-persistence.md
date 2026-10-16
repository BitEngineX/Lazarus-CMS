# ممیزی مستقل کد: ماندگاری هسته و مسیرهای مشترک

**دامنهٔ بررسی:** `src/lazarus/core/config.py`، `src/lazarus/core/memory.py`، `src/lazarus/engine/paths.py` و `src/lazarus/engine/lib.py`  
**تمرکز:** مهاجرت پیکربندی و اسرار، ماندگاری/اتمی‌بودن فایل، هم‌زمانی و فضای‌کاری، خطاهای API و مترهای بودجه  
**روش:** خواندن کد اجرایی و call-siteهای مرتبط، خواندن آزمون‌های فعلی، اجرای آزمون‌های متمرکز و بازتولیدهای ایزوله. هیچ فایل محصولی تغییر نکرد.

## خلاصهٔ اجرایی

| سطح | تعداد | شناسه‌ها |
|---|---:|---|
| Critical | 0 | — |
| High | 3 | CORE-PERSIST-001، CORE-PERSIST-002، CORE-PERSIST-005 |
| Medium | 3 | CORE-PERSIST-003، CORE-PERSIST-004، CORE-PERSIST-006 |
| Low | 0 | — |

مهم‌ترین خطرها عبارت‌اند از: **افشای محلی پیش‌فرضِ تاریخچهٔ گفتگو و facts**، **از‌دست‌رفتن داده/خطا در نوشتن هم‌زمان میان پردازه‌ها**، و **نقض سقف‌های وعده‌داده‌شدهٔ Fast Mode**. کنترل‌های خوبی برای هش گذرواژه، پنهان‌سازی کلید در پاسخ‌ها، rename اتمی در برابر فایل نیمه‌نوشته، و retryهای API وجود دارد؛ اما این کنترل‌ها برای مجوز فایل، چندپردازشی، اعتبارسنجی معنایی JSON و اتصال واقعی بودجه به ارسال HTTP کافی نیستند.

---

## یافته‌های تأییدشده

### CORE-PERSIST-001 — High — تاریخچه و facts با مجوز خواندنی برای سایر کاربران ساخته می‌شوند

- **محل دقیق:** `src/lazarus/core/memory.py:21-25` و `53-58`.
- **مسیر اجرا / شواهد:** سازنده، پوشهٔ `~/.lazarus/memory` را با `mkdir(..., exist_ok=True)` و بدون `mode=0o700` می‌سازد. `_atomic_write` نیز با `Path.write_text` یک temp می‌نویسد و آن را replace می‌کند، بدون `chmod(0o600)`. با umask رایج `0022`، نتیجه در بازتولید ایزوله چنین بود:

  ```text
  0755 ~/.lazarus/memory
  0644 ~/.lazarus/memory/conversations.json
  0644 ~/.lazarus/memory/facts.json
  ```

  بازتولید با `Memory().save_message('user', 'private conversation')` و `save_fact('token', 'private-fact')` انجام شد. این نتیجه مستقیماً از کد فعلی حاصل شد، نه از سندهای review قبلی.
- **اثر:** هر حساب محلی که بتواند مسیر home سرویس را traverse کند (مثلاً میزبان اشتراکی، home با مجوز باز/گروهی، backup agent، حساب عملیاتی دیگر یا محیط container با volume مشترک) می‌تواند متن گفتگوها و facts را بخواند. این داده‌ها ماهیتاً می‌توانند شامل نیازمندی مشتری، نشانی، توکن، یا اطلاعات حساس باشند. مجوز `0644` در خود فایل است؛ اتکا به مجوز یک parent directory برای محرمانگی یک کنترل پایدار یا قابل‌انتقال نیست.
- **پیش‌شرط:** وجود یک خوانندهٔ محلی با دسترسی عبور به home سرویس؛ بهره‌برداری راه‌دور به‌تنهایی از این نقص نتیجه نمی‌شود.
- **اصلاح پیشنهادی:**
  1. هنگام ساخت، `base_dir.mkdir(..., mode=0o700)` و سپس برای دایرکتوری موجود نیز `chmod(0o700)` اعمال کنید؛ خطا را لاگ/مدیریت کنید.
  2. temp را با descriptor دارای `0o600` بسازید (برای نمونه `tempfile.mkstemp` یا `os.open(..., 0o600)`)، پیش از نوشتن داده مجوز را محدود کنید و پس از replace نیز mode مقصد را تأیید کنید.
  3. در startup، فایل‌های موجود `conversations.json` و `facts.json` را به `0o600` مهاجرت کنید.
  4. آزمون regression با `stat.S_IMODE` زیر umask `022` اضافه کنید.

> **کنترل مثبت برای کالیبره‌کردن شدت:** `config.py:174-177` در انتهای save برای فایل نهایی config `chmod(0o600)` دارد؛ چنین کنترلی در `Memory` وجود ندارد.

---

### CORE-PERSIST-002 — High — نوشتن هم‌زمان میان پردازه‌ها داده را حذف می‌کند و با نام temp ثابت خطا می‌دهد

- **محل دقیق:**
  - `src/lazarus/core/memory.py:8-12`، `53-58`، `64-75` و `84-89`؛
  - `src/lazarus/core/config.py:167-173`.
- **مسیر اجرا / شواهد:** `Memory` فقط `_LOCK = threading.Lock()` در سطح **یک پردازه** دارد. دو worker مستقل وب این lock را share نمی‌کنند. هر دو مسیر read-modify-write را طی می‌کنند و هر دو از نام ثابت `conversations.json.tmp` (یا `config.json.tmp`) استفاده می‌کنند.

  بازتولید ایزوله با دو پردازه انجام شد: هر پردازه قبل از نوشتن، تاریخچهٔ قبلی را خواند؛ سپس هر دو هم‌زمان به replace رسیدند. نتیجهٔ واقعی:

  ```text
  memory-race:
  FileNotFoundError: .../conversations.json.tmp -> .../conversations.json
  history: [{"role": "user", "content": "message-1"}]

  config-race:
  FileNotFoundError: .../config.json.tmp -> .../config.json
  stored_domain: writer-2.example
  ```

  بنابراین یک پیام از دو پیام باقی ماند و نویسندهٔ دیگر exception گرفت؛ در config نیز یکی از تغییرها برنده شد و نویسندهٔ دیگر شکست خورد. حتی اگر temp name یکتا شود، چون هر دو پردازه قبل از write snapshot قدیمی را می‌خوانند، بدون قفل بین‌پردازه‌ای update گم می‌شود.

  این سناریو صرفاً نظری نیست: `web/app.py:594-596` برای هر درخواست یک `Config()` تازه می‌سازد و `web/app.py:618-621` برای ثبت هر پیام یک `Memory()` تازه می‌سازد. اجرای چند-worker WSGI یا چند نمونهٔ سرویس روی storage مشترک، شرط طبیعی این خرابی است.
- **اثر:** از‌دست‌رفتن پیام گفتگو یا facts، پاسخ 500 در مسیر ثبت پیام، از‌دست‌رفتن/بازنویسی تنظیمات و احتمال شکست عملیات مدیریت. atomic rename فقط مشاهدهٔ فایل نیمه‌نوشته را کاهش می‌دهد؛ transaction و serializationِ read-modify-write ایجاد نمی‌کند.
- **پیش‌شرط:** دست‌کم دو پردازه/instance که همان `~/.lazarus` را share می‌کنند؛ برای `Config` حتی دو thread هم به دلیل فقدان lock داخلی ممکن است هم‌زمان شوند. در یک پردازه، lock سراسری `Memory` تنها `save_message`/`save_fact` را از این race محافظت می‌کند.
- **اصلاح پیشنهادی:**
  1. temp name یکتا بسازید (`NamedTemporaryFile`/`mkstemp` در همان filesystem)، سپس `os.replace` کنید؛ temp ثابت را حذف کنید.
  2. read-modify-write را با قفل **بین‌پردازه‌ای** (`fcntl.flock` روی lock-file پایدار، با timeout و finally) محافظت کنید. قفل باید read، mutate و replace را یکجا بپوشاند؛ برای config نیز همین‌طور.
  3. برای state پرتکرار مانند گفتگو، SQLite با transaction (`BEGIN IMMEDIATE`) یا datastore مناسب، از JSON مشترک امن‌تر است.
  4. تست multiprocess با دو writer، بررسی «هر دو پیام/تغییر حاضرند» و نبود exception اضافه کنید.

> **کنترل مثبت:** rename در `memory.py:58` و `config.py:173` جلوی JSON ناقصِ ناشی از توقف در میانهٔ write را در حالت تک‌نویسنده می‌گیرد. همچنین lock ماژول `Memory` race میان threadهای **همان پردازه** را کاهش می‌دهد. این‌ها قفل بین‌پردازه‌ای یا mergeِ snapshotهای قدیمی نیستند.

---

### CORE-PERSIST-003 — Medium — فایل backup پیکربندیِ خراب می‌تواند API key و secret را با مجوز 0644 نگه دارد

- **محل دقیق:** `src/lazarus/core/config.py:71-80` و `167-177`.
- **مسیر اجرا / شواهد:** در `_load`، محتوای config ناخوانا در `config.json.broken` با `backup.write_text(...)` نوشته می‌شود و هیچ mode محدودکننده‌ای ندارد. با umask `022`، بازتولید با یک `api.key` عمداً ذخیره‌شده و سپس خراب‌کردن نحوی JSON نتیجه داد:

  ```text
  backup_mode 0o644
  backup_contains_secret True
  ```

  افزون بر آن، `save()` ابتدا temp ثابت `config.json.tmp` را با مجوز پیش‌فرض می‌نویسد (`168-172`) و فقط **بعد از** `replace` در `175` chmod می‌کند. بنابراین temp حاوی secret است؛ و اگر پردازه بین `replace` و `chmod` بمیرد، فایل نهایی نیز ممکن است mode پیش‌فرض را نگه دارد.
- **اثر:** API key، `secret_key` و password hashِ موجود در backup پایدارِ world-readable افشا می‌شوند. این مسیر برای بازیابی داده طراحی شده است، پس نگه‌داشتن محتوای secret-bearing با permission ضعیف خلاف هدف امنیتیِ config است.
- **پیش‌شرط:** config دارای secret باشد، JSON آن خراب/دستی ویرایش‌شده شود یا write ناقص رخ دهد؛ و یک خوانندهٔ محلی بتواند به دایرکتوری برسد. این مورد exploit راه‌دور مستقل نیست.
- **اصلاح پیشنهادی:** backup را با `0o600` بسازید (ترجیحاً open امن با `O_CREAT|O_EXCL`/temp امن سپس replace)، پیش از نوشتن مجوز temp را `0o600` کنید، و chmod را پیش از قرارگرفتن فایل در نام قابل‌پیش‌بینی نهایی انجام دهید. در صورت نیاز به نگه‌داری نسخه‌های خراب، آن‌ها را نیز با همان policy مجوز config نگه دارید.

> **کنترل مثبت:** فایل config عادی، در اجرای موفق `save()`، در `config.py:174-177` به `0600` محدود می‌شود؛ تست‌های فعلی نیز plaintext password را از config عادی حذف‌شده بررسی می‌کنند. نقص در artifactهای recovery/میانی است، نه در PBKDF2 یا redaction response.

---

### CORE-PERSIST-004 — Medium — JSON معتبر ولی با schema نادرست مسیرهای پیکربندی و facts را crash می‌کند

- **محل دقیق:**
  - `src/lazarus/core/config.py:71-82` و `112-152`؛
  - `src/lazarus/core/memory.py:60-62` و `91-101`.
- **مسیر اجرا / شواهد:** `_load()` فقط `JSONDecodeError` را quarantine می‌کند؛ معتبر بودن **نوع ریشه** را پیش از `_migrate()` بررسی نمی‌کند. فایل `config.json` شامل `[]` از `json.loads` عبور می‌کند، اما `_migrate()` در `self.data.get(...)` شکست می‌خورد. بازتولید واقعی:

  ```text
  Config with config.json == []
  AttributeError: 'list' object has no attribute 'get'
  ```

  در memory، `_load_facts()` فقط root dict را می‌پذیرد، اما ساختار هر value را اعتبارسنجی نمی‌کند. فایل معتبر `{"bad": "not-a-record"}` باعث می‌شود `get_all_facts()` در `v["value"]` شکست بخورد:

  ```text
  TypeError: string indices must be integers, not 'str'
  ```

- **اثر:** یک JSON دستی، migration ناقص، restore ناسازگار یا corruption معنایی می‌تواند startup `create_app()` را (که در `web/app.py:539-541` فوراً `Config()` می‌سازد) متوقف کند، یا endpoint/مصرف‌کنندهٔ facts را 500 کند. به‌جای رفتار مستندِ recovery، سرویس از کار می‌افتد.
- **پیش‌شرط:** مهاجم یا اپراتور باید بتواند فایل محلی را تغییر دهد، یا JSON از نسخه/restore ناسازگار برسد. این مسیر به‌خودی‌خود نوشتن از راه دور ایجاد نمی‌کند.
- **اصلاح پیشنهادی:**
  1. بلافاصله پس از `json.loads` در Config، `isinstance(data, dict)` را الزام کنید؛ در غیر این صورت همان مسیر quarantine و first-run/fallback کنترل‌شده را اجرا کنید.
  2. schema پیکربندی را برای `api`، `models`، `fast_mode` و انواع حساس validate/normalize کنید، نه صرفاً `setdefault` در root.
  3. در facts، فقط recordهایی با dict و key/value معتبر را قبول کنید یا کل فایل ناسازگار را secure-quarantine کنید؛ `get_fact` و `get_all_facts` نباید index ناامن انجام دهند.
  4. برای hash password، algorithm/salt/iteration نامعتبر را نیز fail-closed و بدون exception به caller مدیریت کنید.

> **کنترل مثبت:** `memory.py:49-50` و `60-62` نوع root را برای conversations/facts تا حدی بررسی می‌کنند، و `get_history()` در `79-82` entryهای نامعتبر را فیلتر می‌کند. خلأ، اعتبارسنجی کامل Config و recordهای facts است.

---

### CORE-PERSIST-005 — High — سقف زمانی کل Budget فقط telemetry/degrade است و مانع خرج بعدی نمی‌شود

- **محل دقیق:** `src/lazarus/engine/lib.py:688-714`، `808-860`.
- **مسیر اجرا / شواهد:** `StageMeter.charge()` تنها `self.max_calls` همان stage را بررسی می‌کند (`688-696`)؛ نه `budget.total_exceeded` و نه زمان کل را. `Budget.total_over()` فقط flag را در `818-824` فعال می‌کند و watchdog در `_fire_total()` فقط meterهای موجود را degraded می‌کند (`846-860`). هیچ مسیر `ask_ai()` از Budget/deadline آگاه نیست (`259-408`).

  بازتولید مستقیم:

  ```python
  budget = Budget.quick(total_seconds=0.0)
  budget.total_over()              # total_exceeded == True
  budget.meter("proposal").charge()  # مجاز شد؛ BudgetExceeded نداد
  ```

  خروجی بازتولید: `post_total_cap_charge: "allowed"`.

  افزون بر این، `StageMeter.beat()` فقط وقتی سقف stage را بررسی می‌کند که caller آن را صدا بزند. برای نمونهٔ واقعی Quick Proposal، کد در `proposal_engine.py:1146-1192` meter را `start()` و `charge()` می‌کند، اما قبل/حین `ask_json()` هیچ `beat()` یا deadline enforcement ندارد. یک HTTP call می‌تواند تا `TIMEOUT=180` در `lib.py:185` طول بکشد و watchdog آن را لغو نمی‌کند.
- **اثر:** تضمین «hard, visible limit» و `QUICK_TOTAL_SECONDS=2000` قابل اتکا نیست. پس از پایان budget، درخواست‌های جدید می‌توانند شروع شوند و درخواست درحال اجرا نیز ادامه می‌یابد؛ زمان پاسخ، مصرف quota و هزینه می‌تواند از وعده Fast Mode عبور کند، در حالی که telemetry فقط degraded بودن را نشان می‌دهد.
- **پیش‌شرط:** استفاده از `Budget.quick()` با call-siteی که پس از total cap به اجرای stage ادامه دهد، یا call طولانی/timeout رخ دهد. این حالت در شرایط کندی provider و retry محتمل‌تر است.
- **اصلاح پیشنهادی:** یک primitive اتمی `Budget.reserve_call(stage)` بسازید که زیر همان lock هم سقف stage و هم deadline کل را **پیش از ارسال** بررسی کند؛ در تجاوز، `BudgetExceeded` دهد. `ask_ai` را فقط از wrapper budget-aware فراخوانی کنید و timeout هر request را به `min(TIMEOUT, seconds_left)` محدود کنید. watchdog برای UI مفید است، اما نباید مکانیزم enforcement باشد. تست integration باید بعد از total cap تلاش برای ارسال مدل را verify کند (صفر درخواست HTTP).

> **کنترل مثبت:** counterهای StageMeter با `RLock`/lock محافظت می‌شوند و `beat()` در صورت فراخوانی واقعاً `BudgetExceeded` می‌دهد. این کافی نیست چون مسیر واقعی ارسال مدل آن check را اجبار نمی‌کند.

---

### CORE-PERSIST-006 — Medium — شمارش Budget تعداد واقعی درخواست‌های مدل و retryهای JSON/transport را ثبت یا محدود نمی‌کند

- **محل دقیق:** `src/lazarus/engine/lib.py:280-408`، `530-565` و `688-701`؛ مسیر اجرایی Quick Proposal در `src/lazarus/engine/proposal_engine.py:1159-1180`.
- **مسیر اجرا / شواهد:** `ask_json()` برای parse ناموفق تا `attempts` بار `ask_ai()` را فراخوانی می‌کند (`546-564`) و هر `ask_ai()` هم تا `MAX_RETRIES + 1` درخواست HTTP می‌فرستد (`280-335`). اما meter تنها در caller یک‌بار `charge()` می‌شود (`proposal_engine.py:1160`) و `count_retry()` صرفاً یک counter دستی است؛ به هیچ send واقعی متصل نیست.

  بازتولید، با جایگزین بی‌خطر `ask_ai` که دو پاسخ غیر-JSON داد، Quick Proposal را با یک `Budget.quick()` اجرا کرد:

  ```text
  ask_ai_calls_after_one_meter_charge: 2
  reported_meter_calls: 1
  reported_meter_retries: 0
  ```

  در production، همان دو تلاش JSON می‌تواند تا 10 درخواست HTTP شود (دو × پنج تلاش پیش‌فرض `ask_ai`)، و retry schema جداگانه در `proposal_engine.py:1171-1180` می‌تواند تلاش دیگری بیفزاید. با این حال cap proposal برابر یک است.
- **اثر:** telemetry و UI مصرف API را کمتر از واقع نشان می‌دهند و call capها جلوی درخواست‌های فیزیکی اضافی را نمی‌گیرند. در rate limit/پاسخ malformed، دقیقاً زمانی که Fast Mode باید quota و زمان را حفظ کند، هزینه و تأخیر پنهان افزایش می‌یابد.
- **پیش‌شرط:** پاسخ malformed، empty/truncated، timeout/5xx/429 یا هر وضعیتی که retry داخلی را فعال کند؛ بنابراین یک مسیر failure عادی provider است، نه صرفاً ورودی مخرب.
- **اصلاح پیشنهادی:** charge را به پایین‌ترین لایه، درست پیش از هر `Session.post` منتقل کنید یا `ask_ai` را با callback/wrapper اجباری budget-aware طراحی کنید. parse retry و transport retry باید هر کدام reservation جدا بگیرند و در telemetry دقیقاً همان تعداد physical call ثبت شود. اگر قرارداد محصول «logical call» است، نام counter، UI و اعداد specification را تغییر دهید و سقف مستقلِ physical request اضافه کنید. تست با دو پاسخ invalid JSON و با یک 5xx سپس success باید هم تعداد `Session.post` و هم refusal در cap را assert کند.

> **کنترل مثبت:** `ask_ai()` برای timeout/network/429/5xx خطا را به `AIError` تبدیل و retry محدود انجام می‌دهد؛ و `ask_json()` در انتها fail-closed است. مشکل، عدم اتصال این retryهای درست به سیستم budget است.

---

## ریسک‌های بررسی‌شده اما تأییدنشده

### RISK-UNVERIFIED-001 — global mutable workspace می‌تواند در مصرف‌کنندهٔ هم‌زمان آینده مسیر artifact را جابه‌جا کند

- **کد:** `src/lazarus/engine/paths.py:37` (`_workspace` global)، `45-53` (`set_workspace`) و `71` (`artifact`). این state بدون lock و process-global است؛ thread A می‌تواند پس از `set_workspace(A)` و پیش از `artifact(...)`، با `set_workspace(B)` از thread B روبه‌رو شود و artifact را در B resolve کند.
- **چرا فعلاً «تأییدشده» نیست:** در مسیر CMS فعلی، `modules/jobs.py:250-270` در هر پردازه یک job فعال را مجاز می‌کند، و بررسی call-siteها نشان داد Session برای proposal/blueprint/program عمدتاً path صریح پروژه را می‌دهد. همچنین پردازه‌های WSGI state global جدا دارند. بنابراین برای جریان اصلی فعلی، race را به artifact اشتباه بازتولید نکردم.
- **قید طراحی پرخطر:** خود `paths.py:66-69` می‌پذیرد که default pathها در import bind می‌شوند؛ نمونه‌های آن در `proposal_engine.py:42-45`، `blueprint_store.py:22` و `compiler_runner.py:53` هستند. هر endpoint/worker آینده که job parallel، direct engine call یا default path را اضافه کند می‌تواند isolation پروژه را بشکند.
- **پیشنهاد:** `workspace` را global نکنید؛ context/project را به‌صورت صریح به APIهای artifact منتقل کنید یا از `contextvars.ContextVar` با scope روشن استفاده کنید. تست هم‌زمانی دو workspace و assertion مقصد هر artifact را پیش از توسعهٔ parallelism اضافه کنید.

### RISK-UNVERIFIED-002 — rename بدون fsync، durability واقعی در قطع برق را تضمین نمی‌کند

- **کد:** `config.py:168-173`، `memory.py:53-58` و `lib.py:578-592`.
- **مشاهده:** rename از truncate شدن فایل جلوگیری می‌کند، اما هیچ `flush`/`os.fsync` برای فایل temp یا `fsync` برای directory بعد از replace وجود ندارد. روی crash/power loss و برخی filesystemها ممکن است آخرین write/rename پایدار نشده باشد.
- **وضعیت:** رفتار دقیق به filesystem و سیاست write-back وابسته است؛ power-failure test اجرا نشد، پس finding تأییدشده نیست.
- **پیشنهاد:** اگر durability promise محصول شامل crash/قطع برق است، `flush` + `os.fsync(fd)`، سپس `os.replace` و `fsync(directory fd)` پیاده‌سازی و با filesystem مناسب آزمون کنید.

---

## شکاف‌های آزمونِ بااهمیت

1. `tests/test_memory.py` corruption نحوی و تاریخچهٔ malformed را می‌آزماید، اما **mode دایرکتوری/فایل، backup، یا وجود secrets در فایل با mode باز** را نمی‌آزماید.
2. `tests/test_config.py` migration plaintext و backup نحوی را پوشش می‌دهد، اما permission `config.json.broken`، crash میان replace/chmod، و schema معتبر اما غیر-dict را پوشش نمی‌دهد.
3. هیچ تست multiprocess برای `Config.save` یا `Memory.save_message/save_fact` وجود ندارد؛ test thread-safety بودجه جایگزین قفل بین‌پردازه‌ای persistence نیست.
4. `tests/test_quick_mode.py` cap stage و watchdog flag را می‌آزماید، اما پس از `total_exceeded` یک `charge()`/ارسال مدل جدید امتحان نمی‌کند و `ask_json` واقعی را با retry داخلی به meter متصل نمی‌سنجد. mock فعلی اغلب خود `proposal_engine.ask_json` را جایگزین می‌کند، بنابراین retry داخلی `lib.ask_json` را دور می‌زند.
5. هیچ تست هم‌زمانی برای `paths.set_workspace` یا این invariant وجود ندارد که defaultهای import-time پس از انتخاب پروژه استفاده نشوند.

---

## کنترل‌های مثبتِ مرتبط

- گذرواژه با PBKDF2-HMAC و salt تصادفی ساخته می‌شود (`config.py:232-238`) و `public_data()` password hash، secret key، API key و کلید مدل‌های ذخیره‌شده را redaction می‌کند (`256-273`).
- Config و memory در JSON نحوی خراب، backup می‌سازند و fallback دارند (`config.py:71-82`، `memory.py:27-47`)؛ مشکل این گزارش schema معنایی و مجوز backup است.
- `ask_ai()` برای کلید غایب fail-closed است، 4xx غیرقابل retry را خطا می‌کند و text خطا را پاسخ عادی مدل تلقی نمی‌کند (`lib.py:273-278` و `361-363`). Session HTTP نیز per-thread است (`237-242`).
- مسیر وب پیش از فرستادن API key برای endpointهای test/fetch مقصد را با `_key_destination_error` بررسی می‌کند؛ این کنترل جدا از کاستی‌های persistence/budget است.

## بررسی‌های اجراشده

- `py_compile` روی کپی چهار فایل هدف: **موفق**.
- آزمون متمرکز اول: `52 passed` — `test_config.py`, `test_memory.py`, `test_ask_ai.py`, `test_artifacts.py`, `test_quick_mode.py`.
- آزمون متمرکز دوم: `38 passed` — `test_migration.py`, `test_retry_visibility.py`, `test_budget_gates.py`, `test_blueprint_quick.py`.
- بازتولیدهای ایزوله: permission memory، permission backup config، race دوپردازه برای Memory و Config، JSON معتبر با schema نادرست، و enforcement/accounting بودجه. خروجی‌های کلیدی در متن هر finding ثبت شده‌اند.

