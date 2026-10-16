# مستند کامل فایل `lazarus-deep-analysis.md`

> تولیدشده در بازبینی عمیق ۴-عاملی LAZARUS · commit 00c699e · tag v5.13.3 · تاریخ 2026-10-16

## ۱) شناسنامه

| ویژگی | مقدار |
|---|---|
| مسیر کامل | `lazarus-deep-analysis.md` |
| تعداد خطوط واقعی | ۵۶۱ خط (خواندن ابزار ۵۶۲ سطر با سطر خالی انتهایی) |
| نوع فایل | Markdown — گزارش تحلیل معماری کل‌سیستم (مستند مالکیت‌شده، نه کد) |
| جایگاه در پکیج | ریشهٔ ریپو؛ جامع‌ترین سند بازبینی معماری موجود — مکمل `ANALYSIS_CORE_MODULES.md` و `docs/reviews/zone-*.md` |
| خلاصهٔ یک‌خطی | تحلیل عمیق لازاروس 5.10.3 (تاریخ ۱۹ سپتامبر ۲۰۲۶): معماری کامپایلری چندمرحله‌ای، لایه‌به‌لایه (core/engine/web)، پایپ‌لاین ساخت، گیت‌های کیفیت، state/آمنیت، ۱۱ قوت/۱۲ ضعف و نقشهٔ راه ۷ فازی |

## ۲) جایگاه در معماری

این سند اجرایی نیست اما دقیق‌ترین تصویر مالکیتی از پایپ‌لاین chat→intake→proposal→blueprint→compiler/ISA→assembler→executor→toolchain/publish را ارائه می‌دهد و در خلاصهٔ اجرایی خود (خط ۲۲) قرارداد کلیدی را تعریف می‌کند: «بخش‌های تصمیم‌گیری و برنامه‌ریزی تا حد زیادی deterministic و قابل تست آفلاین هستند؛ فراخوانی مدل عمدتاً در تولید proposal، واحدهای blueprint و تولید فایل مصرف می‌شود». نکتهٔ خط ۲۴ همین سند، اصلاح نام‌گذاری است: `session/executor/repair/jobs/projects/toolchain/runtime` در `modules` هستند نه `core`، و `core/migration.py`/`core/cleanup.py` وجود ندارند (migration در config، cleanup در repair/toolchain). مخاطب آن بازبین‌ها و مالک پروژه است؛ برای دور بازبینی فعلی (project-map) منبع زمینهٔ مرجع است. هیچ کدی به آن ارجاع نمی‌دهد.

## ۳) وابستگی‌ها (import ها)

سند قابل import نیست. وابستگی‌های مفهومی — ماژول‌هایی که سند توصیف می‌کند (فهرست کامل از بخش ۱.۱ و متن):

| ماژول توصیف‌شده | از کجا | نقش طبق سند |
|---|---|---|
| `src/lazarus/__init__.py`، `__main__.py` | `src/lazarus/` | نسخه 5.10.3؛ CLI و دو Flask app |
| `core/config.py`، `core/memory.py` | `src/lazarus/core/` | پیکربندی/PBKDF2 و حافظهٔ گفتگو |
| `engine/intake.py`، `proposal_engine.py`، `proposal_runner.py` | `src/lazarus/engine/` | screening، brief/proposal/gate/audit/repair، پوستهٔ CLI |
| `engine/blueprint_engine.py` + `blueprint_store/units/stages/validate/runner` | `src/lazarus/engine/` | facade + checkpoint/budget/units/stages/validation |
| `engine/compiler_engine.py`، `compiler_runner.py`، `isa.py`، `assembler.py` | `src/lazarus/engine/` | blueprint→program، runner، ISA، prompt |
| `engine/editor.py`، `lib.py`، `paths.py`، `profiles/`، `json/` | `src/lazarus/engine/` | ویرایش محدود، AI client/atomic write، مسیرها، پروفایل، blank templates |
| `modules/session.py`، `jobs.py`، `projects.py`، `executor.py`، `repair.py`، `toolchain.py`، `runtime.py` | `src/lazarus/modules/` | state machine، registry/thread، workspace، اجرای ISA، repair، venv/pip/npm/publish، subprocess checks |
| `web/app.py` + قالب‌ها | `src/lazarus/web/` | admin app + output app |
| وابستگی‌های runtime | PyPI | `Flask>=3.0`، `requests>=2.31`؛ stdlib: sqlite3/ast/threading/concurrent.futures/hashlib/json/pathlib؛ dev: pytest، tomli (پایتون 3.10) |

