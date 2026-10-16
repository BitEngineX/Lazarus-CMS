# تحلیل عمیق Lazarus CMS نسخه 5.10.3

> تاریخ تحلیل: ۱۹ سپتامبر ۲۰۲۶  
> دامنه: بررسی سورس `src/lazarus`، تست‌های `tests`، قالب‌ها، تنظیمات بسته و مستندات پروژه.

## خلاصهٔ اجرایی

Lazarus یک CMS مولد مبتنی بر مدل زبانی است که ورودی آزاد کاربر را به‌صورت یک کامپایلر چندمرحله‌ای پردازش می‌کند:

```text
Chat input
  → intake / conversation state
  → binding brief + proposal
  → blueprint (design model)
  → compiler / ISA program
  → assembler prompts
  → executor + generated files
  → toolchain / tests / repair
  → publish و output origin مستقل
```

ویژگی مهم معماری این است که بخش‌های تصمیم‌گیری و برنامه‌ریزی تا حد زیادی deterministic و قابل تست آفلاین هستند؛ فراخوانی مدل عمدتاً در تولید proposal، واحدهای blueprint و تولید فایل مصرف می‌شود. در مقابل، محصول هنوز به فایل‌های JSON محلی، یک process وب، threadهای پس‌زمینه و قراردادهای ضمنی بین engine و modules وابسته است؛ بنابراین برای چندکاربره‌شدن، استقرار جدی و buildهای طولانی باید به سمت persistence تراکنشی، صف کار واقعی، sandbox اجرای خروجی و مشاهده‌پذیری ساختاریافته حرکت کند.

نکتهٔ مهم دربارهٔ نام لایه‌ها: در کد موجود `session`، `executor`، `repair`، `jobs`، `projects`، `toolchain` و `runtime` در `modules` هستند، نه `core`. همچنین فایل مستقلی با نام `core/migration.py` یا `core/cleanup.py` وجود ندارد؛ migration در `core/config.py` و cleanup/repair عمدتاً در `modules/repair.py`، `toolchain.py` و helperهای atomic/backup پیاده شده است.

---

## ۱. نمای کلی معماری

### ۱.۱ ساختار پوشه‌ها

```text
lazarus/
├── pyproject.toml
├── README.md
├── docs/
├── prompts/
├── tests/
├── src/lazarus/
│   ├── __init__.py                 # نسخه 5.10.3
│   ├── __main__.py                 # CLI و راه‌اندازی دو Flask app
│   ├── skills.md                   # دستورالعمل/مهارت‌های مدل
│   ├── core/
│   │   ├── config.py               # تنظیمات، credential، migration
│   │   └── memory.py               # حافظهٔ گفتگو و factها
│   ├── engine/
│   │   ├── intake.py               # screening و IntakeSession
│   │   ├── proposal_engine.py      # brief، proposal، gate، audit، repair
│   │   ├── blueprint_engine.py     # facade برای blueprint stages
│   │   ├── blueprint_store.py      # checkpoint، budget، unit storage
│   │   ├── blueprint_units.py      # اجرای واحدها و quota
│   │   ├── blueprint_stages.py     # ۹ مرحلهٔ تولید blueprint
│   │   ├── blueprint_validate.py   # validation و repair blueprint
│   │   ├── blueprint_runner.py     # runner تعاملی/CLI
│   │   ├── compiler_engine.py      # blueprint → instruction program
│   │   ├── compiler_runner.py      # runner کامپایلر
│   │   ├── isa.py                  # حافظه، opcodeها، قرارداد validation
│   │   ├── assembler.py             # instruction → prompt
│   │   ├── editor.py               # نوشتن/ویرایش محدودشدهٔ فایل
│   │   ├── lib.py                  # AI client، JSON، atomic write، stats
│   │   ├── paths.py                # workspace/template/artifact paths
│   │   ├── profiles/               # پروفایل Flask + React + SQLite
│   │   └── json/                   # blank templates
│   ├── modules/
│   │   ├── session.py              # state machine گفتگو و orchestration
│   │   ├── jobs.py                 # registry/thread/background job
│   │   ├── projects.py             # workspace پروژه و active pointer
│   │   ├── executor.py             # اجرای ISA و تولید فایل
│   │   ├── repair.py               # repair بر اساس traceback/toolchain
│   │   ├── toolchain.py             # venv، pip، npm، test، publish
│   │   └── runtime.py              # subprocess/runtime checks
│   └── web/
│       ├── app.py                  # Flask admin و output app
│       ├── templates/               # HTML/Jinja
│       └── static/fonts/            # assetهای محلی
```

