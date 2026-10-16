# مستند کامل فایل `src/lazarus/engine/profiles/flask_react_sqlite.py`

> تولیدشده در بازبینی عمیق ۴-عاملی LAZARUS · commit 00c699e · tag v5.13.3 · تاریخ 2026-10-16

## ۱) شناسنامه

| ویژگی | مقدار |
|---|---|
| مسیر کامل | `src/lazarus/engine/profiles/flask_react_sqlite.py` |
| تعداد خطوط واقعی | ۶۵۹ خط (+ سطر خالی انتهایی) |
| نوع فایل | پایتون — پروفایل هدف (Target profile)؛ ماژول داده+کمک‌تابع، بدون IO |
| جایگاه در پکیج | `src/lazarus/engine/profiles/` — تنها پروفایل ثبت‌شده در `profiles/__init__.py` (DEFAULT) |
| خلاصهٔ یک‌خطی | همهٔ دانش فناوری‌محورِ کامپایلر برای استک Flask+Flask-CORS / React+Vite / SQLite: نام‌گذاری فایل‌ها، remap نوع SQL→SQLite، ۲۱ قاعدهٔ standing در promptها، ۱۱ گام bootstrap، لیست کامپوننت‌های پایه و `describe()` |

docstring (۱–۱۶): «`isa.py` می‌گوید instruction چیست؛ این فایل می‌گوید یک *Category model* چیست — در چه فایلی زندگی می‌کند، ستون‌هایش به چه تبدیل می‌شوند و قواعدش چیست… پروفایل عمداً از blueprint بالاتر است» — چون blueprint هر استکی را ممکن است نام ببرده باشد (مثال سند: Inkwell می‌گوید Next.js/Node/PostgreSQL) ولی برنامهٔ کامپایل‌شونده Flask/React/SQLite است و «ساخت نصف سیستم با هرکدام چیزی نمی‌دهد که اجرا شود؛ پس typeها اینجا remap می‌شوند و هر remap ثبت می‌شود، چون overrideی که کسی نمی‌بیند از یک باگ قابل تفکیک نیست».

## ۲) جایگاه در معماری

این فایل مرز «هر چیز وابسته به فناوری» است: کامپایلر (`compiler_engine.py`) به‌جای hard-code کردن مسیرها/نوع‌ها، همه را از پروفایل می‌گیرد (`profile.model_file`، `profile.remap_sql`، `profile.BOOTSTRAP`، `profile.RULES`، `profile.BASE_COMPONENTS`، `profile.describe()`…)؛ `session.py` نام profile را از تنظیمات کاربر می‌گیرد و `compile_blueprint(profile_name=...)` آن را به اینجا می‌رساند؛ `toolchain.py` با `describe()` و ثابت‌های FRONTEND/BACKEND می‌داند چه چیزی را build/install/publish کند. در پایپ‌لاین، این فایل «مشخصات سخت‌افزارِ هدف» است: همهٔ فایل‌های سایت خروجی، قواعد معماری (repository/service/dto)، قرارداد بصری فریز‌شده (tokens/contract) و سیاست تستِ پروژهٔ تولیدی از همین‌جا تعیین می‌شوند. `PROTECTED_FILES` (serve.py/tokens/contract) قرارداد مشترک با repair/runtime است که «retyped نشود» (کامنت ۸۲–۸۴).

## ۳) وابستگی‌ها (import ها)

| واردشده | از کجا | دقیقاً برای چه |
|---|---|---|
| `re` | stdlib (خط ۲۰) | `_CAMEL_BOUNDARY` (۴۳)، regexهای snake/pascal/slug و `re.match` روی `_SQL_RULES` (۲۰۹) |
| `NamedTuple` | `typing` (۲۱) | دو NamedTuple: `Remap` (۱۸۸) و `Step` (۵۰۰) |

import داخل تابع: ندارد. مصرف‌کنندگان (Grep): `engine/profiles/__init__.py` (register/DEFAULT)، `compiler_engine.py` (تمام selectها)، `toolchain.py`، `session.py`/`quickbuild` (نام profile)، تست‌های compiler/profile.

## ۴) ثابت‌ها و متغیرهای سطح ماژول