فایل‌هایی که به این سند ارجاع می‌دهند: در `src/` و `tests/` یافت نشد.

## ۴) ثابت‌ها و متغیرهای سطح ماژول

مربوط نیست (کد ندارد). داده‌های کمّی/قراردادهای کلیدی سند به‌ترتیب ظهور:

| خط | موضوع | مقدار/قرارداد | نقش و اثر |
|---|---|---|---|
| ۱۰–۲۰ | دیاگرام پایپ‌لاین | Chat input → intake/conversation → binding brief+proposal → blueprint → compiler/ISA → assembler prompts → executor+files → toolchain/tests/repair → publish+output origin | نقشهٔ اصلی سیستم |
| ۲۴ | اصلاح نام‌گذاری | session/executor/repair/jobs/projects/toolchain/runtime در modules؛ core/migration.py و core/cleanup.py وجود ندارند | ضد-سوءتفاهم برای بازبین‌ها |
| ۴۰ | نسخهٔ مرجع | «نسخه 5.10.3» در کامنت درخت | قفل نسخهٔ تحلیل |
| ۸۲–۸۶ | وابستگی‌ها | Flask≥3.0، requests≥2.31؛ dev: pytest، tomli (3.10) | حداقل‌گرایی عمدی؛ «lockها و JSON fileها را به مرز مقیاس‌پذیری» می‌برد (۸۷) |
| ۹۱–۹۹ | ۹ الگوی طراحی | compiler pipeline، facade، state machine، Command/ISA، dependency graph+topo، profile strategy، repository-like persistence، adapter/injection، circuit/budget gates | واژه‌نامهٔ معماری |
| ۱۱۲–۱۱۷ | config قوت‌ها | PBKDF2-HMAC-SHA256/۲۰۰k iter/salt ۱۶B/compare_digest، dummy PBKDF2 برای username غلط، chmod 0600، `.json.broken`، redact در public_data | فهرست امنیتی config |
| ۱۴۰–۱۴۴ | نقشهٔ گیت‌ها | proposal (empty/کوتاهی/placeholder/سؤال/indecision/language/contradiction)، blueprint (۷ خانواده)، ISA (validate/protection/order)، executor (parse/assertions/import graph/checkpoint)، toolchain (smoke/install/test/build) | نقشهٔ کامل دروازه‌ها |
| ۱۸۵–۱۹۱ | ۵ مرحلهٔ proposal | BRIEF → FILL (موازی) → GATE → AUDIT (۱۴ پاسخ تصمیم‌ساز؛ parse نشدن مدل = `partial` نه green) → REPAIR | قرارداد proposal |
| ۲۱۲–۲۱۷ | ISA contract | segmentهای rom/const/ram/fs؛ const:profile preload؛ opcodeها شامل EXTEND/VERIFY/CHECKPOINT؛ فیلدهای اجباری instruction؛ رد `..` و project-relative بودن fs؛ protection ضد duplicate write/owner غلط/EXTEND غلط/UI بدون contract | هستهٔ ISA |
| ۲۲۳–۲۳۳ | ۹ گام compiler | validate → symbol table+JSON pointer → انتخاب opcode → dependency graph → SCC/Tarjan cycles → topo schedule → split به EMIT/EXTEND → assign address+validate → stats/gaps/synthesized/notes | قرارداد compiler |
| ۲۶۰–۲۶۳ | مسیرهای وب | عمومی `/`،`/user`،`/admin/login`،`/admin/setup`؛ admin pages؛ APIهای ۱۴گانه (`/api/chat`…`/api/save-depth`)؛ `/preview/<path>` | فهرست routeها |
| ۳۹۰–۳۹۸ | چیدمان پروژه | `~/.lazarus/projects/<slug>/` با project.json، session.json، engine/{proposal.json,proposal.md,blueprint.json,program.json}، src/ | state پایدار |
| ۴۱۷ | سقف‌های jobs | log ≤۵۰۰ خط، finished job ≤۸، یک job فعال هر process، stop با threading.Event | قرارداد registry |
| ۴۴۷–۴۴۸ | rate limit | login: ۸ تلاش/۳۰۰s با persist؛ chat: token bucket burst=10، rate=10/min per IP | سقف‌های وب |
| ۴۵۵ | CSP output | `connect-src 'none'`, `form-action 'none'`, `object-src 'none'`, `frame-ancestors 'none'`، nosniff، SVG به‌صورت attachment | trust boundary خروجی |

