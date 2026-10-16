# مستند کامل فایل `src/lazarus/engine/reference_rom.py`
> تولیدشده در بازبینی عمیق ۴-عاملی LAZARUS · commit 00c699e · tag v5.13.3 · 2026-10-16

## ۱) شناسنامه

| ویژگی | مقدار |
|---|---|
| مسیر نسبی | `src/lazarus/engine/reference_rom.py` |
| تعداد خطوط واقعی | ۱۱۸۱ خط (+ سطر پایانی؛ لیست مرجع: ۱۱۸۰) |
| نوع فایل | Python — فیکسچر دادهٔ دست‌نویس (Reference ROM) |
| جایگاه در پکیج | انتهای زنجیرهٔ engine؛ فیکسچر کامل و معتبرِ blueprint برای کامپایلر/اسمبلر/تست‌ها بدون هیچ کال API |
| نقش یک‌خطی | یک طراحی کامل «بلاگ دو-ماژوله به نام Quill» — ۲۰ کلاس، ۴ جدول، ۱۳ endpoint، ۴ صفحه، ۱ یوزکیس — با سه تلهٔ آزمایشی عمدی (دو حلقهٔ وابستگی، وراثت، شکاف‌های پوشش admin و تعارض stack) که `blueprint()` نسخهٔ deep-copy تازه می‌دهد |

## ۲) جایگاه در معماری

docstring (خط ۱–۴۰) دلیل وجودش را کامل می‌گوید: کامپایلر نمی‌تواند با blueprintهای واقعی توسعه یابد — سهمیهٔ free-tier در مرحلهٔ ۴ مرده بود و `test_output/blueprint_01.json` کلاس داشت اما نه جدول/endpoint/صفحه/یوزکیس؛ «اجرای کامپایلر روی آن شاید یک‌سوم selectorها را می‌پیمود و هیچ‌کدام از جالب‌ها را نه»؛ منتظر reset سهمیه یعنی منتظر دانستن اینکه «آیا اصلاً کار می‌کند». پس این ماژول طراحی را دستی hard-code می‌کند؛ «عمداً boring»؛ تنها کارش **کامل بودن** است: هر فیلدی که validator می‌بیند مقدار واقعی دارد تا `validate()` صفر خطا بدهد و کامپایلر همان شکل را ببیند که یک build زندهٔ تمام‌شده می‌دهد. مصرف‌کنندگان: `compiler_runner.py` (فلگ `--reference` و fallback `_blueprint_for`)، `tests/conftest.py`، و شش فایل تست (isa_contract، program_determinism، blueprint_split، blueprint_quick، quick_mode، …). هیچ بخش runtime محصولی به آن وابسته نیست — اگر فردا حذف شود سایت کار می‌کند؛ فقط ابزار توسعه/تست می‌شکند (این سرنوشتِ تسک T7.9 بود که تصمیم مالک بر ماندن شد — `prompts/agent-B-phase2.md` ج۷/ج۸).

## ۳) وابستگی‌ها

| واردشده | از کجا | برای چه |
|---|---|---|
| `copy` | stdlib (خط ۴۴) | `copy.deepcopy` در `blueprint()` — ایزولهٔ هر فراخوان از جهش‌های تست قبلی |
| `blueprint_engine` (فقط در `__main__`) | `.` (خط ۱۶۸، import تأخیری داخل بلوک) | فراخوانی `blueprint_engine.validate` برای self-check اجرای مستقیم |

## ۴) ثابت‌ها و متغیرهای سطح ماژول