| نام | نوع | مقدار/پیش‌فرض | نقش و اثر |
|---|---|---|---|
| `NAME` | str | `"flask-react-sqlite"` (۲۳) | شناسهٔ پروفایل در program.json |
| `STACK` | dict | backend: «Flask with Flask-CORS»، orm: «SQLAlchemy (declarative)»، database: «SQLite»، frontend: «React with Vite»، routing: «react-router»، styling: «plain CSS with design tokens» (۲۵–۳۲) | استک رسمی؛ برای override اعلان‌های blueprint (compiler خط ۱۷۷۳–۱۷۷۹) |
| `BACKEND_PORT` | int | `5000` (۳۴) | پورت Flask در promptها (vite proxy) |
| `FRONTEND_PORT` | int | `5173` (۳۵) | پورت dev-server Vite |
| `API_PREFIX` | str | `"/api"` (۳۶) | پیشوند API |
| `_CAMEL_BOUNDARY` | regex | مرز camelCase با نگه‌داشتن سرواژه‌های متوالی (۴۳) | تبدیل CamelCase→snake |
| `BACKEND` / `FRONTEND` | str | `"backend"` / `"frontend"` (۷۳–۷۴) | دو ریشهٔ پروژهٔ خروجی |
| `TOKENS_FILE` | str | `frontend/src/styles/tokens.css` (۷۹) | فایل design token؛ «یک‌بار در bootstrap نوشته و بعد فریز» (کامنت ۷۶–۷۸) |
| `UI_CONTRACT_FILE` | str | `frontend/src/ui/contract.md` (۸۰) | قرارداد کامپوننت‌های پایه؛ فریز |
| `LAUNCHER_FILE` | str | `"serve.py"` (۸۵) | launcher سایت |
| `PROTECTED_FILES` | tuple | `(LAUNCHER_FILE, TOKENS_FILE, UI_CONTRACT_FILE)` (۸۶) | «فایل‌های لانچر و دو فایل طراحی که هیچ لایه‌ای حق بازنویسی ندارد؛ نسخهٔ تکیِ حقیقت — repair budget و runtime آن را import می‌کنند به‌جای retyping» |
| `_SQL_RULES` | tuple[tuple(regex, mapped, reason), …] | ۱۴ قاعده (۱۶۹–۱۸۵) — جزئیات بند پایین | remap نوع SQL به SQLite با دلیل |
| `COLUMN_TYPES` | dict | ۹ جفت (۲۱۶–۲۲۶): string→String، int→Integer، float→Float، bool→Boolean، datetime→String (ISO-8601)، date→String، decimal→Numeric، uuid→String، json→Text | typeهای منطقی blueprint→SQLAlchemy برای فایل‌های مدل |
| `RULES` | dict[str, str] | ۲۱ قاعدهٔ نثر (۲۵۰–۴۹۲) — کامل در بند پایین | بلوک‌های prose که عیناً در promptها paste می‌شوند |
| `BOOTSTRAP` | tuple[Step, …] | ۱۱ گام (۵۱۹–۶۳۱) | «کف ثابت هر پروژه روی این پروفایل؛ ترتیب معنادار است: tokens و contract قبل از هر چیزی که وسوسه شود خودش بسازد نوشته و لحظهٔ موجودیت فریز می‌شوند» (کامنت ۵۱۶–۵۱۸) |
| `PROVIDED` | tuple[str, …] | فایل‌های ۱۱ گام BOOTSTRAP + `backend/middleware/errors.py` + `auth.py` (۶۳۵–۶۳۸) | «فایل‌هایی که bootstrap وجودشان را وعده می‌دهد؛ instructionهای بعدی بدون تعریف وابستگی می‌توانند import کنند» |
| `BASE_COMPONENTS` | frozenset[str] | ۲۸ نام (۶۴۲–۶۴۷): Button، Input، Select، Textarea، Checkbox، Radio، Switch، Modal، Dialog، Table، Card، Badge، Alert، Toast، Spinner، EmptyState، Pagination، Tabs، Tooltip، Dropdown، Avatar، Breadcrumb، Label، Field، Icon، Link، Divider، Skeleton | «از contract فریز می‌آیند؛ صفحه‌ای که نامشان را می‌برد فایل جدید نمی‌خواهد» |

