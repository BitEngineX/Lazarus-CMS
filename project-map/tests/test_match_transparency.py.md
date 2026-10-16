# مستند کامل فایل `tests/test_match_transparency.py`

> تولیدشده در بازبینی عمیق ۴-عاملی LAZARUS · commit 00c699e · tag v5.13.3 · 2026-10-16

## ۱) شناسنامه

| ویژگی | مقدار |
|---|---|
| مسیر | `tests/test_match_transparency.py` |
| تعداد خطوط واقعی | ۱۷۶ (خط ۱ تا ۱۷۶) |
| حجم | ۸۵۱۶ بایت |
| نوع فایل | Python — ماژول تست pytest (بدون هیچ import از pytest) |
| جایگاه در پکیج | لایهٔ تست موتور کامپایل (`tests/`)؛ مستقیم روی توابع خصوصی `compiler_engine` و `assembler` از ناحیهٔ C کار می‌کند |
| نقش یک‌خطی | قفل‌کردن «شفافیت تطبیق»: هیچ‌چه blueprint می‌گوید نباید در راه پرامپت ناپدید شود — دو سکوتِ تاریخی (سقوط بی‌صدای call بی‌مقصد و حدس بی‌صدای role از نام کامپوننت) بسته شده‌اند |

docstring (۱–۱۶) دو سکوت را نام می‌برد: (۱) screen call بدون endpoint قبلاً در `_screen_endpoints` بی‌ردپا حذف می‌شد و صفحه مسیر API ساختگی می‌ساخت — «همان 404 که اولین build زنده با آن مرد»؛ اکنون compiler یک gap ثبت می‌کند، operand صفحه متن خام call را حمل می‌کند و screen ROM کال‌های برنامه‌ریزی‌شده را نشان می‌دهد (`_render_screen` قبلاً کلید `endpoints` را جست‌وجو می‌کرد که هیچ blueprintای نمی‌نوشت؛ فیلد واقعی `calls` است). (۲) حدسِ کلیدواژه‌ایِ نام کامپوننت (`Filter`/`List`/`Form`) قبلاً props را بی‌صدا تعیین می‌کرد؛ اکنون واژهٔ matchشده در خود contract، درست بالای props، اظهار می‌شود.

## ۲) جایگاه در معماری

این فایل در لایهٔ تست می‌ایستد و دو تولیدکنندهٔ متنِ پرامپتِ موتور را از پایین می‌آزماید: `_screen_endpoints` (compiler_engine.py:808-831) که کال‌های screen را به endpointهای واقعی تطبیق می‌دهد و توئِل `(found, unmatched)` برمی‌گرداند، و مسیرهای `_select_frontend`/`_select_admin` (compiler_engine.py:863/1013) که gap را در `Notes` ثبت و `unmatched_calls` را در operandهای `EMIT_PAGE`/`EMIT_ADMIN_PAGE` می‌گذارند (۹۵۴ و ۱۱۴۱)؛ به‌علاوه `_render_screen` (assembler.py:448-476) و `_component_contract` (assembler.py:587-677) که متن rom:screen و قرارداد props کامپوننت را می‌سازند. هیچ چیز از src این فایل را import نمی‌کند؛ با Grep، تنها مصرف‌کننده‌هایش pytest و سندهای پروژه‌مپ‌اند. قراردادهایی که مالکیت می‌کند: «gap + operand هر دو متن خام را حمل کنند»، «صفحهٔ کاملاً matchشده بی‌gap بماند»، «مسیر ادمین همان شفافیت مسیر visitor را داشته باشد» و «قرارداد کامپوننت حدسش را اظهار کند». اجرا بدون شبکه، بدون AI، کاملاً on-memory روی دیکشنری‌های blueprint است (فقط `profiles.get()` از دیسک پروفایل پیش‌فرض می‌خواند).

## ۳) وابستگی‌ها