| نام | نوع | مقدار/محتوا | نقش |
|---|---|---|---|
| docstring (خط ۱–۴۰) | str | شرح سه تلهٔ عمدی + منطق stack-conflict | سند طراحی فیکسچر |
| `_CONTEXT` (خط ۱۲۴–۱۷۶) | dict | طراحی زمینه: project_name="Quill"، project_type="blog"، one_liner بلاگ تک-نویسنده با پنل admin، **stack اعلامی عمداً بیرونی** (`frontend: Next.js`, `backend: Node.js`, `database: PostgreSQL`, `hosting: Vercel` — کامنت ۱۲۹–۱۳۰: «کامپایلر موظف است رد کند و بگوید که رد کرد»)، ۲ actor (visitor/admin)، ۵ capability (cap_browse/cap_comment/cap_write/cap_moderate/cap_organise با source_ids fr1..fr5)، ۲ constraint، ۲ out_of_scope، ۲ quality_attributes (دسترس‌پذیری کیبورد؛ رندر زیر 300ms) | ورودی مرحلهٔ context برای کامپایلر |
| `_ARCHITECTURE` (خط ۱۷۹–۲۱۲) | dict | style="layered monolith"؛ ۴ لایه presentation→application→domain←infrastructure با depends_on؛ ۲ ماژول: `m_content` (Posts/categories/comments) با depends_on=["m_auth"] و `m_auth` (Access) بدون وابستگی؛ layer_span هر دو = ۴ لایه | مرحلهٔ ۲ |
| `_ENUMS` (خط ۲۱۵–۲۲۴) | list[dict] | یک enum `PostStatus`: draft/published/archived با توضیح هر مقدار | نوع enum برای attribute `status` |
| `_CATEGORY` (۲۳۰–۲۶۰) | dict (کلاس entity) | ۶ attribute (id uuid primaryKey، name، slug unique، description nullable، created_at، updated_at)؛ رابطهٔ association به Post 0..*؛ ۲ متد rename/assign_slug (raise ConflictError) | entity Category |
| `_POST` (۲۶۲–۳۰۴) | dict | ۱۰ attribute (uuid/title/slug/body text/status PostStatus default draft/category_id/author_id/published_at nullable/created_at/updated_at)؛ رابطه‌ها: association به Category 1..1 + **composition به Comment 0..* (نیمهٔ اول حلقهٔ مدل عمدی، خط ۲۸۳–۲۸۵)**؛ ۳ متد publish (raise ValidationError)/unpublish/attach_comment | entity Post |
| `_COMMENT` (۳۰۶–۳۳۳) | dict | ۶ attribute؛ **association به Post 1..1 (نیمهٔ دوم حلقهٔ مدل، ۳۱۹–۳۲۲)**؛ ۲ متد approve/reject | entity Comment |
| `_ACCOUNT` (۳۳۵–۳۶۰) | dict | ۵ attribute (email unique، password_hash «هش؛ متن خام هرگز ذخیره نمی‌شود»، display_name، …)؛ ۲ متد verify_password (خروجی bool، بدون تغییر وضعیت)/change_password (pre: ≥۱۲ کاراکتر) | entity Account |
| `_BASE_REPOSITORY` (۳۶۹–۳۹۱) | dict | والد وراثت؛ ۳ متد get/save/delete با effects مربوط به SQL | نقطهٔ اتکای وراثت |
| `_CATEGORY_REPOSITORY` (۳۹۳–۴۱۸) | dict | extends="BaseRepository"؛ ۴ متد list_all/by_slug/save (calls BaseRepository.save)/remove (raise ConflictError) | فرزند ۱ |
| `_POST_REPOSITORY` (۴۲۰–۴۵۱) | dict | extends؛ ۵ متد list_published (pre: limit 1..100)/by_slug/by_category/save/remove | فرزند ۲ |
| `_COMMENT_REPOSITORY` (۴۵۳–۴۷۳) | dict | extends؛ ۳ متد list_for_post/count_for_post/save | فرزند ۳ |
| `_ACCOUNT_REPOSITORY` (۴۷۵–۴۹۱) | dict | extends؛ ۲ متد by_email/save | فرزند ۴ |
| `_SLUG_MAKER` (۵۰۰–۵۱۶) | dict | stereotype util؛ ۲ متد static: slugify/unique | ابزار سادهٔ تست inheritance-خالی |
| `_CATEGORY_SERVICE` (۵۱۸–۵۴۸) | dict | ۴ متد list/create (calls SlugMaker.slugify + CategoryRepository.save)/rename (calls Category.rename)/remove | سرویس |
| `_POST_SERVICE` (۵۵۰–۶۰۵) | dict | ۶ متد؛ **دو لبهٔ حلقهٔ سرویس: `read` ← calls CommentService.list_for_post (خط ۵۶۵–۵۶۶) و `remove` ← calls CommentService.purge_for_post (۶۰۱–۶۰۲)** | سرویس با وابستگی متقابل |
| `_COMMENT_SERVICE` (۶۰۷–۶۴۱) | dict | ۴ متد؛ **لبهٔ بازگشتی: `create` ← calls PostService.read (۶۲۵–۶۲۶)**؛ approve/purge_for_post | سرویس متقابل |
| `_ACCOUNT_SERVICE` (۶۴۳–۶۶۴) | dict | ۳ متد authenticate (raise PermissionError)/issue_session/end_session | سرویس auth |
| `_POST_SCHEMA` (۶۷۰–۶۸۵) / `_COMMENT_SCHEMA` (۶۸۷–۷۰۳) | dict×۲ | stereotype dto؛ to_dict (post: «فیلد داخلی در خروجی نیست»؛ comment: «فلگ moderation هرگز در خروجی نیست»)/from_payload (raise ValidationError) | DTOها |
| `_POST_CONTROLLER` (۷۰۵–۷۳۵) | dict | ۵ متد index/show/create/update/destroy با زنجیرهٔ calls صحیح (Schema+Service) | controller Post |
| `_COMMENT_CONTROLLER` (۷۳۷–۷۵۲) | dict | ۲ متد index/create | controller Comment |
| `_CATEGORY_CONTROLLER` (۷۵۴–۷۷۴) | dict | ۴ متد index/create/update/destroy | controller Category |
| `_AUTH_CONTROLLER` (۷۷۶–۷۸۸) | dict | ۲ متد login/logout | controller Auth |
| `_CLASSES` (۷۹۱–۸۰۰) | list[dict] | ترتیب: ۴ entity، ۵ repository، SlugMaker، ۴ service، ۲ dto، ۴ controller = **۲۰ کلاس** | بدنهٔ `classes` |
| `_TABLES` (۸۰۹–۸۹۶) | list[dict] | ۴ جدول با انواع PostgreSQL عمدی (کامنت ۸۰۵–۸۰۶: «پروفایل مقصد باید هرکدام را remap کند و هر remap باید در program.overrides دیده شود»): `categories` (UUID/VARCHAR/TIMESTAMP؛ index unique slug)، `accounts` (email RFC 5322)، `posts` (۲ FK به categories.id و accounts.id با on_delete RESTRICT؛ ۲ index؛ validationهای status/published_at)، `comments` (FK به posts.id با CASCADE) | مرحلهٔ tables |
| `_ENDPOINTS` (۹۲۷–۱۰۱۴) | list[dict] | **۱۳ endpoint** با helper `_ep`/`_f`: ۵ پست (GET list، GET show، POST/PUT/DELETE admin)، ۴ دسته (GET/POST/PUT/DELETE)، ۲ کامنت (GET public، POST public)، ۲ auth (login/logout)؛ هرکدام request fields/response/status_codes؛ **کامنت ۹۰۱–۹۰۲: Post و Category همهٔ فعل‌های نوشتن را دارند؛ Comment و Account ندارند و «چک پوشش admin باید متوجه شود»** | مرحلهٔ api + شکاف عمدی |
| `_SCREENS` (۱۰۲۳–۱۰۷۶) | list[dict] | ۴ صفحه: scr_home (`/`، components: PostCard/CategoryFilter/Pagination)، scr_post (`/posts/:slug`، سه کال)، scr_admin_login (`/admin/login`، **components عمداً لیستِ object است نه string — کامنت ۱۰۵۴–۱۰۵۷: مرحلهٔ ۸ معمولاً رشته می‌گیرد ولی نه همیشه و کامپایلر باید شکل دیگر را بدون ازخوددرآوردن تحمل کند**)، scr_admin_posts (`/admin/posts`، ۴ کال)؛ کامنت ۱۰۱۹–۱۰۲۰: رشته‌های calls باید دقیقاً method+path endpoint باشند وگرنه کامپایلر نمی‌تواند تشخیص دهد صفحه به چه endpointهایی نیاز دارد | مرحلهٔ ui |
| `_USE_CASES` (۱۰۸۲–۱۱۲۵) | list[dict] | یک یوزکیس `uc_publish_post` متصل به cap_write؛ ۵ گام main_flow با calls واقعی (PostController.update → PostService.publish → Post.publish → PostRepository.save → PostSchema.to_dict)؛ ۲ alternate_flows (بدون بدن ← خطای اعتبارسنجی؛ session منقضی ← ۴۰۱)؛ ۲ postcondition | مرحلهٔ use_cases |