**۱۴ قاعدهٔ `_SQL_RULES` (به ترتیب تطبیق):**
`^BIG ?SERIAL$|^SERIAL$`→INTEGER («SQLite خودش INTEGER PRIMARY KEY را auto-increment می‌کند؛ SERIAL وجود ندارد»)، `^UUID$`→TEXT، `^TIMESTAMP`→TEXT (ISO-8601 که درست سورت می‌شود)، `^DATETIME$`→TEXT، `^DATE$`→TEXT (YYYY-MM-DD)، `^TIME`→TEXT (HH:MM:SS)، `^BOOL`→INTEGER (0/1)، `^JSONB?$`→TEXT، `^(NUMERIC|DECIMAL|MONEY)`→NUMERIC (affinity حفظ، precision صرفاً توصیه)، `^(VARCHAR|CHAR|CITEXT|CHARACTER)`→TEXT («SQLite طول رشته را نادیده می‌گیرد»)، `^(SMALLINT|INT|INTEGER|BIGINT)$`→INTEGER، `^(REAL|FLOAT|DOUBLE)`→REAL، `^BYTEA$`→BLOB، `^TEXT$`→TEXT. کامنت ۱۶۵–۱۶۸: «SQLite پنج storage class دارد؛ ورودی‌های مهم همان‌هایی‌اند که schema را SQLite بی‌سروصدا قبول می‌کند و بعد عجیب رفتار می‌کند — BIGSERIAL، UUID و TIMESTAMP بیش از همه».