### ۱.۲ وابستگی‌ها

وابستگی runtime عمداً کم است:

- `Flask >= 3.0`: وب، session cookie، routing و template rendering.
- `requests >= 2.31`: ارتباط با API مدل و fetch مدل‌ها.
- Python استاندارد: `sqlite3` در خروجی/پروفایل، `ast` برای parse و import checks، `threading`، `concurrent.futures`، `hashlib.pbkdf2_hmac`، `json` و `pathlib`.
- dev: `pytest` و `tomli` برای Python 3.10.

عدم استفاده از ORM/queue/cache خارجی باعث نصب ساده و اجرای آفلاین می‌شود، اما lockها و JSON fileها را به مرز مقیاس‌پذیری سیستم تبدیل می‌کند.

### ۱.۳ الگوهای طراحی

1. **Compiler pipeline / staged compiler**: proposal، blueprint، symbol table، selection، dependency graph، scheduling، split، emit.
2. **Facade**: `blueprint_engine.py` facade نمادهای ماژول‌های store/units/stages/validate را نگه می‌دارد تا importهای قدیمی نشکنند.
3. **State machine**: `modules.session.Session` حالت‌های `idle → proposal_review → blueprint_review → program_review → built → live` و `archived` را مدیریت می‌کند.
4. **Command/ISA**: هر instruction دارای opcode، address، reads، writes، dependency، prompt plan، test و status است.
5. **Dependency graph + topological scheduling**: compiler از reads/writes یال‌ها را مشتق می‌کند؛ ترتیب بر اساس section و label deterministic است.
6. **Template method / profile strategy**: پروفایل `flask_react_sqlite` مسیر فایل‌ها، mapping type و bootstrap را تعریف می‌کند.
7. **Repository-like file persistence**: `projects` و `Memory` JSON را با temp + replace ذخیره می‌کنند.
8. **Adapter/injection برای تست**: مدل AI، editor، project، job registry و config در تست‌ها قابل جایگزینی‌اند.
9. **Circuit/budget gates**: سقف API calls، repair rounds، attempts و clarification از حلقهٔ بی‌انتها جلوگیری می‌کند.

---

## ۲. لایهٔ core

### ۲.۱ `core/config.py`

`Config` تنظیمات را در `~/.lazarus/config.json` نگه می‌دارد و شامل username، `password_hash`، `secret_key`، API فعال، مدل‌های ذخیره‌شده، domain، proxy policy و `build_depth` است.

نقاط قوت:

- password plaintext در نسخهٔ قدیمی migrate و سپس حذف می‌شود.
- PBKDF2-HMAC-SHA256 با ۲۰۰٬۰۰۰ iteration، salt تصادفی ۱۶ بایتی و `compare_digest`.
- برای username اشتباه هم یک PBKDF2 dummy اجرا می‌شود تا timing enumeration سخت‌تر شود.
- `secret_key` تصادفی است و در package hardcode نشده.
- نوشتن با temp file و `replace` و تلاش برای `chmod 0600` انجام می‌شود.
- config خراب به `.json.broken` منتقل/حفظ می‌شود و کاربر بی‌دلیل lock نمی‌شود.
- `public_data()` کلید API، password hash، secret key و کلید مدل‌های ذخیره‌شده را redact می‌کند.

ریسک‌ها و بهبودها:

- JSON file database برای چند process یا چند worker atomic read-modify-write واقعی فراهم نمی‌کند؛ `replace` از truncate جلوگیری می‌کند، ولی lost update هنوز ممکن است.
- کلیدهای API در config محلی plaintext هستند؛ برای استقرار حساس باید OS keyring، secret manager یا حداقل encryption-at-rest استفاده شود.
- `chmod` در ویندوز/برخی filesystemها تضمین امنیتی نیست.
- validation کامل برای شکل API URL، طول username/password و schema config بهتر است یک‌جا و typed انجام شود.

### ۲.۲ session

فایل `core/session.py` وجود ندارد. Session واقعی در `modules/session.py` است و دو مفهوم دارد:

- **Flask session**: وضعیت login و user در cookie امضاشدهٔ سرور-مبنا.
- **Lazarus conversation session**: `session.json` در workspace پروژه، شامل state، language، description، notes، counters و timestamp.

`Session.handle()` تنها entry point گردش گفتگو است. پیش از mutation، job فعال بررسی می‌شود؛ هنگام job، کاربر نمی‌تواند با request دوم همان پروژه را تغییر دهد. `_settle()` ابتدا state تازه را از دیسک re-read می‌کند تا نسخهٔ stale روی progress مرحله overwrite نشود.

### ۲.۳ gates