| واردشده | از کجا | دقیقاً برای چه |
|---|---|---|
| `assembler` | `lazarus.engine` (خط ۱۸) | فراخوانی مستقیم توابع خصوصی `_render_screen` (۶۴، ۷۱) و `_component_contract` (۱۵۳، ۱۶۱، ۱۶۷، ۱۷۳) |
| `compiler_engine as ce` | `lazarus.engine` (خط ۱۹) | `_screen_endpoints` (۸۳)، `_select_frontend` (۹۶، ۱۰۹)، `_select_admin` (۱۳۱)، کلاس `Notes` (۹۳، ۱۰۶، ۱۱۸) |
| `profiles` | `lazarus.engine` (خط ۲۰) | `profiles.get()` (۹۲، ۱۰۵، ۱۱۷) — پروفایل پیش‌فرض برای `_select_frontend`/`_select_admin` |

نکته: `pytest` اصلاً import نشده — هیچ fixture، پارامتر یا مارکری وجود ندارد؛ سه تستِ `_select_*` به ترتیب ثابت اجرا می‌شوند و state مشترکی بین تست‌ها نیست.

## ۴) ثابت‌ها و متغیرهای سطح ماژول

| نام | نوع | مقدار/پیش‌فرض | نقش و اثر |
|---|---|---|---|
| (متغیر ماژولی) | — | — | **هیچ** — تنها تعریف‌های سطح ماژول دو helper و ده تابع تست است. تمام داده‌ها (blueprintها، `cases` در ۱۴۷–۱۵۱) داخل بدنهٔ توابع ساخته می‌شوند |

## ۵) کلاس‌ها و توابع

### ۵.۱ helperها (fixture در معنای گسترده — بدون دکوراتور)

| نام (خط) | امضا | نقش |
|---|---|---|
| `_blueprint` (۲۷–۳۹) | `(calls) -> dict` | یک blueprint مینیمال: `classes=[]`؛ یک screen با `id="scr_contact"`، `name="Contact"`، `route="/contact"`، `actor="visitor"`، `purpose="get in touch"`، `components=["ContactForm"]` و `calls=calls`؛ یک endpoint واقعی `ep_contact` با `POST /api/contact` و هندلر `ContactController.create`. هر دو کلید `ui` و `api` را می‌سازد تا `_endpoint_index` چیزی برای تطبیق داشته باشد |
| `_entity_blueprint` (۴۲–۵۲) | `(component, shows=None) -> dict` | یک entity `Post` (stereotype entity، module blog، attribute `title: string`) و یک screen `scr_posts` با همان کامپوننت؛ اگر `shows` داده شود کلید `shows` به screen اضافه می‌شود (برای roleهای نمایشی). کلید `api` ندارد — تعمداً مسیر بدون endpoint |

### ۵.۲ تست‌ها — گروه «screen ROM نام واقعی فیلد blueprint را می‌گوید» (۵۵–۷۳)

| نام (خط) | سناریو | گام‌ها | assertهای کلیدی | چه قراردادی قفل می‌شود |
|---|---|---|---|---|
| `test_the_screen_rom_shows_the_raw_calls` (۵۹) | متن rom:screen که پرامپت صفحه می‌خواند باید کال‌های خام را داشته باشد، وگرنه مدل فقط مسیرها را حدس می‌زند | `assembler._render_screen(_blueprint(["POST /api/contact"])["ui"]["screens"][0])` | `"Calls" in text`؛ `"POST /api/contact" in text` | `_render_screen` بلوک `Calls` را با کلید درست `calls` (نه `endpoints`) رندر می‌کند (assembler.py:462-464)؛ متن خام call تا پرامپت صفحه زنده می‌ماند |
| `test_a_screen_without_calls_renders_no_calls_block` (۷۰) | screen بی‌کال نباید بلوک Calls خالی/دروغ داشته باشد | همان با `_blueprint([])` | `"Calls" not in text` | قرارداد «سکوتِ درست»: بلوک فقط وقتی هست که محتوا هست (assembler.py:465: `node.get(key) or []` + رندر شرطی بلوک) |

### ۵.۳ تست‌ها — گروه «تطبیق، حل‌شده و حل‌نشده را جدا می‌کند» (۷۶–۱۳۸)