**۲۱ کلید `RULES` با خلاصهٔ وفادار:**
| کلید | خط | خلاصهٔ وفادار |
|---|---|---|
| `global` | ۲۵۲–۲۶۲ | استک کامل؛ «یک فایل کامل برگردان؛ بدون توضیح، بدون fence، بدون "rest unchanged" — فایل برگشتی کل فایل روی دیسک را جایگزین می‌کند»؛ «فقط فایل خواسته‌شده را بنویس؛ اگر فایل دیگری لازم شد در trailing comment بگو»؛ پایتون 3.11+ / JS ES modules بدون TS |
| `model` | ۲۶۴–۲۷۴ | SQLAlchemy declarative؛ Base از backend.extensions؛ `__tablename__` دقیق؛ ستون‌ها همان نام/nullability؛ PK با primary_key=True؛ timestamp با String نه DateTime؛ relationship با back_populates نه backref؛ «بدون query/validation/rule/to_dict — مدلی که بلد باشد خودش را ذخیره کند آغاز سیستمی است که هیچ‌کس نمی‌تواند تستش کند» |
| `repository` | ۲۷۶–۲۸۶ | مالک همهٔ queryهای یک aggregate؛ session از constructor؛ یک متد per contract؛ «هرگز Query برنگردان — Queryی که از repository فرار کند leakی است که بعداً N+1 می‌شود»؛ «هرگز commit نکن؛ مرز transaction با caller»؛ NotFoundError برای lookupِ خالی نه None |
| `service` | ۲۸۸–۲۹۷ | مالک business rules؛ وابستگی‌ها از constructor؛ preconditionها قبل از هر write؛ مالک transaction؛ «بدون import Flask — serviceی که request/jsonify را می‌شناسد فقط از route صدا می‌شود و همان یعنی بی‌معنا شدنش»؛ بدون SQL/SQLAlchemy |
| `dto` | ۲۹۹–۳۰۷ | to_dict→dict فقط JSON-safe؛ from_dict→فیلدهای اعتبارسنجی‌شده با ValidationError و dict کلید‌فیلدی؛ «هرگز فیلد private و هرگز password/hash/token/id داخلی که contract لیست نکرده emit نکن»؛ تاریخ ISO-8601 |
| `route` | ۳۰۹–۳۱۹ | «روت‌ها نازک‌اند؛ کل کارشان HTTP است»؛ یک Blueprint per module با `<module>_bp`؛ validate از schema، یک متد service، jsonify با status قرارداد؛ «بدون SQLAlchemy، بدون business logic، بدون try/except دور همه‌چیز — middleware خطاها را مرکزی تبدیل می‌کند»؛ auth با @require_admin/@require_auth و route public «عمداً بدون هیچ‌کدام» |
| `middleware` | ۳۲۱–۳۲۸ | errors.py: exceptionهای دامنه + یک handler متمرکز با body `{"error": {...}}`؛ auth.py: require_auth/require_admin با 401 برای غیاب و 403 برای «هست ولی کافی نیست» — «این تمایز مهم است؛ آن را به 401 فرو نکاه»؛ CORS یک‌بار در factory |
| `api_client` | ۳۳۰–۳۳۷ | یک async function per endpoint با نام معنایی (listPosts)؛ همهٔ requestها از یک request() مشترک با ApiError؛ «هرگز URL را در call-site دستی نساز»؛ بدون import React — «این فایل از یک تست بدون DOM صدا می‌شود» |
| `gui` | ۳۳۹–۳۶۰ | «THE VISUAL CONTRACT — هر ترجیح زیبایی‌شناختی شما را override می‌کند»؛ tokens.css و ui/ فریز؛ «هرگز رنگ خام ننویس — همه‌چیز var(--color-…)»؛ بدون spacing/radius/shadow/font خام؛ بدون CSS framework/inline runtime/global reset جدید؛ «هرگز base component را از بیرون restyle نکن — واریانت غلط را استفاده می‌کنی نه style گم‌شده را کشف»؛ بدون class global جدید؛ «اگر token لازم داری که نیست نزدیک‌ترین را بردار و trailing comment بگذار؛ خودت اضافه نکن» |
| `component` | ۳۶۲–۳۷۰ | presentational و قابل‌تست ایزوله؛ named export؛ بدون fetch/api/router؛ «حالت empty را صریح مدیریت کن — list component با [] حالت empty رندر می‌کند نه هیچ» |
| `page` | ۳۷۲–۳۸۰ | مالک یک route و دادهٔ پشت آن؛ فقط از frontend/src/api/؛ «هر چهار state صریح: loading، error، empty، loaded — صفحه‌ای که فقط happy path را می‌رند تمام نشده است»؛ فقط composition؛ «title و h1 با نام screen در blueprint یکی باشند» |
| `admin_page` | ۳۸۲–۳۹۶ | «صفحهٔ ادمین صفحهٔ واقعی است نه placeholder و این همان بخشی است که معمولاً skip می‌شود؛ اینجا اختیاری نیست»؛ چهار عملیات کامل با confirm حذف؛ فرم از فیلدهای entity با inline validation؛ خطای server کنار فیلد؛ «کل صفحه داخل AdminShell و بدون auth ادمین غیرقابل‌دسترس»؛ «همان قرارداد بصری — پنل ادمین ناتمام پنلی است که هیچ‌کس به آن اعتماد نمی‌کند» |
| `schema` | ۳۹۸–۴۰۵ | DDL سادهٔ SQLite با CREATE TABLE IF NOT EXISTS؛ «auto-increment فقط با دقیقاً `INTEGER PRIMARY KEY AUTOINCREMENT`»؛ timestamps TEXT؛ FK با ON DELETE صریح و PRAGMA foreign_keys روشن؛ همهٔ unique/indexهای blueprint |
| `util` | ۴۰۷–۴۱۶ | توابع خالص و value objectهای فریز؛ «بدون I/O/session/Flask/network»؛ value object = frozen dataclass با validate در __post_init__؛ enum ارث از str+Enum؛ «بدون state ماژولی — helperی که در global کش می‌کند باگی است که فقط زیر concurrency ظاهر می‌شود» |
| `register` | ۴۱۸–۴۲۴ | «این فایل تنها جایی است که می‌داند چه ماژول روت‌هایی وجود دارد»؛ register_blueprints(app) با url_prefix هرکدام؛ «لیست exhaustive است: ماژولِ غایب در این لیست ماژولی است که سایتِ در حال اجرا ندارد و هیچ‌چیز دیگرش را متوجه نمی‌شود» |
| `test` | ۴۲۶–۴۴۳ | یک فایل per backend module با import واقعی از factory؛ «mock کردن app/db/روت‌ها ممنوع — تستی که زیرِ تست را mock کند ثابت می‌کند mock کار می‌کند»؛ fixture ماژول‌اسکوپ app در testing mode روی SQLite موقت و function-scoped test_client؛ «دیتابیس per module ساخته/حذف شود تا ترتیب تست نتیجه را عوض نکند»؛ نام‌گذاری توصیفی؛ «هر endpoint با auth level تست دومِ unauthenticated — endpointی که باید محافظت می‌شد و نشده گران‌ترین باگی است که پروژهٔ تولیدی می‌تواند بفرستد»؛ بدون network/sleep/تکیه بر seed؛ assert خام |
| `migration` | ۴۴۵–۴۴۹ | runner فایل‌های .sql شماره‌دار را به ترتیب نام درون یک transaction اعمال می‌کند؛ ثبت در schema_migrations؛ «اجران دوم no-op؛ هرگز migration را بازنویسی نمی‌کند و هرگز دوبار اعمال نمی‌کند» |
| `seed` | ۴۵۱–۴۵۹ | idempotent؛ «به‌قدر کافی ردیف که هر list، empty state و paging دیده شود — نه یک ردیف per table»؛ «حداقل یک اکانت ادمین که credentialها فقط یک‌بار در هنگام ساخت چاپ شده و هیچ‌جای دیگر hard-code نیست»؛ «متن placeholder در seed همان متن placeholder در دمو می‌شود» |
| `router` | ۴۶۱–۴۶۶ | یک route per screen با path دقیق از blueprint؛ lazy-load با Suspense و Spinner مشترک؛ catch-all 404 و error boundary؛ «routeهای ادمین زیر shell و داخل گارد؛ بازدید بی‌auth به admin login برمی‌گردد نه به صفحهٔ خالی» |
| `demo_page` | ۴۶۸–۴۸۲ | «یک فایل HTML استاتیک self-contained؛ همه‌چیز inline؛ بدون فایل بیرونی/build/فریم‌ورک»؛ SAME-ORIGIN RELATIVE URL — «هرگز absolute http:// و هرگز localhost در صفحه — مرورگر باید از همان originی که صفحه را سرو کرده با API حرف بزند»؛ هر endpoint در section خودش به‌صورت کارت خوانا؛ loading و error هر fetch؛ «تم تیره با فونت system و واقعاً خوب — این صفحه اولین چیزی است که هر کسی از پروژه می‌بیند» |
| `verify` | ۴۸۴–۴۹۱ | «داری کار را چک می‌کنی نه تولید؛ فقط گزارش بده چیزی را که می‌توانی رویش اشاره کنی»؛ خروجی JSON `{"passed": bool, "findings": [{severity, where, what, fix}]}`؛ «فهرست خالی findings با passed=false تناقض است؛ برنگردان»؛ «نیاز را به‌عنوان finding تکرار نکن؛ فقط مشکل ملموسِ مکان‌دار می‌شمارد» |