## ۵) کلاس‌ها و توابع

### `_p(name, type_, description, *, required=True, default=None) -> dict` — خطوط ۵۵–۵۹
یک ورودی متد: `{name, type, description, required, default}`.
### `_m(name, description, *, inputs=(), output=("void",""), calls=(), raises=(), pre=(), post=(), effects=(), static=False, visibility="public") -> dict` — خطوط ۶۲–۷۸
یک متد با قرارداد کامل: `{name, visibility, is_static, description, inputs, output:{type,description}, raises:[{type,when}], preconditions, postconditions, side_effects, calls}` — کامنت ۵۰–۵۲: قرارداد کاملِ دست‌نویس «نُه خط نقطه‌گذاری برای یک متد» است؛ این سه هلپر تعریف کلاس را شبیه خودِ طراحی می‌کنند.
### `_a(name, type_, description, *, nullable=False, constraints=(), default=None) -> dict` — خطوط ۸۱–۸۶
یک attribute با visibility پیش‌فرض private.
### `_r(kind, target, multiplicity, description) -> dict` — خطوط ۸۹–۹۲
یک رابطه.
### `_c(class_id, module, layer, stereotype, purpose, *, extends=None, attributes=(), relationships=(), methods=()) -> dict` — خطوط ۹۵–۱۱۰
یک کلاس کامل: `{id, name, module, layer, stereotype, purpose, extends, implements:[], attributes, relationships, methods}`.
### `_col(name, sql_type, description, *, pk=False, nullable=False, unique=False, default=None) -> dict` — خطوط ۱۱۳–۱۱۸
یک ستون جدول.
### `_ep(endpoint_id, method, path, purpose, auth, handler, *, module, request=None, response=("void",""), codes=()) -> dict` — خطوط ۹۰۵–۹۱۹
یک endpoint با `request:{fields}` و `status_codes:[{code,when}]`.
### `_f(name, type_, description, required=True) -> dict` — خطوط ۹۲۲–۹۲۴
یک فیلد درخواست endpoint.
### `blueprint() -> dict` — خطوط ۱۱۳۱–۱۱۶۴
- **ورودی:** هیچ. **خروجی:** dict کامل blueprint رفرنس با schema_version=1؛ source (proposal_path="reference_rom.py"، proposal_score=100، built_at ثابت ۲۰۲۶-۰۱-۰۱)، progress.completed = ۱۰ کلید همهٔ مراحل (context/architecture/inventory/classes/methods/enums/tables/ui/api/use_cases)، failed={}\، calls_used=0؛ و بخش‌های _CONTEXT/_ARCHITECTURE/_ENUMS/_CLASSES/_TABLES/_SCREENS/_ENDPOINTS/_USE_CASES؛ validation = `{"status": "not run", ...}` (صادقانه: «ok» دست‌نویس ادعاست نه نتیجه — compiler_runner بعداً خودش validate می‌کند).
- **deep-copy هر بار** — docstring خط ۱۱۳۴–۱۳۳۶: «تست‌ها آنچه را که می‌گیرند جهش می‌دهند — نسخهٔ شکسته، stack override، کلاسِ حذف‌شده — و dict سطح-ماژول مشترک آن ویرایش‌ها را به تست بعد می‌برد: شکست شبح‌وار».