| نام (خط) | سناریو | گام‌ها | assertهای کلیدی | چه قراردادی قفل می‌شود |
|---|---|---|---|---|
| `test_matched_and_unmatched_calls_are_returned_separately` (۸۰) | چهار کال: یکی match، یکی مسیر اشتباه، یکی garbage، یکی تکرار | `ce._screen_endpoints(bp, bp["ui"]["screens"][0])` با calls `["POST /api/contact", "GET /api/missing", "nonsense", "POST /api/contact"]` | `[e["id"] for e in found] == ["ep_contact"]` (dedup)؛ `unmatched == ["GET /api/missing", "nonsense"]` (به ترتیب، با متن خام) | توئِل خروجی `_screen_endpoints`: found dedup و فقط endpointهای واقعی؛ unmatched متن خام و مرتب (compiler_engine.py:827-830) — audit trail نباید چیزهایی را جا بیندازد یا تغییر شکل دهد |
| `test_an_unmatched_call_becomes_a_gap_and_an_operand` (۸۹) | «سکوت C2»: call بی‌مقصد باید هم gap برای مالک باشد هم operand برای پرامپت صفحه | `profile=profiles.get()`؛ `notes=ce.Notes()`؛ bp با `["POST /api/contact", "POST /api/ghost"]`؛ `ce._select_frontend(bp, profile, notes)`؛ `page = next(d for d in drafts if d["op"]=="EMIT_PAGE")` | `page["operands"]["unmatched_calls"] == ["POST /api/ghost"]`؛ `any(g["where"]=="screen.scr_contact" and "POST /api/ghost" in g["what"] for g in notes.gaps)` | قرارداد دوقلو: operand `unmatched_calls` در EMIT_PAGE (compiler_engine.py:954) و gap با الگوی `screen.<screen-id>` + متن خام در `what` — هیچ‌چیز بی‌ردپا حذف نمی‌شود |
| `test_a_fully_matched_screen_stays_clean` (۱۰۴) | صفحهٔ کاملاً matchشده نباید gap یا operand اضافه بسازد | همان setup با فقط `["POST /api/contact"]` | `"unmatched_calls" not in page["operands"]`؛ `notes.gaps == []` | کلید operand فقط مشروط به unmatched (۱۹۵۴: `**({...} if unmatched else {})`) — غیبت نشانهٔ سلامت است، نه دادهٔ خالی |
| `test_an_admin_screen_reports_its_own_unmatched_calls` (۱۱۶) | مسیر ادمین هم همان شفافیت را دارد | bp با `["POST /api/ghost"]`؛ screen به `scr_admin_dash`/`Admin Dashboard`/`actor: admin`/بدون components تغییر می‌کند؛ entity `Post` + `data_model.tables` (جدول `posts` متصل به `Post`) تا `_select_admin` اجرا شود (کامنت ۱۲۴)؛ `ce._select_admin(bp, profile, notes)`؛ انتخاب draft `EMIT_ADMIN_PAGE` که `operands["screen"]=="scr_admin_dash"` است (صفحهٔ fallback که حلقهٔ entity ادعا نکرد — کامنت ۱۳۲–۱۳۳) | `page["operands"]["unmatched_calls"] == ["POST /api/ghost"]`؛ `any(g["where"]=="admin.scr_admin_dash" for g in notes.gaps)` | قرارداد مسیر admin: operand در EMIT_ADMIN_PAGE (compiler_engine.py:1141) و الگوی gap `admin.<screen-id>` — شفافیت visitor-محور به مسیر ادمین سرایت کرده |

### ۵.۴ تست‌ها — گروه «قرارداد، حدسی که کرده را اظهار می‌کند» (۱۴۱–۱۷۶)