فایل مستقلی با نام `core/gates.py` وجود ندارد. گیت‌ها در چند نقطه پخش‌اند:

- intake: تشخیص پروژه/گپ/فیلر/خروج و سقف clarification.
- proposal: `gate_answer` و `run_gates` برای empty، کوتاهی، placeholder، سؤال، indecision، language و contradiction.
- blueprint: validationهای deterministic برای references، class، method، table، endpoint، foreign key و use case.
- ISA: `validate_instruction`، `check_protection`، `check_order` و `validate_program`.
- executor: parse فایل، assertionها، undefined decorator/module-level name، local import/module/name graph و checkpoint.
- toolchain/runtime: import smoke test، نصب، test و frontend build.

این توزیع از نظر domain منطقی است، اما contract مشترک و error taxonomy متمرکز می‌تواند خوانایی و گزارش‌گیری را بهتر کند.

### ۲.۴ intake

`engine/intake.py` اولین سد هزینه و کیفیت است:

- تشخیص محلی و رایگان برای greeting، about، smalltalk، filler، nonsense، quit، force و signal.
- تشخیص زبان coarse برای Persian/Arabic/English.
- readiness score ترکیبی از طول، project signal، detail signal و intent verb.
- `IntakeSession` متن مفید را accumulate می‌کند، repetition و useless streak را می‌شمارد، clarification را به دو دور محدود می‌کند و بعد با assumption build می‌کند.
- فقط برای پیام مبهم و تا قبل از patience limit مدل triage صدا زده می‌شود.

ضعف اصلی، ماهیت heuristic vocabulary است: واژه‌نامهٔ گسترده است ولی زبان طبیعی، typo و زبان‌های دیگر را کامل پوشش نمی‌دهد. امتیازدهی نیز معیار business readiness است نه تضمین کیفیت requirement.

### ۲.۵ memory

`core/memory.py` دو فایل `conversations.json` و `facts.json` دارد. پیام‌ها به ۱۰۰ مورد و history خواندنی به limit پیش‌فرض ۲۰ محدود می‌شود. factها key/value هستند. lock در سطح module است چون هر request ممکن است instance تازه بسازد؛ این درون یک process خوب است.

محدودیت‌ها:

- lock بین processها کار نمی‌کند.
- تاریخچهٔ مشترک به‌صورت global در home نگه‌داری می‌شود و جداسازی کاربر/پروژه ندارد.
- پاک‌سازی TTL، privacy deletion و encryption دیده نمی‌شود.
- repair در JSONهای خراب backup می‌گیرد، اما memory یک event store قابل audit نیست.

### ۲.۶ cleanup و migration

- migration فعلی در `Config._migrate()` است: password قدیمی، setup_hash، secret key و defaultهای جدید.
- cleanup مستقل وجود ندارد؛ پاک‌سازی به bounded listها، `.broken` backup، `Registry._prune()`، bounded token bucket، `Editor` و publish manifest واگذار شده است.
- repair جای cleanup معنایی را می‌گیرد: فایل خراب را با traceback اصلاح می‌کند، repair state را persist می‌کند، سقف ۳ round و ۱۵ call دارد.

پیشنهاد: migration versioned و declarative با `schema_version`، و cleanup service مستقل برای project retention، conversation retention، orphan temp files، `.broken` files و repair state.

---

## ۳. لایهٔ engine

### ۳.۱ proposal engine / runner

`proposal_engine` پنج مرحله دارد:

1. **BRIEF**: یک فراخوانی متن کاربر را به تصمیم‌های binding تبدیل می‌کند.
2. **FILL**: بخش‌های proposal با همان brief و موازی پر می‌شوند.
3. **GATE**: بررسی deterministic و رایگان.
4. **AUDIT**: cross-check محلی + audit مدل روی ۱۴ پاسخ تصمیم‌ساز؛ اگر مدل parse نشود status `partial` است، نه green.
5. **REPAIR**: فقط پاسخ‌های flag‌شده با context و دلیل بازتولید می‌شوند.

`_bind_stack_to_profile` stack اعلامی را به profile واقعی Flask + React + SQLite می‌بندد و تغییر را در assumptions ثبت می‌کند؛ این برای جلوگیری از proposal دروغین بسیار مهم است.

`proposal_runner.py` پوستهٔ CLI است: memory، جمع‌آوری شرح، review، confirm، تغییر، blueprint و نمایش stats را orchestrate می‌کند. منطق اصلی در engine باقی مانده و runner نسبتاً thin است.

### ۳.۲ blueprint engine

`blueprint_engine.py` facade روی ماژول‌های تفکیک‌شده است:

- `blueprint_store`: blank/load/save، unit inventory، budget و checkpoint.
- `blueprint_units`: اجرای واحدهای batched و سقف quota.
- `blueprint_stages`: context، architecture، inventory، class detail، methods، tables، UI، API و use cases.
- `blueprint_validate`: هفت خانوادهٔ check و repair هدفمند.

هر stage نتیجه را checkpoint می‌کند؛ build قابل resume است و failed units جدا می‌مانند. موازی‌سازی در بخش‌های مستقل وجود دارد، ولی به‌دلیل state فایل‌محور و API budget باید carefully controlled باشد.

### ۳.۳ ISA

`isa.py` ماشین انتزاعی را تعریف می‌کند:

- segmentها: `rom`، `const`، `ram`، `fs`.
- `rom` فقط خواندنی؛ `const:profile` preload؛ `const:tokens` و `const:ui_contract` owner مشخص دارند.
- opcodeها شامل bootstrap، data، backend، frontend، admin، release، `EXTEND`، `VERIFY` و `CHECKPOINT` هستند.
- instruction باید address، op، label، section، operands، reads/writes، dependencies، prompt plan، test، est_tokens و status داشته باشد.
- آدرس‌ها traversal `..` را رد می‌کنند و `fs` باید project-relative باشد.
- protection جلوی duplicate write، نوشتن const توسط owner اشتباه، EXTEND اشتباه و UI بدون خواندن contract را می‌گیرد.

این یک طراحی قوی برای traceability و deterministic build است. ریسک آن پیچیدگی زیاد contract و وابستگی به invariantهایی است که هر تغییر compiler باید حفظ کند.

### ۳.۴ compiler engine

`compiler_engine.compile_blueprint()` تقریباً یک compiler واقعی است:

1. validate blueprint
2. ساخت symbol table و JSON pointer
3. انتخاب opcode بر اساس stereotype/profile
4. مشتق‌کردن dependency graph از reads/writes
5. cycle handling با SCC/Tarjan و ثبت cycle
6. deterministic topological schedule
7. split instructionهای پرحجم به EMIT/EXTEND
8. assign address و validate نهایی
9. تولید stats، gaps، synthesized و notes

compiler می‌تواند admin coverage را synthesize کند و برای entity قابل‌نوشتن CRUD admin بسازد. همچنین token و UI contract را زود freeze می‌کند. خطر اصلی این است که تعداد زیادی rule در یک فایل بزرگ متمرکز شده و refactor باید با facade/re-export و byte-level behavior انجام شود.

### ۳.۵ assembler

`assembler.py` هر instruction را به `Prompt(system, user)` تبدیل می‌کند. آدرس‌ها از blueprint ROM با symbol table resolve می‌شوند؛ artifacts تولیدشده جای declaration را می‌گیرند. type mapping Python/JS، signature، relationships، contracts، rules و forbidden behavior در prompt قرار می‌گیرند.

مزیت مهم: prompt قابل مشاهده، offline و deterministic است. ضعف: prompt size، serialization متن و وابستگی به کیفیت مدل همچنان می‌تواند خروجی را ناقص کند؛ به همین دلیل executor parse/retry لازم است.

### ۳.۶ runnerها و vocabulary

`blueprint_runner.py` و `compiler_runner.py` خروجی CLI، resume، budget و گزارش را فراهم می‌کنند. `gates_vocabulary.py` YES/NO/BACK/FILLER و canned vocabulary را بین intake، session و proposal_runner مشترک می‌کند؛ این از واگرایی واژه‌ها و خطای «بله» در stateهای مختلف جلوگیری می‌کند.

---

## ۴. لایهٔ وب

### ۴.۱ Flask app و routing

`web/app.py` دو app منطقی دارد:

1. **Admin app**: login/setup، dashboard، chat، settings و API.
2. **Output app**: فقط فایل‌های تولیدشده را روی port جداگانه در بازهٔ 5200–5299 می‌دهد.

مسیرهای اصلی:

- عمومی: `/`، `/user`، `/admin/login`، `/admin/setup`.
- admin pages: `/admin`، `/admin/chat`، `/admin/settings`، `/admin/settings/api`.
- API: `/api/chat`، `/api/stop`، `/api/build/<job_id>`، `/api/chat-history`، `/api/stats`، `/api/models-list`، `/api/fetch-models`، `/api/test-model`، `/api/save-api`، `/api/add-model`، `/api/remove-model`، `/api/save-password`، `/api/save-username`، `/api/save-depth`.
- خروجی: `/preview/<path:filename>` روی output origin و redirect سازگار روی admin origin.