## ۵) کلاس‌ها و توابع

### کلاس `Remap(NamedTuple)` (۱۸۸–۱۹۵)
| فیلد | نوع | معنا |
|---|---|---|
| `original` | str | نوع اعلامی blueprint |
| `mapped` | str | نوع SQLite نهایی |
| `reason` | str | دلیل انسانی |
| property `changed -> bool` | — | `original.strip().upper() != mapped` (۱۹۴–۱۹۵) — مبنای ثبت override در compiler |

### کلاس `Step(NamedTuple)` (۵۰۰–۵۱۳)
| فیلد | نوع | پیش‌فرض | معنا |
|---|---|---|---|
| `op` | str | الزامی | opcode bootstrap (INIT_REPO/INIT_BACKEND/INIT_DB/INIT_FRONTEND/EMIT_TOKENS/EMIT_UI_CONTRACT) |
| `label` | str | الزامی | برچسب یکتا (مثلاً `bootstrap.repo.readme`) |
| `file` | str | الزامی | مسیر فایل خروجی |
| `goal` | str | الزامی | هدف prompt |
| `rules` | tuple[str,…] | الزامی | کلیدهای RULES |
| `writes_const` | tuple[str,…] | `()` (۵۰۶) | const: نوشته‌شده توسط گام (فریز) |
| `must_include` | tuple[str,…] | `()` (۵۰۷) | الزامات prompt |
| `assertions` | tuple[str,…] | `()` (۵۱۲) | «آنچه فایل تمام‌شده باید داشته باشد تا گام شمرده شود؛ اینجا نگه داشته شده نه مشتق‌شده توسط کامپایلر چون دانستن اینکه Vite config به proxy اشاره می‌کند و factory به create_app دقیقاً دانش استکی است که این ماژول برایش ساخته شده» (کامنت ۵۰۸–۵۱۱) |
| `reads` | tuple[str,…] | `()` (۵۱۳) | readهای اضافه (مثلاً `const:tokens`) |

### توابع ماژول (به ترتیب)