| نام (خط) | سناریو | گام‌ها | assertهای کلیدی | چه قراردادی قفل می‌شود |
|---|---|---|---|---|
| `test_the_contract_states_the_role_the_name_matched` (۱۴۵) | هر خانوادهٔ کلیدواژه با واژهٔ منفجرشده در متن | حلقه روی ۵ case (۱۴۷–۱۵۱): `("CategoryFilter","Role: filter",'matched "Filter"')`، `("PostList","Role: list",'matched "List"')`، `("PostTable","Role: list",'matched "Table"')`، `("PostForm","Role: form",'matched "Form"')`، `("PostCard","Role: single item","")`؛ هر بار `assembler._component_contract(component, _entity_blueprint(component, shows="Post"))` | `role in text` برای هر پنج؛ `detail in text` فقط وقتی detail خالی نیست | متن `Role:` + پرانتز `matched "X" in the name` (assembler.py:618-620)؛ `Table` هم به خانوادهٔ list می‌رسد؛ `PostCard` بدون ادعای match به single item می‌رود — حدس باید قابل‌انکار باشد |
| `test_the_filter_keyword_wins_over_the_list_keyword` (۱۶۰) | تقدم خانواده‌ها | `_component_contract("PostListFilter", ...)` | `"Role: filter" in text` | ترتیب خانواده‌ها در `_component_role` (assembler.py:578-580: filter قبل از list) — «فیلتر فرم نیست» (کامنت ۶۱۲–۶۱۵)؛ نام دوکلیدواره‌ای به filter می‌رسد نه list |
| `test_a_formless_component_without_an_entity_says_so` (۱۶۶) | کامپوننت فرم‌گونه بدون entity صادقانه بگوید | `_component_contract("LeadEditor", _entity_blueprint("LeadEditor"))` (بدون shows) | متن دقیق `'Role: form (matched "Editor" in the name; no entity matched)'` | شاخهٔ بدون-entity فرم‌گونه (assembler.py:659-667): role صادق + حداقل props `onSubmit`/`busy` — گول «بدون prop» نمی‌خورد |
| `test_a_presentational_component_without_an_entity_says_so` (۱۷۲) | کامپوننت تزئینی بدون entity و بدون کلیدواژه | `_component_contract("HeroBanner", ...)` | `"Role: presentational (no entity and no name keyword matched)" in text`؛ `"(none derived)" in text` | شاخهٔ نهایی (assembler.py:668-675): «gap صادقانه بهتر از props حدسی است» — prop ساختگی `(none derived)` با توضیح «فقط presentational» |

## ۶) پوشش ترتیبی فایل

| خطوط | چه چیزی هست | چرا لازم است |
|---|---|---|
| ۱–۱۶ | docstring ماژول | قصهٔ دو سکوت: 404 اولین build زنده + کلید `endpoints` نانوشتنی؛ فلسفهٔ شفافیت |
| ۱۸–۲۰ | سه import از `lazarus.engine` | هدف‌های آزمون: assembler/compiler_engine/profiles |
| ۲۳–۲۵ | بنر Fixtures | مرز بصری |
| ۲۷–۳۹ | `_blueprint` | سازندهٔ blueprint با یک endpoint واقعی و calls پارامتری |
| ۴۲–۵۲ | `_entity_blueprint` | سازندهٔ blueprint entity-محور برای قرارداد کامپوننت |
| ۵۵–۵۷ | بنر «screen ROM speaks the blueprint's real field name» | گروه ۱ |
| ۵۹–۶۷ | تست نمایش raw calls | رندر بلوک Calls با فیلد `calls` |
| ۷۰–۷۳ | تست نبودن بلوک Calls خالی | سکوتِ درست |
| ۷۶–۷۸ | بنر «Matching separates resolved from unresolved» | گروه ۲ |
| ۸۰–۸۶ | تست جداسازی found/unmatched | توئِل `_screen_endpoints` + dedup |
| ۸۹–۱۰۱ | تست gap+operand | قرارداد دوقلوی C2 با الگوی `screen.<id>` |
| ۱۰۴–۱۱۳ | تست صفحهٔ پاک | مشروط‌بودن کلید + نبود gap |
| ۱۱۶–۱۳۸ | تست مسیر ادمین | EMIT_ADMIN_PAGE + الگوی `admin.<id>`؛ نیاز به جدول پشت entity (۱۲۴–۱۲۹) |
| ۱۴۱–۱۴۳ | بنر «The contract states the guess» | گروه ۳ |
| ۱۴۵–۱۵۷ | تست ۵ خانوادهٔ کلیدواژه | ماتریس role/word |
| ۱۶۰–۱۶۳ | تست تقدم filter بر list | ترتیب `_component_role` |
| ۱۶۶–۱۶۹ | تست form بدون entity | متن دقیق شاخهٔ form-less |
| ۱۷۲–۱۷۶ | تست presentational بدون entity | متن دقیق + `(none derived)` |

پوشش ۱ تا ۱۷۶ بدون شکاف.

## ۷) بازبینی سخت‌گیرانه