`__main__.py` ابتدا config را load/save می‌کند، output app را در thread daemon راه می‌اندازد و سپس admin app را اجرا می‌کند.

### ۴.۲ قالب‌ها و static

قالب‌ها شامل `base.html`، `index.html`، `login.html`، `setup.html`، `admin.html`، `chat.html`، `settings.html`، `api_settings.html` و `error.html` هستند. base، meta CSRF، font محلی، navigation، inline CSS و fetch wrapper را inject می‌کند. asset استاتیک فعلاً عمدتاً fontهای self-hosted است و بسیاری از style/scriptها inline هستند.

نقاط قوت:

- UI progress job را از API poll می‌کند.
- session state را با stage bar نشان می‌دهد.
- خروجی generated site از admin جدا است.
- Jinja escaping پیش‌فرض از injection ساده در متن‌ها کمک می‌گیرد.

نقاط ضعف:

- templateها بسیار بزرگ و inline هستند؛ componentization و CSP سخت‌تر می‌شود.
- `script-src 'unsafe-inline'` و `style-src 'unsafe-inline'` در output CSP سطح دفاع را کاهش می‌دهد.
- output app با Flask development server و thread daemon اجرا می‌شود؛ برای production مناسب نیست.
- `/user` عملاً همان landing/admin listing است و model واقعی authorization برای چند کاربر ندارد.

---

## ۵. پایپ‌لاین ساخت پروژه

### مرحلهٔ A: intake

کاربر پیام می‌دهد. در `api_chat`، limiter و login بررسی می‌شود، سپس `Session.handle()` در state فعلی route می‌شود. در `idle`، intake پیام را local screen می‌کند؛ greeting با canned response تمام می‌شود و API model مصرف نمی‌کند. پیام substantive وارد `_begin` می‌شود.

### مرحلهٔ B: proposal

`_begin` پروژه را با `projects.get()` و slug پایدار می‌سازد، pointer جاری را set می‌کند و background job را launch می‌کند. job:

1. config مدل را فعال می‌کند.
2. `build_proposal` را اجرا می‌کند.
3. brief را می‌سازد.
4. sectionها را موازی fill می‌کند.
5. local gates، audit و repair را اجرا می‌کند.
6. `proposal.json` و `proposal.md` را atomic ذخیره می‌کند.
7. state را `proposal_review` می‌کند.

کاربر confirm یا change می‌کند. change ابتدا brief را update و سپس affected answers و knock-onها را بازنویسی می‌کند؛ proposal تأییدشده به‌خاطر change دوباره `confirmed=False` می‌شود.

### مرحلهٔ C: blueprint

پس از confirm، `build_blueprint` از proposal context، architecture، inventory، classes، methods، tables، UI، API و use cases را می‌سازد. واحدها checkpoint می‌شوند و quota/attempts کنترل می‌شود. اگر بخشی ناقص یا stuck باشد Session به review مناسب برمی‌گردد و پیام صادقانه می‌دهد؛ resume یا retry failed units ممکن است.

### مرحلهٔ D: compiler

`compiler_engine` بدون API، blueprint را به `program.json` تبدیل می‌کند. در `quick` عمق محدودتر و در `standard` برنامهٔ کامل‌تر تولید می‌شود. state به `program_review` می‌رود.

### مرحلهٔ E: executor

برای هر instruction:

```text
assemble prompt
→ ask model
→ extract fenced/plain code
→ parse Python/JSON
→ static assertions
→ retry with correction
→ Editor create/overwrite/extend
→ artifacts memory
→ save program status
```

`CHECKPOINT` API call ندارد و section را بررسی می‌کند. اگر فایل‌های گمشده، importهای local ناموجود، imported name ناموجود یا module-level undefined name کشف شود، build متوقف می‌شود. status هر instruction در `program.json` ذخیره می‌شود؛ resume فقط pending/failed لازم را اجرا می‌کند.

### مرحلهٔ F: toolchain و publish

`toolchain.build()` محیط مجازی backend، dependency install، import/test، frontend build و repair را اجرا می‌کند. `repair.py` از traceback/Vite error فایل مقصر را تعیین، با سقف round/call بازنویسی و دوباره check می‌کند. در پایان `publish` فقط خروجی frontend مجاز را با manifest در `config.output_dir` می‌نویسد. state `LIVE` و URL output ثبت می‌شود.

نکته: build `quick` عمداً با مسیر سریع/پروفایل موجود هم‌راستاست؛ این تصمیم باید در UI و مستندات کاملاً شفاف بماند تا کاربر quick را با سایت کامل اشتباه نگیرد.

---