### بلوک `if __name__ == "__main__":` — خطوط ۱۱۶۷–۱۱۸۰ (self-check)
import تأخیری `blueprint_engine`؛ `validate(blueprint())`؛ چاپ شمارش‌ها (`N classes, N tables, N endpoints, N screens, N use cases`) و وضعیت/خطا/هشدار + هر issue با `[severity] unit: detail` — اجرای `python -m lazarus.engine.reference_rom` باید «0 errors» بدهد.

## ۶) پوشش ترتیبی فایل

| خطوط | چی هست | چرا |
|---|---|---|
| ۱–۴۰ | docstring طراحی فیکسچر + سه تلهٔ عمدی + stack-conflict | قرارداد مفهومی |
| ۴۲–۴۴ | `from __future__` + import copy | زیرساخت |
| ۴۸–۱۱۸ | هفت هلپر سازندهٔ dict (p/m/a/r/c/col) | خوانایی دادهٔ حجیم |
| ۱۲۱–۱۷۶ | `_CONTEXT` با stack تعارض‌دار | زمینهٔ طراحی |
| ۱۷۹–۲۱۲ | `_ARCHITECTURE` (۴ لایه، ۲ ماژول) | معماری |
| ۲۱۵–۲۲۴ | `_ENUMS` (PostStatus) | نوع lifecycle |
| ۲۲۷–۳۶۰ | چهار entity: Category/Post/Comment/Account (حلقهٔ مدل بین Post↔Comment) | دامنه |
| ۳۶۳–۴۹۱ | پنج repository (Base + ۴ فرزند extends) | تلهٔ وراثت |
| ۴۹۴–۶۶۴ | پنج سرویس (SlugMaker + Category/Post/Comment/Account — حلقهٔ سرویس Post↔Comment) | تلهٔ دوم |
| ۶۶۷–۷۸۸ | ۲ dto + ۴ controller | لایهٔ presentation/application |
| ۷۹۱–۸۰۰ | `_CLASSES` (۲۰ عضو) | تجمیع |
| ۸۰۳–۸۹۶ | `_TABLES` (۴ جدول PostgreSQL-سبک) | تلهٔ remap انواع |
| ۸۹۹–۱۰۱۴ | هلپر `_ep/_f` + `_ENDPOINTS` (۱۳) با شکاف عمدی Comment/Account | تلهٔ پوشش admin |
| ۱۰۱۷–۱۰۷۶ | `_SCREENS` (۴) با شکل components غیررایج در login | تلهٔ نرم‌دستی کامپایلر |
| ۱۰۷۹–۱۱۲۵ | `_USE_CASES` (۱) با گام‌های calls واقعی | صحت رزولوشن متد |
| ۱۱۲۸–۱۱۶۴ | `blueprint()` deep-copy + مونتاژ نهایی | API عمومی ماژول |
| ۱۱۶۷–۱۱۸۰ | self-check `__main__` | گیت ۰-خطای همیشگی |