| امضا | خط | منطق |
|---|---|---|
| `snake(name) -> str` | ۴۶–۴۹ | docstring «`CategoryRepository` → `category_repository`»: غیرمجاز→`_`، strip، درج `_` در مرز camel، lower؛ خالی → `"unnamed"` |
| `pascal(name) -> str` | ۵۲–۵۶ | docstring «`admin posts` → `AdminPosts`. برای فایل‌های component و page»: split غیر-الحروف، سرواژه‌سازی هر جزء، join؛ خالی → `"Unnamed"` |
| `slug(name) -> str` | ۵۹–۶۲ | docstring «`m_auth` → `auth`. idهای ماژول پیشوندی دارند که نام فایل نباید»؛ snake + حذف `^m_`؛ خالی → `"core"` |
| `kebab(name) -> str` | ۶۵–۶۶ | snake با `_`→`-` |
| `model_file(class_name)` | ۸۹–۹۰ | `backend/models/{snake}.py` |
| `repository_file(class_name)` | ۹۳–۹۴ | `backend/repositories/{snake}.py` |
| `service_file(class_name)` | ۹۷–۹۸ | `backend/services/{snake}.py` |
| `dto_file(class_name)` | ۱۰۱–۱۰۲ | `backend/schemas/{snake}.py` |
| `util_file(class_name)` | ۱۰۵–۱۰۶ | `backend/utils/{snake}.py` |
| `enums_file()` | ۱۰۹–۱۱۰ | `backend/enums.py` |
| `route_file(module_id)` | ۱۱۳–۱۱۴ | `backend/routes/{slug}.py` |
| `route_index_file()` | ۱۱۷–۱۲۵ | docstring (۱۱۸–۱۲۴): «جایی که blueprintها به app وصل می‌شوند؛ فایل رجیستری نه ویرایش app.py: app.py یک‌بار در bootstrap نوشته و مثل بقیهٔ فایل‌ها فریز است، پس فهرست ماژول‌های route به خانه‌ای نیاز دارد که بعد از روت‌ها نوشته شود»؛ برمی‌گرداند `backend/routes/__init__.py` |
| `migration_file(index, table)` | ۱۲۸–۱۳۰ | docstring: «DDL شماره‌دار. شماره ترتیبی است که FKها می‌خواهند نه الفبایی»؛ `backend/migrations/{index:03d}_create_{snake}.sql` |
| `migration_runner_file()` | ۱۳۳–۱۳۴ | `backend/migrations/run.py` |
| `seed_file()` | ۱۳۷–۱۳۸ | `backend/seed.py` |
| `middleware_file(name)` | ۱۴۱–۱۴۲ | `backend/middleware/{snake}.py` |
| `api_client_file(module_id)` | ۱۴۵–۱۴۶ | `frontend/src/api/{kebab(slug)}.js` |
| `component_file(name)` | ۱۴۹–۱۵۰ | `frontend/src/components/{pascal}.jsx` |
| `page_file(name)` | ۱۵۳–۱۵۴ | `frontend/src/pages/{pascal}.jsx` |
| `admin_page_file(entity)` | ۱۵۷–۱۵۸ | `frontend/src/admin/pages/{pascal(entity)}Admin.jsx` |
| `remap_sql(sql_type) -> Remap` | ۱۹۸–۲۱۲ | docstring (۲۰۰–۲۰۵): «نوع ستون blueprint به‌صورتی که SQLite می‌بیند. نوع ناشناخته به‌جای raise، TEXT می‌شود — schema جای رد کردن کل کامپایل نیست و TEXT برای نوعی که SQLite هرگز نشنیده پاسخ صادقانه است؛ رشتهٔ دلیل همین را بلند می‌گوید»؛ گام‌ها: `original = str(sql_type or "TEXT").strip()`؛ upper؛ تطبیق ترتیبی `_SQL_RULES`؛ fallback `Remap(original, "TEXT", "{original} has no SQLite equivalent; stored as text")` |
| `primary_key_clause(sql_type) -> str` | ۲۲۹–۲۳۹ | docstring (۲۳۱–۲۳۶): «SQLite فقط ستونی را که دقیقاً `INTEGER PRIMARY KEY` اعلام شود auto-increment می‌کند؛ `BIGINT PRIMARY KEY` کامپایل می‌شود و بعد auto-increment نمی‌کند — باگی که در اولین insert ظاهر می‌شود و هیچ‌جای زودتر»؛ اگر remap==INTEGER → `"INTEGER PRIMARY KEY AUTOINCREMENT"` وگرنه `"{mapped} PRIMARY KEY"` |

### `describe() -> dict` (۶۵۰–۶۵۹)
docstring: «پروفایل همان‌طور که در برنامهٔ کامپایل‌شده ثبت می‌شود». خروجی: `profile/stack/…/backend_port/frontend_port/api_prefix/frozen:[TOKENS_FILE, UI_CONTRACT_FILE]` — مصرف compiler (`program["target"]`) و toolchain.

## ۶) پوشش ترتیبی فایل