## ۶. سیستم کیفیت و gates

### proposal gates

- empty/minimum length
- placeholder و پاسخ غیرواقعی
- answer ending in question
- indecision برای decision IDs
- زبان/جهت متن
- contradiction پرداخت، account و stack
- local deterministic cross-check برای datastore
- model audit محدود و fail-closed

### blueprint gates

`blueprint_validate` reference resolution، duplicateها، class/method contract، endpoint handler، table/foreign key، UI/API relation، use-case executable mapping و placeholder را بررسی می‌کند. repair فقط unitهای دارای issue را هدف می‌گیرد.

### ISA gates

ISA single-instruction و whole-program را جدا می‌کند. `check_protection` حافظه/فایل/const/UI tokens را کنترل می‌کند و `check_order` dependency order را می‌سنجد. این جداسازی، خطای semantic را قبل از API و disk write متوقف می‌کند.

### executor/toolchain gates

- parser واقعی برای Python و JSON
- static substring assertions به‌عنوان soft failure
- retry با correction prompt
- local import graph و name graph
- section checkpoint
- import smoke test
- package/dependency install
- test suite و frontend build
- repair بر اساس خطای واقعی
- publish manifest

### مدیریت خطا

خطاهای AI با `AIError`، compile با `CompileError`، اجرا با `ExecutionError` و job failure با traceback در job log نگه‌داری می‌شوند. وب `_friendly_error` پیام bounded و بدون path/prompt/traceback به کاربر می‌دهد؛ handler 500 نیز جزئیات را log و پاسخ عمومی می‌دهد.

ضعف باقی‌مانده: assertionهای substring ذاتاً false positive/negative دارند؛ import checker static است و sandbox runtime کامل نیست؛ خطای provider، timeout، quota و semantic bad output باید به error codes ساختاریافته تبدیل شوند نه فقط متن کوتاه.

---

## ۷. مدیریت state و session

### state پایدار

در هر project:

```text
~/.lazarus/projects/<slug>/
├── project.json
├── session.json
├── engine/
│   ├── proposal.json
│   ├── proposal.md
│   ├── blueprint.json
│   └── program.json
└── src/
```

`projects.set_current()` pointer `.current` را atomic عوض می‌کند. `Project.activate()` workspace engine را به `paths` معرفی می‌کند. proposal/blueprint/program و session جدا هستند تا stageها و resume یکدیگر را overwrite نکنند.

### state گذار

- `idle`: intake و پیام‌های محلی
- `proposal_review`: تأیید یا تغییر proposal
- `blueprint_review`: تأیید یا بازگشت به proposal
- `program_review`: تأیید اجرای برنامه
- `built`: فایل ساخته شده و منتظر install
- `live`: publish انجام شده
- `archived`: کاربر install را رد کرده

stable stateها روی دیسک persist می‌شوند؛ state موقتی `proposing/building` به‌عنوان حقیقت durable ذخیره نمی‌شود و job registry مسئول running بودن است. این از session wedged پس از crash جلوگیری می‌کند، اما پس از restart باید از artifactها resume hint ساخته شود.

### job state

`jobs.Registry` یک job فعال در هر process اجازه می‌دهد، jobها daemon thread هستند، log محدود ۵۰۰ خط، finished job تا ۸ مورد و stop با `threading.Event` است. stop kill اجباری نیست؛ worker در safe point بین instruction/stage آن را می‌بیند.

ریسک‌های state:

- registry در memory است و restart job را از بین می‌برد؛ artifact state باقی می‌ماند ولی execution metadata کامل نیست.
- یک process و file lock برای multi-worker کافی نیست.
- pointer جاری global per home است، نه per browser/user.
- output directory shared است و authorization/ownership چند کاربره ندارد.

---

## ۸. امنیت

### CSRF

`before_request` برای همهٔ POSTهای public login/setup و POSTهای sessionدار token را از session می‌خواند و با `hmac.compare_digest` با hidden form، JSON field یا `X-CSRF-Token` مقایسه می‌کند. base.html fetch wrapper تمام requestهای non-GET را headerگذاری می‌کند. login/setup نیز عمداً CSRF دارند.

### session management و cookie

- `SESSION_COOKIE_HTTPONLY=True`
- `SESSION_COOKIE_SAMESITE='Lax'`
- session secret تصادفی از config
- logout فقط POST و CSRF
- login failed attempts در `guard.json` persist می‌شود
- wrong username timing equalization دارد

بهبود ضروری: `SESSION_COOKIE_SECURE` باید در TLS/production شرطی و trust proxy policy مستند باشد؛ session rotation پس از login و absolute/idle timeout نیز اضافه شود. در حال حاضر Flask cookie امضاشده است و revocation server-side/central session store ندارد.