1. **خط ۱۲۳ (کد مرده):** `bp["ui"]["screens"][0]["calls"] = ["POST /api/ghost"]` — `_blueprint(["POST /api/ghost"])` در ۱۱۹ همان مقدار را گذاشته؛ این انتساب هیچ‌چیز را تغییر نمی‌دهد و فقط خواننده را گمراه می‌کند که شاید تغییری رخ داده باشد.
2. **خط ۱۳۸ (تقارن ناقص با قرینه):** assert گپ ادمین فقط `where` را می‌سنجد؛ متن `what` (مثل «POST /api/ghost» در نسخهٔ فرانت، خط ۱۰۰–۱۰۱) قفل نشده — اگر مسیر admin متن خام را از گپ حذف کند، این تست سبز می‌ماند.
3. **خطوط ۹۶–۹۷ و ۱۳۴–۱۳۵ (انتخاب first-match):** `next(d for d in drafts if ...)` اولین draft منطبق را می‌گیرد؛ اگر `_select_frontend`/`_select_admin` روزی چند `EMIT_PAGE` برای یک screen بسازند یا ترتیب drafts عوض شود، تست بی‌سروصدا هدف دیگری را می‌سنجد (بدون assert بر تعداد drafts).
4. **خط ۹۲/۱۰۵/۱۱۷ (وابستگی به پروفایل پیش‌فرض):** `profiles.get()` پروفایل DEFAULT را از دیسک می‌خواند؛ رفتار `_select_frontend` (مثلاً فریزِ `BASE_COMPONENTS` و اینکه `ContactForm` جزو پایه‌ها نیست) به محتوای پروفایل پیش‌فرض گره است — تغییر پروفایل بدون تغییر این تست‌ها ممکن است نتایج را جابه‌جا کند.
5. **کوپلینگ white-box:** پنج تابع خصوصی (`_screen_endpoints`، `_select_frontend`، `_select_admin`، `_render_screen`، `_component_contract`) مستقیم صدا زده می‌شوند؛ هر rename داخلی سوت را می‌شکند حتی اگر رفتار بیرونی ثابت بماند — انتخاب آگاهانه برای قفل جزئیات پرامپت، اما هزینهٔ refactor دارد.
6. **خط ۱۵۱ (case بدون detail):** برای `PostCard` فقط `"Role: single item"` سنجیده می‌شود؛ غیبتِ پرانتز `matched "..."` قفل نشده (اگر کد برای single-item هم پرانتز اضافه کند، تست نمی‌گیرد).
7. TODO / کد مردهٔ دیگر / ریسک امنیتی: **یافت نشد** (تست خالص، بدون IO شبکه؛ تنها دیسک‌خوانی: پروفایل پیش‌فرض).

## ۸) اتصال‌ها

**چه چیزهایی این فایل را مصرف می‌کنند؟** با Grep در `src/` و `tests/`: هیچ فایلی `test_match_transparency` را import یا ارجاع نمی‌کند؛ اجرا از طریق جمع‌آوری pytest. ارجاع متنی فقط در مستندات پروژه‌مپ (`assembler.py.md`، `compiler_engine.py.md`، `profiles/__init__.py.md`) است.

**این فایل چه چیزهایی را مصرف می‌کند؟**
- `src/lazarus/engine/compiler_engine.py` — `Notes` (۳۷۲؛ ثبت `gaps`)، `_screen_endpoints` (۸۰۸–۸۳۱؛ توئِل found/unmatched)، `_select_frontend` (۸۶۳+؛ گپ ۹۳۸–۹۴۱ و operand ۹۵۴)، `_select_admin` (۱۰۱۳+؛ operand در ۱۱۴۱)، به‌طور غیرمستقیم `_endpoint_index`/`_CALL_RE` برای تطبیق.
- `src/lazarus/engine/assembler.py` — `_render_screen` (۴۴۸–۴۷۶؛ بلوک Calls در ۴۶۲–۴۷۴)، `_component_contract` (۵۸۷–۶۷۷)، و پشت آن `_component_role` (۵۶۹–۵۸۴) و `_screens_using`/`_entity_for`.
- `src/lazarus/engine/profiles/__init__.py` — `get()` (۳۳) با DEFAULT برای `_select_frontend`/`_select_admin`.
- قراردادهای صلیبی قفل‌شده: compiler_engine.py:954 و :1141 (شرط `unmatched_calls`)، compiler_engine.py:938-941 (ثبت گپ)، assembler.py:619-620/661-662/671-674 (متن‌های Role که این تست‌ها رشته‌به‌رشته مقایسه می‌کنند).