## ۵) کلاس‌ها و توابع

مربوط نیست (سند تحلیلی). طبق دستور، فهرست کامل بخش‌های سند + خلاصهٔ وفادار هر بخش در بخش ۶ آمده است — بخش ۶ این فایل از ۵۶۱ خط سند پوشش کامل می‌دهد.

## ۶) پوشش ترتیبی فایل (فهرست کامل بخش‌های سند + خلاصهٔ وفادار هر بخش)

| خطوط | بخش سند | خلاصهٔ وفادار |
|---|---|---|
| ۱–۴ | سرصفحه | «تحلیل عمیق Lazarus CMS نسخه 5.10.3»؛ تاریخ ۱۹ سپتامبر ۲۰۲۶؛ دامنه: سورس src/lazarus، tests، قالب‌ها، تنظیمات بسته و مستندات |
| ۶–۲۴ | «## خلاصهٔ اجرایی» | دیاگرام ۹گامی پایپ‌لاین؛ تفکیک deterministic/model-call؛ ریسک‌های JSON-file/process/thread/قرارداد ضمنی؛ توصیهٔ persistence تراکنشی، صف کار واقعی، sandbox و observability؛ اصلاح نام‌گذاری لایه‌ها |
| ۲۸–۷۶ | «## ۱» §۱.۱ ساختار پوشه‌ها | درخت کامل ریپو با کامنت نقش هر فایل (۱۹ سطر درخت) |
| ۷۸–۸۷ | §۱.۲ وابستگی‌ها | Flask/requests + stdlib + dev deps؛ پیامد: نصب ساده/آفلاین ولی مرز مقیاس‌پذیری |
| ۸۹–۹۹ | §۱.۳ الگوهای طراحی | ۹ الگو (بند ۴ سند بالا) |
| ۱۰۳–۱۲۴ | «## ۲» §۲.۱ config.py | محتوای config؛ ۷ قوت امنیتی؛ ۴ ریسک: lost update چندپردازه‌ای، کلید API plaintext، chmod غیرتضمینی در ویندوز، نبود validation typed |
| ۱۲۶–۱۳۳ | §۲.۲ session | تفکیک Flask session از session.json پروژه؛ `handle()` تنها نقطه ورود؛ قفل busy؛ `_settle()` re-read از دیسک |
| ۱۳۵–۱۴۶ | §۲.۳ gates | گیت‌ها پخش‌اند در intake/proposal/blueprint/ISA/executor/toolchain؛ نقد: نبود contract مشترک و error taxonomy |
| ۱۴۸–۱۵۸ | §۲.۴ intake | تصفیهٔ محلی رایگان، تشخیص زبان، readiness، IntakeSession، triage مدل محدود؛ ضعف: heuristic vocabulary و معیار readiness ≠ کیفیت requirement |
| ۱۶۰–۱۶۹ | §۲.۵ memory | دو فایل، سقف ۱۰۰ پیام/limit ۲۰، lock ماژولی؛ ۴ محدودیت: lock بین-process، حافظهٔ global بدون جداسازی کاربر، بدون TTL/privacy، event store قابل audit نیست |
| ۱۷۱–۱۷۷ | §۲.۶ cleanup و migration | migration در `Config._migrate()`؛ cleanup واگذارشده به bounded listها/`Registry._prune()`/repair (سقف ۳ round و ۱۵ call)؛ پیشنهاد: migration versioned + cleanup service مستقل |
| ۱۸۱–۱۹۵ | «## ۳» §۳.۱ proposal | ۵ مرحله BRIEF/FILL/GATE/AUDIT/REPAIR؛ `_bind_stack_to_profile` جلوگیری از «proposal دروغین»؛ proposal_runner پوستهٔ thin |
| ۱۹۷–۲۰۶ | §۳.۲ blueprint | ۴ زیرماژول facade؛ checkpoint per stage؛ resume؛ موازی‌سازی کنترل‌شده به‌دلیل state فایل‌محور و بودجه |
| ۲۰۸–۲۱۹ | §۳.۳ ISA | segmentها، قواعد const، فهرست opcode، فیلدهای instruction، رد `..`، protection؛ ارزیابی: «طراحی قوی» با ریسک پیچیدگی contract |
| ۲۲۱–۲۳۵ | §۳.۴ compiler engine | ۹ گام کامپایل (فهرست در بخش ۴)؛ synthesize admin coverage؛ خطر: متمرکزشدن ruleها در یک فایل بزرگ |
| ۲۳۷–۲۴۱ | §۳.۵ assembler | instruction→`Prompt(system, user)`؛ resolve آدرس با symbol table؛ مزیت: prompt قابل مشاهده/deterministic؛ ضعف: prompt size و کیفیت مدل → نیاز به parse/retry در executor |
| ۲۴۳–۲۴۵ | §۳.۶ runnerها و vocabulary | runnerهای CLI/resize/budget/گزارش؛ `gates_vocabulary.py` مشترک بین intake/session/proposal_runner — جلوگیری از واگرایی واژه‌ها |
| ۲۴۹–۲۶۵ | «## ۴» §۴.۱ Flask app | دو app (admin/output 5200–5299)؛ فهرست کامل routeها؛ ترتیب راه‌اندازی در `__main__.py` |
| ۲۶۷–۲۸۳ | §۴.۲ قالب‌ها و static | فهرست قالب‌ها؛ base.html CSRF/font/fetch wrapper؛ ۴ قوت (poll progress، stage bar، جداسازی خروجی، Jinja escaping) و ۴ ضعف (قالب بزرگ inline، unsafe-inline CSP، dev server در production، `/user` بدون مدل authorization چندکاربره) |
| ۲۸۷–۲۹۱ | «## ۵» مرحلهٔ A: intake | limiter+login در `api_chat`، `Session.handle()`، screen محلی، `_begin` برای پیام substantive |
| ۲۹۳–۳۰۵ | مرحلهٔ B: proposal | ساخت پروژه با slug پایدار، launch job پس‌زمینه، ۷ گام job (فعال‌سازی مدل، build_proposal، brief، fill موازی، gates/audit/repair، ذخیرهٔ atomic proposal.json/md، state=proposal_review)؛ change→brief update+بازنویسی knock-onها+`confirmed=False` |
| ۳۰۷–۳۰۹ | مرحلهٔ C: blueprint | ۹ نوع خروجی (context…use cases)، checkpoint، quota/attempts، برگشت صادقانه به review، resume/retry failed units |
| ۳۱۱–۳۱۳ | مرحلهٔ D: compiler | بدون API، خروجی program.json؛ quick = برنامهٔ محدودتر، standard = کامل‌تر؛ state=program_review |
| ۳۱۵–۳۳۱ | مرحلهٔ E: executor | دیاگرام ۹گامی per-instruction (assemble→ask→extract→parse→assertions→retry→Editor→artifacts→save status)؛ CHECKPOINT بی‌کال؛ توقف build روی فایل گمشده/import ناموجود/name تعریف‌نشده؛ resume فقط pending/failed |
| ۳۳۳–۳۳۷ | مرحلهٔ F: toolchain و publish | venv/install/import/test/frontend build/repair؛ repair از traceback/Vite؛ publish با manifest به config.output_dir؛ state=LIVE؛ یادداشت شفافیت quick در UI |
| ۳۴۱–۳۵۲ | «## ۶» proposal gates | ۸ دسته: empty/کوتاهی، placeholder، پاسخِ سوالی، indecision، زبان/جهت، contradiction پرداخت/account/stack، cross-check محلی datastore، audit مدل محدود fail-closed |
| ۳۵۴–۳۵۶ | blueprint gates | مرور ۷ خانوادهٔ check + repair هدفمند |
| ۳۵۸–۳۶۰ | ISA gates | تفکیک single-instruction از whole-program؛ `check_protection` و `check_order` |
| ۳۶۲–۳۷۳ | executor/toolchain gates | ۱۱ سطر: parser واقعی، substring assertions، retry، import/name graph، checkpoint، smoke test، install، test/build، repair، publish manifest |
| ۳۷۵–۳۷۹ | مدیریت خطا | `AIError`/`CompileError`/`ExecutionError`/traceback در job log؛ `_friendly_error` بدون path/prompt/traceback؛ ضعف: false positive/negative assertions، نبود error codes ساختاریافته |
| ۳۸۳–۴۰۱ | «## ۷» state پایدار | چیدمان دایرکتوری پروژه؛ `projects.set_current()` اتمیک؛ `Project.activate()` معرفی workspace به paths؛ تفکیک فایل‌ها برای resume |
| ۴۰۳–۴۱۳ | state گذار | ۷ state؛ فقط stable stateها persist؛ stateهای موقت proposing/building به job registry واگذار می‌شوند → ضد wedge پس از crash؛ نیازمند resume hint از artifactها پس از restart |
| ۴۱۵–۴۲۴ | job state | یک job فعال هر process، daemon thread، log ۵۰۰، finished ۸، stop با Event (بدون kill)؛ ۴ ریسک: registry در memory، نبود file lock چندپردازه‌ای، pointer global per home، output shared بدون authorization |
| ۴۲۸–۴۳۲ | «## ۸» CSRF | before_request روی همهٔ POSTهای sessionدار + login/setup؛ مقایسه با `hmac.compare_digest` در hidden form/JSON/X-CSRF-Token؛ fetch wrapper base.html |
| ۴۳۴–۴۴۳ | session/cookie | HTTPOnly، SameSite=Lax، secret تصادفی، logout POST+CSRF، guard.json برای تلاش‌های login، timing equalization؛ بهبود ضروری: SESSION_COOKIE_SECURE شرطی، rotation، timeout، نبود revocation server-side |
| ۴۴۵–۴۵۱ | rate limiting | login ۸/۳۰۰s persist؛ chat token bucket 10/min با burst 10؛ محدودیت multi-worker؛ نکتهٔ trust proxy با allowlist+TLS |
| ۴۵۳–۴۶۸ | path traversal و output isolation | `_safe_output_path` (allowlist extension، resolve، containment)؛ output app بدون session/API؛ CSP سخت؛ ۳ نکتهٔ مثبت و ۴ ریسک باقی‌مانده (unsafe-inline، sanitizer، اجرای generated code روی host، plaintext API key) |
| ۴۷۲–۴۸۶ | «## ۹» نقاط قوت | ۱۱ قوت (pipeline traceable، جداسازی تصمیم/اجرا، deterministic+atomic، intake رایگان، brief binding+audit fail-closed، ISA dependency/protection، executor parse/retry/import-check، repair traceback‌محور، پروفایل+admin CRUD، وب سخت‌گیرانه نسبت به prototype، تست آفلاین stub-محور) |
| ۴۸۸–۵۰۱ | ضعف‌ها و ریسک‌ها | ۱۲ مورد (JSON persistence/lock، job غیرdurable، ریسک supply-chain اجرا روی host، coupling، بزرگی compiler_engine.py و session.py، heuristic/substring بودن کیفیت، templateهای inline، تک‌پروفایلی، global memory/pointer، lifecycle publish، plaintext API key، observability متنی) |
| ۵۰۵–۵۱۲ | «## ۱۰» فاز ۰ | CI چندنسخه‌ای، type checking/lint، self-test به‌عنوان metric، error codes مشترک، ADR برای state/paths/trust boundary |
| ۵۱۴–۵۱۹ | فاز ۱ | SQLite/PostgreSQL با transaction+optimistic locking، user_id/ownership، migration versioned با schema_version، retention/cleanup service |
| ۵۲۱–۵۲۶ | فاز ۲ | queue durable به‌جای thread registry، persist وضعیت/cancellation/heartbeat/retry/idempotency، lock per project + checksum، event log ساختاریافته |
| ۵۲۸–۵۳۴ | فاز ۳ | container/VM برای generated code، allowlist/lockfile وابستگی‌ها، CSP با nonce/hash، keyring برای API key، SESSION_COOKIE_SECURE/proxy allowlist/TLS |
| ۵۳۶–۵۴۲ | فاز ۴ | JSON Schema typed، AST/import analysis به‌جای substring، تقسیم compiler_engine به ماژول‌ها با حفظ facade، rule registry برای blueprint validation، provenance فایل (address/prompt hash/model/attempt/checksum/repair lineage) |
| ۵۴۴–۵۵۰ | فاز ۵ | شکستن قالب‌های بزرگ، OpenAPI، SSE/WebSocket به‌جای polling، نمایش شفاف quick/standard، داشبورد هزینه/کیفیت |
| ۵۵۲–۵۵۷ | فاز ۶ | profile contract رسمی، build reproducible/cacheable با hash ورودی، concurrent build بین پروژه‌ها با lock per project، load/chaos/property-based test |
| ۵۵۹–۵۶۱ | «## جمع‌بندی نهایی» | «از prototype چت‌محور فراتر رفته و یک compiler-oriented generation platform … ساخته است»؛ ارزش فعلی: قابل‌مشاهده/قابل‌تست‌کردن تولید کد مدل؛ ریسک آینده: اجرای امن و durable در محیط چندکاربره/چندپردازه؛ اولویت: persistence transactional، job durability، sandbox، secret management، provenance |