### rate limiting

- login: حداکثر ۸ تلاش در ۳۰۰ ثانیه به‌ازای client identity، persist روی disk.
- chat: token bucket با burst=10 و rate=10/minute به‌ازای IP.
- bucketها و recent set bounded هستند.

در چند worker یا چند instance این rate limit‌ها مستقل می‌شوند؛ برای production Redis/DB-backed limiter لازم است. trust proxy فقط وقتی config فعال است، X-Forwarded-For را می‌پذیرد؛ فعال‌کردنش پشت proxy باید همراه allowlist proxy و TLS باشد.

### path traversal و output isolation

`_safe_output_path` extension را به allowlist محدود، path را resolve و containment در output dir را بررسی می‌کند و فقط file موجود را می‌دهد. `..`، absolute path و extensionهای ناشناخته رد می‌شوند. output app session/API/secret ندارد و روی origin/port جداست. HTML با CSP شامل `connect-src 'none'`، `form-action 'none'`، `object-src 'none'`، `frame-ancestors 'none'` و nosniff سرو می‌شود؛ SVG به‌صورت attachment برمی‌گردد.

نکات مثبت مهم:

- generated page نمی‌تواند از same-origin به admin API و CSRF دسترسی بگیرد.
- API key قبل از ارسال به provider با scheme/host/allowlist بررسی می‌شود؛ remote HTTP رد، HTTPS یا loopback مجاز.
- public responseها secret و traceback را leak نمی‌کنند.

ریسک‌های باقی‌مانده:

- `unsafe-inline` در CSP باعث کاهش دفاع XSS می‌شود؛ nonce/hash بهتر است.
- خروجی model-written را باید sanitizer/content policy دقیق‌تر و sandbox/iframe جداگانه نیز در نظر بگیرد.
- اجرای dependency install و generated code روی host اصلی خطر supply-chain/RCE دارد؛ subprocess isolation فعلی sandbox امنیتی کامل نیست.
- config API key در دیسک plaintext باقی می‌ماند.

---

## ۹. نقاط قوت و ضعف

### نقاط قوت

1. معماری pipeline روشن و قابل trace از پیام تا فایل.
2. جداسازی تصمیم، blueprint، compilation و execution؛ compiler/assembler بدون API قابل تست‌اند.
3. deterministic program و atomic checkpoints، مناسب diff و resume.
4. intake محلی از هزینهٔ مدل برای greeting/spam جلوگیری می‌کند.
5. proposal brief binding و audit fail-closed از تناقض‌های چندبخشی کم می‌کند.
6. ISA با reads/writes dependency و protection rules یک قرارداد نسبتاً محکم می‌سازد.
7. executor خروجی مدل را parse، extract، retry و import-check می‌کند؛ صرفاً فایل خام روی دیسک نمی‌ریزد.
8. repair بر اساس traceback واقعی، با سقف call/round و repair state.
9. پروژهٔ تولیدشده از profile مشخص و admin CRUD coverage استفاده می‌کند.
10. CSRF، cookie hardening، rate limit، secret redaction، path traversal check و output-origin isolation نسبت به یک prototype بسیار قوی‌اند.
11. تست‌های آفلاین واقعی stub مدل را به assembler/executor وصل می‌کنند و کل build را بدون key پوشش می‌دهند.

### ضعف‌ها و ریسک‌ها

1. persistence JSON و lock درون-process برای multi-user/multi-worker مناسب نیست.
2. background job thread پس از restart durable نیست و queue/retry distributed وجود ندارد.
3. اجرای generated code، `pip`/`npm` و server output روی host ریسک امنیت supply-chain دارد.
4. domain logic، web route، file state و model orchestration در برخی moduleها coupling بالایی دارند.
5. `compiler_engine.py` و `session.py` بزرگ و پرمسئولیت‌اند؛ تغییرشان regression-prone است.
6. بسیاری از کیفیت‌ها heuristic/substring هستند و semantic validation کامل نیست.
7. UI/templateها حجیم و inline هستند و CSP سخت‌گیرانه را دشوار می‌کنند.
8. یک profile اصلی وجود دارد؛ abstraction پروفایل هنوز برای چند stack به اندازهٔ کافی battle-tested نیست.
9. global current project و global memory با tenancy واقعی سازگار نیست.
10. output publishing و URL lifecycle، collision، cleanup و retention روشن و مستقل نیست.
11. API key در config محلی plaintext و مدل‌های saved نیز plaintext نگه‌داری می‌شوند.
12. observability بیشتر log/text است؛ metrics برای latency، token cost، failure class و per-stage quality باید ساختاریافته باشد.