| خطوط | چه چیزی هست | چرا لازم است |
|---|---|---|
| ۱–۱۶ | docstring | فلسفهٔ پروفایل و برتری آن بر blueprint + ثبت‌شدن remapها |
| ۱۸–۲۱ | imports | re + NamedTuple |
| ۲۳–۳۶ | NAME/STACK/پورت‌ها/prefix | هویت استک |
| ۳۹–۶۶ | Naming | snake/pascal/slug/kebab |
| ۶۹–۸۶ | File layout ریشه‌ها و فایل‌های محافظت‌شده | BACKEND/FRONTEND/TOKENS/CONTRACT/LAUNCHER/PROTECTED |
| ۸۹–۱۵۸ | ۱۷ تابع مسیر فایل | نگاشت مفهوم→مسیر مطلق در پروژهٔ خروجی |
| ۱۶۱–۱۸۵ | `_SQL_RULES` | ۱۴ قاعدهٔ remap |
| ۱۸۸–۱۹۵ | `Remap` | حامل remap + changed |
| ۱۹۸–۲۱۲ | `remap_sql` | تطبیق + fallback TEXT |
| ۲۱۵–۲۲۶ | `COLUMN_TYPES` | logical→SQLAlchemy |
| ۲۲۹–۲۳۹ | `primary_key_clause` | تلهٔ BIGINT PK |
| ۲۴۲–۴۹۲ | سربرگ + `RULES` (۲۱ قاعده) | قراردادهای prompt (جدول کامل در بخش ۴) |
| ۴۹۵–۵۱۳ | سربرگ Bootstrap + `Step` | شِمای گام bootstrap |
| ۵۱۶–۶۳۱ | کامنت + `BOOTSTRAP` (۱۱ گام) | کف ثابت پروژه — README(۵۲۰)، requirements(۵۲۹: pin دقیق، Flask/Flask-Cors/SQLAlchemy)، config.py(۵۳۷: بدون secret literal، Config class)، app.py(۵۴۵: factory create_app، CORS محدود به localhost:5173، teardown، register_blueprints)، extensions.py(۵۵۶: engine/Base/SessionLocal، PRAGMA foreign_keys=ON)، package.json(۵۶۶: بدون CSS framework، نسخهٔ دقیق)، index.html(۵۷۴: lang، #root)، vite.config.js(۵۸۱: proxy /api→5000، port 5173)، main.jsx(۵۹۰: tokens.css اول، router آینده، StrictMode؛ reads const:tokens)، tokens.css(۶۰۱: تنها جای مجاز literal رنگ؛ writes const:tokens؛ ramp رنگ/spacing≥۶/type≥۵/focus-visible)، contract.md(۶۱۵: ۱۳ کامپوننت پایهٔ حداقل با propها/stateها؛ writes const:ui_contract) |
| ۶۳۳–۶۳۸ | `PROVIDED` | وعدهٔ وجود فایل‌ها برای import بدون وابستگی |
| ۶۴۰–۶۴۷ | `BASE_COMPONENTS` | ۲۸ کامپوننت پایه |
| ۶۵۰–۶۵۹ | `describe()` | نمای ثبت‌شده در program.json |

پوشش: خط ۱ تا ۶۵۹ کامل — هیچ بازه‌ای حذف نشده است.

## ۷) بازبینی سخت‌گیرانه

- **خط ۵۵۱ — CORS هاردکد به `http://localhost:5173`:** گام app.py «CORS restricted to http://localhost:{FRONTEND_PORT}» می‌خواهد؛ سایت publish‌شدهٔ واقعی (روی output origin 5200–5299 یا domain) از این CORS محروم می‌ماند مگر دستی تغییر — در مود standard خروجی React با build استاتیک از همان origin سرو می‌شود و CORS اثر ندارد، ولی dev server به آن وابسته است. قرارداد dev-first؛ سند نشده که production فرق دارد.
- **خط ۵۳۱–۵۳۶ — requirements بدون lock:** must_include «exact versions، not ranges» است ولی تولیدشده مدل است؛ پذیرش نسخهٔ pin واقعی تست نمی‌شود (assertions فقط Flask/Flask-Cors/SQLAlchemy). ریسک reproducibility قبول‌شده.
- **خط ۲۱۷–۲۲۶ — `datetime→String` در SQLAlchemy:** تصمیم آگاهانه (مطابق schema) ولی معنای «String، نه DateTime» فقط در RULES.model هست؛ اگر مدل‌نویس با DateTime بنویسد، تست استاتیک assertion آن را نمی‌گیرد (assertions مدل فقط class/tablename/table را دارند) — گیت ضعیف روی همین قرارداد.
- **خط ۶۵۵–۶۵۸ — describe بدون depth:** `describe()` عمق‌آگاه نیست؛ برای quick هیچ فایلی از frontend ساخته نمی‌شود ولی `target.frozen` همچنان فایل‌های فرانت را می‌شناسد — سازگار (فریز روی فایل‌های ناموجود بی‌اثر است) ولی خوانندهٔ program.json ممکن است فکر کند فرانت وجود دارد.
- **خط ۶۴۲–۶۴۷ — BASE_COMPONENTS و contract:** فهرست ۲۸تایی با must_include قرارداد (۱۳ کامپوننت) هم‌راستاست اما هم‌پوشان نیست (Radio/Switch/Toast/… در contract حداقلی نیستند ولی در frozenset هستند) — کامپوننتی که صفحه نام ببرد ولی قرارداد متنش را نداشته باشد، سؤال بی‌پاسخ برای مدل (prompt به contract فریزشده ارجاع دارد که آن را تعریف نکرده). ریسک جزئی کیفیت.
- **خط ۴۹ — fallback "unnamed":** دو نام نرمالایز نشدهٔ متفاوت ممکن است هر دو "unnamed" شوند و در compiler (`_token` جداگانه) تداخل ساخته شود — ولی `_token` خودش هم همان fallback دارد؛ تداخل با CompileError گرفته می‌شود، پس ایمن ولی پیام خطا می‌تواند گمراه‌کننده باشد.
- **`slug` فقط `m_` را می‌برد (۶۲):** پیشوندهای دیگر (مثلاً `admin_`) باقی می‌مانند؛ اگر intake/blueprint نام ماژول را با پیشوند دیگری بدهد، مسیر روت‌ها پیشونددار می‌شود — ناسازگاری ظریف با «مسیر دقیق blueprint» در RULES.router.
- **TODO/FIXME:** یافت نشد. ریسک امنیتی: `serve.py` در PROTECTED است — لانچر قابل دستکاری توسط repair نیست (جلوگیری از اجرای کد مخرب از مسیر repair).

## ۸) اتصال‌ها

- **چه چیزی آن را import/فراخوانی می‌کند (Grep):** `engine/profiles/__init__.py` (کشف/DEFAULT — نام با `profiles.get("flask-react-sqlite")`)، `engine/compiler_engine.py` (فراخوانی ~۲۰ نماد: BOOTSTRAP، RULES، متدهای مسیر، remap_sql، pascal/slug، BASE_COMPONENTS، describe، FRONTEND/BACKEND)، `modules/toolchain.py` (PROFILE ثابت‌ها برای build/install/publish و serve.py)، `modules/repair.py`/`runtime` (PROTECTED_FILES/LAUNCHER_FILE)، `tests/test_compiler.py`/`test_profile*` (assertions مسیرها و remap).
- **این فایل چه چیزی را فراخوانی می‌کند:** فقط stdlib؛ هیچ import بین‌ماژولی ندارد — عمداً «جزیرهٔ دانش فناوری» است تا پروفایل دوم فقط یک فایل جدید باشد نه rewrite (docstring خط ۶–۸).

## ۹) بستهٔ واقعی primitiveها (بسته‌شدن CMP-UI-001 — PR #54)

قرارداد UI هر screen را به import از `frontend/src/ui/` ملزم می‌کرد ولی bootstrap فقط `contract.md` می‌نوشت — ۲۸ primitive نام‌برده، صفر فایل jsx. اکنون پروفایل خودِ پکیج را سوار است: `ui_primitive_sources()` (پس از `BASE_COMPONENTS`) منبع قطعی ۲۸ primitive + `index.js` (barrel) + `manifest.json` (دوقلوی ماشین‌خوان contract با name/file/purpose) را می‌سازد؛ همهٔ نویسندگی با موتور است نه مدل، قطعی و بدون drift. ثابت‌های تازه: `UI_DIR`/`UI_INDEX_FILE`/`UI_MANIFEST_FILE`/`PRIMITIVE_FILES`؛ `PROTECTED_FILES` از ۳ به ۳۳ گسترش یافت (پکیج frozen است — نه live_edit می‌تواند hot-deploy کند نه repair بازتألیف). `EMIT_UI_CONTRACT` اکنون `const:ui_primitives` را هم می‌نویسد (یک نویسندهٔ designated در `isa.CONST_OWNER`). حفاظت پیشوند پکیج در `isa.check_protection` است و گیت import-resolution در `executor._missing_ui_imports` — پراب‌ها در `tests/test_cmp_ui_001.py` (۱۲ پروب).