پوشش: خط ۱ تا ۵۶۱ کامل — هیچ بخشی حذف نشده است.

## ۷) بازبینی سخت‌گیرانه

- **خط ۱ و ۴۰ — نسخهٔ مرجع منقضی:** سند برای 5.10.3 نوشته شده؛ سری 5.13.x (Fast Mode: بودجه‌ها، quick proposal/blueprint، runtime_agent، retry visibility) را ندارد. مثال عینی: §۳.۱ هیچ اشاره‌ای به `proposal_engine.quick()` تک‌کالی ندارد و §۵ مرحلهٔ D مود quick را فقط به‌صورت «عمق محدودتر» می‌گوید.
- **خط ۱۶۲ — «limit پیش‌فرض ۲۰»:** عدد get_history=20 با سند ANALYSIS_CORE_MODULES (خط ۳۷۵) هم‌خوان است؛ برای نسخهٔ فعلی باید با `core/memory.py` تطبیق شود (در مستند همان فایل پوشش داده شده؛ اینجا صرفاً نقل است).
- **خط ۱۷۵ — «سقف ۳ round و ۱۵ call» repair:** عددی دقیق ولی بدون نام ثابت کد؛ در `modules/repair.py` فعلی باید معادل آن (ثابت‌های round/call) راستی‌آزمایی شود — این سند مرجع خطی نمی‌دهد.
- **خط ۲۶۲ — فهرست APIها از دور 5.10.3:** endpointهای جدید (مثلاً مربوط به resume/poll فصل 5.13.x) در فهرست نیستند؛ سند به‌عنوان مرجع route نباید بدون نسخه خوانده شود.
- **خط ۴۴۱ — «wrong username timing equalization»:» ادعای امنیتی درست اما بدون ارجاع به ثابت/تابع (`_burn_password_timing`)؛ برای عملیات بازبینی به سند ANALYSIS_CORE_MODULES.md §۲ ارجاع متقابل لازم است.
- **خط ۴۶۷ — شناسایی درست ریسک RCE:** اجرای pip/npm/generated code روی host به‌عنوان ریسک supply-chain ثبت شده؛ این یافته در دورهای بعد (worklog) عملیاتی نشد و همچنان بدهی است — ارزشم‌ترین یافتهٔ امنیتی سند.
- **عدم انسجام با ANALYSIS_CORE_MODULES.md:** هر دو برای 5.10.3 نوشته شده‌اند اما فهرست و سطح متفاوتی دارند (یکی module-by-module، این یکی لایه‌به‌لایه)؛ هیچ cross-linkی بین‌شان نیست — ریسک دو حقیقت موازی.
- **کد مرده / TODO / FIXME:** یافت نشد (سند آینده‌نگر است و خودش نقاط ضعف را فهرست می‌کند).

## ۸) اتصال‌ها

- **چه چیزی به آن ارجاع می‌دهد:** با Grep در `src/` و `tests/` هیچ ارجاعی یافت نشد. در سطح ریپو، مکمل‌های مفهومی آن `ANALYSIS_CORE_MODULES.md`، `docs/REVIEW_PLAN.md` و `docs/reviews/zone-*.md` هستند (بدون لینک متقابل).
- **این فایل به چه چیزی ارجاع می‌دهد:** عملاً به تمام ۳۹ فایل سورسی/تستی کل ریپو (درخت §۱.۱ و متن)، dependencyهای `Flask`/`requests`/`pytest`/`tomli`، مسیرهای `~/.lazarus/*` و routeهای web — فهرست دقیق در بخش‌های ۳ و ۴ همین مستند.