## ۷) بازبینی سخت‌گیرانه

- **دو منبع حقیقت برای تعداد units (progress.completed در برابر grammar واقعی unit):** `completed` (خط ۱۱۴۸–۱۱۵۰) کلیدهای مرحله‌ای است ("classes"، "methods"…) نه کلیدهای unit واقعی (`class:Post`، `methods:Post:0`، `inventory:m_content`…). کامنت `session.py` («not the standard unit keys, and remaining_units() would …») همین را می‌گوید: اگر کسی روی رفرنس ROM resume/`remaining_units` اجرا کند عدد غلط می‌دهد. برای مصرف فعلی (کامپایلر و validate) بی‌ضرر؛ برای هر استفادهٔ resume-محور گمراه‌کننده — بدهی مستند در T7.9.
- **`proposal_score: 100` (خط ۱۱۴۴):** فرمت با proposal واقعی که audit.status رشته است ("approved") فرق دارد؛ blueprint_engine `source.proposal_score` را از `audit.status` می‌گیرد؛ یعنی ROM در این فیلد شکل متفاوتی دارد — مصرف‌کننده‌ای که انتظار رشته دارد باید تحمل کند (فعلاً فقط نمایشی).
- **`built_at` ثابت ۲۰۲۶-۰۱-۰۱ (خط ۱۱۴۵، ۱۱۵۳):** عمدی برای قطعیت (test_program_determinism به آن تکیه دارد)؛ نه باگ.
- **کاور ناقص عمدی admin (خط ۹۰۱–۹۰۲):** Account هیچ endpoint نوشتن ندارد؛ اگر چک پوشش admin در validate/gates نباشد این شکاف بی‌سروصدا می‌گذرد — اینجا «برنامهٔ تست» است، در کامپایلر `program.gaps` باید بگوید.
- **falsy `default=False` در `_col("approved", ..., default=False)` (خط ۸۸۵):** مقدار False در dict داده است نه بولین گارد؛ سالم.
- **هیچ نسخهٔ schema_version آینده‌دار:** مثل قالب blank، v1 ثابت است و مصرف‌کننده‌ای schema_version را نمی‌خواند؛ اگر اسکیما بغلتد این فیکسچر هم باید با آن بخزد.
- **TODO/ریسک امنیتی/کد مرده:** یافت نشد؛ password_hash «never stored» فقط توضیح قراردادی است — دادهٔ واقعی نیست.

## ۸) اتصال‌ها

**چه کسی این را می‌خواند/صدا می‌زند (Grep در src/ و tests/):**
- `src/lazarus/engine/compiler_runner.py` — import تأخیری در خط ۱۶۵ (fallback `_blueprint_for`) و خط ۲۹۲ (فلگ `--reference`؛ validate قبل از کامپایل با کامنت: «status: ok دست‌نویس ادعاست نه نتیجه»).
- `tests/conftest.py` — `reference_rom.blueprint()` (فیکسچر مشترک).
- `tests/test_isa_contract.py` — کامپایل رفرنس + `_declaration(util, ...)` برای قرارداد اسمبلر.
- `tests/test_program_determinism.py` — دو کامپایل پیاپی و مقایسهٔ قطعیت.
- `tests/test_blueprint_split.py`، `tests/test_blueprint_quick.py`، `tests/test_quick_mode.py` — مبنای مقایسهٔ مسیر quick/split و شکل schema.

**این چه چیزی را می‌خواند/صدا می‌زند:** فقط stdlib `copy`؛ در self-check `blueprint_engine.validate`. مفهومی به `blueprint_blank.json` (هم‌شکلِ schema) و `compiler_engine.compile_blueprint`/`blueprint_validate.validate` (تقاضاهایی که باید پاس کند). هیچ کال API — کل ارزشش آفلاین بودن است.