---

## ۱۰. نقشهٔ راه بهبود پیشنهادی

### فاز ۰ — تثبیت و baseline

- اجرای CI روی Python 3.10 و نسخه‌های پشتیبانی‌شده، type checking و lint.
- نگه‌داشتن self-test engine در مسیر CI و ثبت تعداد تست به‌عنوان metric.
- تعریف error codes مشترک برای intake/proposal/blueprint/compiler/executor/toolchain.
- اضافه‌کردن architecture decision record برای state، path ownership و trust boundary.

### فاز ۱ — persistence و tenancy

- مهاجرت config/memory/session/project metadata به SQLite با transaction و optimistic locking؛ در deployment بزرگ PostgreSQL.
- اضافه‌کردن `user_id`، project ownership، access control و current project per user/session.
- versioned migrations با `schema_version` و migration history؛ migration فعلی config را به این چارچوب منتقل کنید.
- retention/cleanup service برای memory، پروژه‌های قدیمی، temp، `.broken` و repair state.

### فاز ۲ — job architecture

- جایگزینی thread registry با queue durable (مثلاً DB-backed ابتدا، سپس worker/queue مستقل).
- job status، cancellation، heartbeat، retry policy و idempotency key را persist کنید.
- artifact writes را با lock per project و version/checksum انجام دهید.
- stage eventها را به event log/structured telemetry تبدیل کنید تا polling صرفاً projection باشد.

### فاز ۳ — امنیت اجرای خروجی

- اجرای generated code داخل container/VM با filesystem محدود، network deny-by-default، CPU/memory/time quota و non-root user.
- dependency allowlist/lockfile، hash verification و offline package cache.
- output را در origin/host یا sandbox مستقل نگه دارید و CSP را با nonce/hash جایگزین `unsafe-inline` کنید.
- API key را از JSON plaintext به OS keyring/secret manager منتقل و هنگام تغییر key rotation انجام دهید.
- `SESSION_COOKIE_SECURE`، proxy allowlist، TLS و timeoutهای session را مستند و enforce کنید.

### فاز ۴ — کیفیت معنایی و compiler modularity

- برای proposal/blueprint schemaهای typed و JSON Schema اضافه کنید.
- assertion substring را با AST/import analysis، contract tests، generated project smoke tests و runtime checks ترکیب کنید.
- `compiler_engine` را به modules مستقل symbol/selection/graph/schedule/split/validation تقسیم و facade فعلی را نگه دارید.
- blueprint validation را به rule registry تبدیل کنید تا rule جدید بدون رشد monolith اضافه شود.
- provenance هر generated file را ثبت کنید: instruction address، prompt hash، model، attempt، checksum و repair lineage.

### فاز ۵ — وب و تجربهٔ کاربری

- templateهای بزرگ را به assetهای versioned و JS moduleهای کوچک تقسیم کنید.
- API contract را OpenAPI یا schema مشترک کنید.
- به‌جای polling دائم، SSE/WebSocket امن یا long-poll برای progress، با fallback polling.
- quick/standard را با خروجی دقیق، زمان تخمینی، تعداد call و scope واقعی نشان دهید.
- داشبورد هزینه/زمان/کیفیت و علت توقف را قابل مشاهده کنید.

### فاز ۶ — مقیاس و چندپروفایلی

- profile contract رسمی برای Flask/React/SQLite و profileهای آینده؛ هر profile باید capability، package manager، runner، security policy و publish strategy داشته باشد.
- build را reproducible و cacheable کنید: cache prompt/model response با hash ورودی، profile، blueprint و compiler version.
- buildهای concurrent پروژه‌های مختلف را مجاز، ولی هر پروژه را با lock اختصاصی serial کنید.
- load test، chaos test برای قطع API/kill worker، و property-based test برای ISA/path/editor اضافه کنید.

## جمع‌بندی نهایی

Lazarus از یک prototype چت‌محور فراتر رفته و یک compiler-oriented generation platform با قرارداد ISA، dependency graph، checkpoint، repair و output trust boundary ساخته است. مهم‌ترین ارزش فعلی آن **قابل‌مشاهده و قابل‌تست‌کردن کردن تولید کد مدل** است؛ مهم‌ترین ریسک آینده نیز **اجرای امن و durable این pipeline در محیط چندکاربره/چندپردازه** است. اولویت معماری باید از افزودن opcode یا promptهای بیشتر به سمت persistence transactional، job durability، sandbox اجرای خروجی، secret management و provenance کامل حرکت کند.
