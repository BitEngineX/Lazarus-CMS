# مستند کامل فایل `src/lazarus/modules/quickbuild.py`

> تولیدشده در بازبینی عمیق ۴-عاملی LAZARUS · commit 00c699e · tag v5.13.3 · 2026-10-16

## ۱) شناسنامه

| ویژگی | مقدار |
|---|---|
| مسیر نسبی | `src/lazarus/modules/quickbuild.py` |
| تعداد خطوط واقعی | ۵۴۴ خط (`wc -l`)؛ پس از فیکس TDC-07 (تیم گیت، 2026-10-16): ۵ خط توضیح/محاسبهٔ `dir_attr` پیش از f-string اضافه شد |
| حجم | ۲۴٬۷۶۷ بایت (`stat -c %s`)؛ پیش از فیکس TDC-07: ۲۴٬۴۳۴ بایت |
| نوع فایل | Python ماژول (فقط توابع سطح ماژول؛ بدون کلاس) |
| جایگاه در پکیج | `lazarus.modules.quickbuild` — یکی از ماژول‌های عملیاتی لایهٔ `modules/` کنار `toolchain`، `runtime`، `repair`، `budget`، `live_edit` |
| نقش یک‌خطی | رندر سرورسایدِ سایت quick: ده قالب HTML ثابتِ قاعده‌محورِ بدون هیچ فراخوانی مدل، که خروجی‌شان را دقیقاً در `frontend/dist/` می‌نویسد تا `publish()` و مانتِ `serve.py` بدون تغییر کار کنند |

سطر نخست docstring خودش را چنین معرفی می‌کند: «The server-side rendered frontend for quick builds: ten templates, zero npm.» (خط ۲). این ماژول «اهرم دوم» Fast Mode در بخش build است (ارجاع docstring به `docs/fast-mode-spec.md` §3، lever two — خط ۴): به‌جای venv/pip/npm/Vite، ده قالب ثابتِ داخل wheel در زمان build رندر می‌شوند.

## ۲) جایگاه در معماری

این فایل ایستگاهِ رندرِ فرانت‌اند در مسیر quick build است: بعد از این‌که quick blueprint (<=12 واحد، Agent B) صفحه‌ها را نام‌گذاری کرد، `toolchain.quick_build` در گام اولِ خودش `quickbuild.render_site(project)` را صدا می‌زند (toolchain.py:405) و دیکشنری `{مسیر نسبی: html}` را با `Editor.overwrite` روی دیسک می‌نویسد (toolchain.py:406-408). مالکیتِ این ماژول دو چیز است: (۱) بستهٔ ده قالب page-archetype و انتخاب قالب با شواهد کلیدواژه‌ای خالص (`pick_template` — بدون مدل، بدون call)، و (۲) `catalog()` به‌عنوان «نقشهٔ machine-readable» همان ده قالب که واژگانِ blueprint سریع از روی آن واحد انتخاب می‌کند (docstring خط ۱۹-۲۲: «One owner, one vocabulary»). خروجی عمداً در همان `frontend/dist/` استاندارد می‌نشیند تا `publish()`، مانت `/` در `serve.py` و route پیش‌نمایش دست‌نخورده کار کنند (docstring خط ۹-۱۱)؛ API هم از همان origin سرو می‌شود و صفحه‌ها با URL نسبی fetch می‌کنند. رندر کاملاً قاعده‌محور و «no model calls» است (خط ۱۴) تا ۲۰-۵۰ دقیقهٔ نصبِ ناپایدار به چند میلی‌ثانیه رندر محلی تبدیل شود و بودجهٔ build باقی‌مانده صرف repair و runtime agent شود (خط ۱۵-۱۷). هر مقدار درون‌ریزی‌شده HTML-escape می‌شود چون داده‌ها از خروجی مدل (blueprint) می‌آیند (خط ۲۴-۲۶).

## ۳) وابستگی‌ها

| واردشده | از کجا | دقیقاً برای چه |
|---|---|---|
| `from __future__ import annotations` | stdlib (`__future__`) | خط ۲۹؛ فعال‌سازی annotations تأخیری برای امضاهای PEP 604 (`dict[str, dict]` و …) |
| `html` | stdlib | خط ۳۱؛ فقط `html.escape(str, quote=True)` در `_esc` (خط ۳۱۱-۳۱۲) برای escape همهٔ مقادیر درون‌ریزی‌شده |
| `re` | stdlib | خط ۳۲؛ در `_slug` (خط ۲۰۸-۲۰۹): `re.split(r"[/:<*>]", …)` و `re.sub(r"[^a-z0-9-]+", "-", …)` برای ساخت نام فایل امن |
| `from . import projects` | `lazarus.modules.projects` (خویشاوند در همان پکیج) | خط ۳۴؛ مصرف `projects.read_json` (projects.py:230) و صفت‌های `Project.program_path` (projects.py:96)، `Project.blueprint_path` (projects.py:92)، `Project.proposal_path` (projects.py:88)، `Project.name` (projects.py:100) در `_context` |

هیچ import دیگری — حتی داخل تابع — وجود ندارد. وابستگی‌های مفهومی (بدون import): docstring به `docs/fast-mode-spec.md` §2 row 3 (سقف ۱۲ واحد، خط ۳۶) و §3 lever one/two (خط ۴ و ۲۰) ارجاع می‌دهد؛ خروجی به قرارداد مسیرِ `toolchain.publish` و مانتِ `serve.py` گره خورده است.

## ۴) ثابت‌ها و متغیرهای سطح ماژول

| نام | نوع | مقدار/پیش‌فرض | نقش و اثر |
|---|---|---|---|
| `MAX_PAGES` | `int` | `12` (خط ۳۸) | سقف صفحات سایت رندرشده؛ آینهٔ سقف ۱۲ واحدی quick blueprint (spec §2 row 3) تا «لیست فراریِ screen» سایت فراری نسازد. در `page_plan` (خط ۲۴۷) حلقهٔ صفحه‌سازی را می‌شکند |
| `DIST_DIR` | `str` | `"frontend/dist"` (خط ۴۳) | مقصد نسبی صفحات داخل درخت پروژه؛ عیناً همان دایرکتوری خروجی Vite در build استاندارد تا `publish()` / مانت `serve.py` / route preview بدون تغییر کار کنند. کلید مسیرِ خروجی `render_site` است (خط ۵۲۷) |
| `TEMPLATES` | `dict[str, dict]` | دیکشنری ۱۰ کلیدی (خطوط ۵۳-۱۱۸) | بستهٔ قالب‌ها؛ کلید = id قالب که blueprint سریع نامش را می‌گوید. کلیدهای درونی هر entry: `name` (نام انسانی)، `description` (توضیح یک‌خطی برای catalog)، `matches` (tuple کلیدواژه‌های تطبیق، حروف کوچک، شامل معادل‌های فارسی). ده کلید: `home`، `list`، `detail`، `about`، `contact`، `gallery`، `pricing`، `dashboard`، `auth`، `fallback` |
| `TEMPLATES["home"]` | `dict` | matches: `("home","landing","index","main page","hero","خانه","اصلی","صفحه اصلی","لندینگ")` (خط ۵۴-۶۰) | hero با نام سایت، tagline، کارت featureها و وضعیت زندهٔ API |
| `TEMPLATES["list"]` | `dict` | matches: `("list","blog","posts","news","products","articles","archive","feed","لیست","وبلاگ","مقالات","محصولات","اخبار")` (خط ۶۱-۶۸) | گرید کارت آیتم‌های اصلی + بخش دادهٔ زنده |
| `TEMPLATES["detail"]` | `dict` | matches: `("detail","post","article","item","read","single","جزئیات","مطلب","نوشته")` (خط ۶۹-۷۴) | صفحهٔ تک‌آیتم تغذیه‌شده از یک endpoint GET |
| `TEMPLATES["about"]` | `dict` | matches: `("about","team","story","company","درباره","تیم","معرفی")` (خط ۷۵-۸۰) | معرفی صاحبان سایت با featureها به‌عنوان محتوا |
| `TEMPLATES["contact"]` | `dict` | matches: `("contact","feedback","support","message us","تماس","ارتباط","پیام","پشتیبانی")` (خط ۸۱-۸۷) | مشخصات تماس + فرم متصل به endpoint POST (اگر باشد) |
| `TEMPLATES["gallery"]` | `dict` | matches: `("gallery","portfolio","photos","images","works","shots","گالری","نمونه کار","تصاویر")` (خط ۸۸-۹۳) | گرید تصویریِ کارت‌های داده‌ران |
| `TEMPLATES["pricing"]` | `dict` | matches: `("pricing","plans","packages","subscription","tiers","قیمت","تعرفه","پلن","اشتراک")` (خط ۹۴-۹۹) | سه tier پلن با جدول مقایسه |
| `TEMPLATES["dashboard"]` | `dict` | matches: `("dashboard","admin","panel","table","reports","metrics","پنل","مدیریت","گزارش","جدول")` (خط ۱۰۰-۱۰۵) | جدول ادمینی روی API، یک ردیف per endpoint |
| `TEMPLATES["auth"]` | `dict` | matches: `("auth","login","signin","signup","register","account","ورود","ثبت نام","حساب","رمز")` (خط ۱۰۶-۱۱۱) | فرم ورود روی endpointهای auth (اگر باشند) |
| `TEMPLATES["fallback"]` | `dict` | matches: `()` (خط ۱۱۲-۱۱۷) | صفحهٔ عمومی برای هرچه بقیهٔ ۹ قالب ادعا نکردند؛ چون `matches` تهی است در `pick_template` هرگز تطبیق نمی‌یابد و فقط به‌صورت پیش‌فرض انتخاب می‌شود |
| `DEFAULT_TEMPLATE` | `str` | `"fallback"` (خط ۱۲۰) | مقدار اولیهٔ `best` در `pick_template` (خط ۱۴۴): عدمِ هر تطبیقی یعنی قالب عمومی |
| `_CSS` | `str` | رشتهٔ CSS چندخطی (خطوط ۲۶۲-۳۰۸) | استایل سراسری همهٔ صفحه‌ها: متغیرهای `:root` (پس‌زمینهٔ تیره `--bg:#0f1420`، `--panel`، `--ink`، `--dim`، `--line`، `--acc:#5b9dff`، `--ok:#3ecf8e`، `--err:#ff6b6b`)، layout ستونی body با header/main/footer، `.hero`، `.grid`/`.card`، `table`/`th,td`/`.method`، `form`/`label`/`input,textarea`/`button`، `.status(.ok/.err)`، `pre` با `direction:ltr`، footer، و `[dir=rtl] nav,[dir=rtl] .grid{direction:rtl}` (خط ۳۰۷) برای حالت RTL |
| `_WIDGET_JS` | `str` | IIFE جاوااسکریپت (خطوط ۳۴۹-۳۶۸) | probe زندهٔ API در مرورگر: `#live-status` را می‌یابد، path را با دو `replace` از textContent بیرون می‌کشد (خط ۳۵۳)، `fetch(path, {headers:{"Accept":"application/json"}})` می‌زند، وضعیت 5xx/موفق/خطای شبکه را در `.status err/.status ok` می‌نویسد و بدنه را (۲۰۰۰ نویسهٔ اول) در `#live-data` نشان می‌دهد |
| `_BODIES` | `dict[str, callable]` | نگاشت ۱۰ کلیدی (خطوط ۴۸۳-۴۸۸) | نام قالب → تابع سازندهٔ `<main>`؛ مصرف‌کنندهٔ واحد `_page` (خط ۴۹۳). هر ۱۰ سازندهٔ `_body_*` را به هم وصل می‌کند و keyerrorِ نام قالب ناشناخته را (در عمل) غیرممکن می‌کند چون `pick_template` فقط از همین واژگان برمی‌گرداند |

## ۵) کلاس‌ها و توابع

هیچ کلاسی در فایل نیست؛ ۲۵ تابع سطح ماژول. ترتیب مطابق کد.

### `catalog() -> list[dict]` — خطوط ۱۲۷-۱۳۱
- **ورودی/خروجی:** بدون ورودی؛ خروجی لیستی از دیکشنری‌ها با کلیدهای `id`، `name`، `description`، `matches` (این یکی به‌صورت `list` تبدیل می‌شود).
- **منطق:** comprehension روی `sorted(TEMPLATES.items())` — یعنی ترتیب خروجی الفباییِ id است (about، auth، contact، dashboard، detail، fallback، gallery، home، list، pricing) نه ترتیب اعلان. 
- **عوارض جانبی:** هیچ (خالص). این «سمت machine-readable» قالب‌هاست که quick blueprint (Agent B) واژگان واحدش را از آن برمی‌دارد (docstring خط ۱۹-۲۲؛ spec §3 lever one).

### `pick_template(screen: dict) -> str` — خطوط ۱۳۴-۱۴۹
- **ورودی:** دیکشنری screen از blueprint (کلیدهای نگاه‌شده: `id`، `name`، `title`، `purpose`، `route`). **خروجی:** id قالب (`str`).
- **منطق گام‌به‌گام:** (۱) متن‌های پنج کلید با `str(screen.get(k) or "")` برداشته، با فاصله join و `.lower()` می‌شوند (خط ۱۴۲-۱۴۳)؛ (۲) `best=DEFAULT_TEMPLATE` و `best_len=0` (خط ۱۴۴)؛ (۳) حلقهٔ دوگانه روی همهٔ `TEMPLATES` و همهٔ کلیدواژه‌های `matches`: اگر کلیدواژه substring متن باشد **و طولش از `best_len` بیشتر** باشد، برنده می‌شود (خط ۱۴۵-۱۴۸) — یعنی «طولانی‌ترین hit می‌برد» تا «contact us» بر «us» سرِمایه‌مانده غلبه کند (docstring خط ۱۳۹)؛ (۴) عدم هر تطبیقی → `fallback`.
- **عوارض جانبی/raises:** خالص، بدون IO، بدون call مدل (docstring خط ۱۳۸: «no call, no model»).

### `_context(project) -> dict` — خطوط ۱۵۶-۱۷۶
- **ورودی:** شیء پروژه (duck-typed `Project` ماژول projects). **خروجی:** دیکشنری context رندر با ۸ کلید.
- **منطق گام‌به‌گام:** (۱) سه JSON با `projects.read_json(..., default={})` خوانده می‌شوند: `program.json` (خط ۱۵۷)، `blueprint.json` (۱۵۸)، `proposal.json` (۱۵۹) — هر سه با گارد `or {}` برای `None`؛ (۲) `brief = proposal["project_brief"]` (۱۶۰)، `source = program["source"]` (۱۶۱)، `context = blueprint["design_context"]` (۱۶۲)؛ (۳) `name` با زنجیرهٔ fallback چهارمرحله‌ای: `design_context.project_name` → `program.source.project_name` → `brief.project_name` → `project.name` → `"Lazarus site"` (خط ۱۶۴-۱۶۵)؛ (۴) `language` از `brief.content_language` یا `context.content_language` یا `"en"` (۱۶۶-۱۶۷)؛ (۵) بازگشت دیکشنری: `site_name` (str)، `tagline` (`brief.one_liner` یا `context.one_liner`)، `features` (۶ عضو اول `brief.core_features`، هرکدام `str`؛ خط ۱۷۱)، `endpoints` (`_endpoints`)، `screens` (`_screens`)، `rtl` (`_is_rtl(language)`)، `language` (خط ۱۶۸-۱۷۶).
- **عوارض جانبی:** سه فایل‌خوانی دیسک در هر فراخوانی (در `render_site` دو بار صدا زده می‌شود — یافتهٔ §۷).

### `_endpoints(blueprint: dict) -> list[dict]` — خطوط ۱۷۹-۱۹۰
- **منطق:** `rows = (blueprint["api"]["endpoints"]) or []` (خط ۱۸۰، گارد دو `or`)؛ برای هر ردیف: غیر-dict → skip (۱۸۳-۱۸۴)، path تهی → skip (۱۸۵-۱۸۶)، else ردیف `{method: str(...).upper() یا "GET"، path، id: str یا ""}` (۱۸۸-۱۸۹). **خروجی:** لیست ردیف‌های نرمال‌شدهٔ endpoint.

### `_screens(blueprint: dict) -> list[dict]` — خطوط ۱۹۳-۱۹۵
- **منطق:** `rows = (blueprint["ui"]["screens"]) or []`؛ فقط عضوهای `isinstance(row, dict)` برمی‌گردند (خط ۱۹۵). تک‌خطی و فیلترِ تیپِ سخت‌گیرانه.

### `_is_rtl(language: str) -> bool` — خطوط ۱۹۸-۲۰۱
- **منطق:** `language.lower()` و `any(tag in lowered for tag in ("fa","persian","farsi","arabic","hebrew","urdu"))` (خط ۲۰۰-۲۰۱). تصمیم `dir="rtl"` در `_page` را می‌سازد.

### `_slug(screen: dict, used: set[str]) -> str` — خطوط ۲۰۴-۲۱۵
- **ورودی:** screen و مجموعهٔ slugهای مصرف‌شده. **خروجی:** نام فایل امن و یکتا (بدون پسوند).
- **منطق گام‌به‌گام:** (۱) `route = str(screen.get("route") or "").strip()` (۲۰۶)؛ (۲) `base = route.strip("/") or "index"` (۲۰۷)؛ (۳) `re.split(r"[/:<*>]", base)[0] or "page"` — بریدنِ پارامترهای route مثل `/post/:id` (۲۰۸)؛ (۴) `re.sub(r"[^a-z0-9-]+", "-", base.lower()).strip("-") or "page"` — فقط حروف کوچک انگلیسی/رقم/خط تیره (۲۰۹)؛ (۵) حلقهٔ یکتاسازی `while slug in used and slug != "index"` → پسوند `-2`، `-3`، … (۲۱۰-۲۱۳)؛ (۶) `used.add(slug)` و بازگشت (۲۱۴-۲۱۵).
- **دقت:** استثنای `slug != "index"` یعنی «index» هرگز پسوند نمی‌گیرد — صفحات non-home هرگز از `_slug` مقدار index نمی‌گیرند مگر routeشان بعد از پاک‌سازی «index» شود (یافتهٔ §۷).

### `page_plan(project) -> list[dict]` — خطوط ۲۱۸-۲۵۵
- **خروجی:** لیستِ plan با entryهای `{slug, screen, template, title}`.
- **منطق گام‌به‌گام:** (۱) `ctx = _context(project)` و کپی `screens = list(ctx["screens"])` (۲۲۸-۲۲۹)؛ (۲) یافتن صفحهٔ خانه: اولین screen که `str(route).rstrip("/") == ""` است (یعنی مالک `/`؛ خط ۲۳۳-۲۳۴)؛ اگر نبود اولین screenای که `pick_template(s) == "home"` (۲۳۶-۲۳۷)؛ (۳) اگر خانه پیدا شد از `screens` **pop** می‌شود (۲۳۹) و entry `{"slug": "index", "screen": home, "template": "home", "title": name یا site_name}` به plan می‌رود (۲۴۰-۲۴۱)؛ (۴) اگر هیچ screenای نبود، index مصنوعی با `screen={}` و `title=ctx["site_name"]` ساخته می‌شود (۲۴۲-۲۴۴) — docstring (۲۲۲-۲۲۶): سایتی با API سالم ولی بدون صفحهٔ مرئی دقیقاً همان «looks finished, answers nothing» است که Fast Mode رد می‌کند؛ (۵) حلقهٔ بقیهٔ screenها: سقف `len(plan) >= MAX_PAGES` → break (۲۴۶-۲۴۸)؛ `pick_template` (۲۴۹)؛ اگر قالب «home» شد → «fallback» (کامنت «one home per site»، خط ۲۵۰-۲۵۱)؛ `title` از `name` یا `id` یا `"page"` (۲۵۲)؛ entry با `_slug(screen, used)` افزوده می‌شود (۲۵۳-۲۵۴).
- **تضمین‌ها:** index همیشه اول است؛ حداکثر کل صفحات = ۱۲ شامل index؛ فقط یک صفحهٔ home.

### `_esc(value) -> str` — خطوط ۳۱۱-۳۱۲
- تک‌خطی: `html.escape(str(value), quote=True)`. تنها گیتِ ضد XSS ماژول؛ همهٔ سازنده‌ها به آن تکیه دارند (docstring خط ۲۴-۲۶).

### `_nav(ctx: dict, pages: list[dict], current: str) -> str` — خطوط ۳۱۵-۳۲۳
- **منطق:** برای هر صفحهٔ plan یک `<a href="{slug}.html" [class="brand"]>{title}</a>` ساخته می‌شود (۳۱۸-۳۲۲)؛ صفحهٔ جاری (`slug == current`) کلاس `brand` می‌گیرد (۳۱۹-۳۲۰) — یعنی در header، نام صفحهٔ جاری به‌جای لینک برند می‌نشیند. خروجی داخل `<header>…</header>` پیچیده می‌شود (۳۲۳). `slug` و `title` هر دو `_esc` می‌شوند.

### `_api_section(ctx: dict) -> str` — خطوط ۳۲۶-۳۴۶
- **منطق گام‌به‌گام:** (۱) بدون endpoint → section صداقت‌محور: «This build exposes no HTTP endpoints; these pages are static.» (۳۲۹-۳۳۲)؛ (۲) `gets` = endpointهای GET و `probe` = path اولین GET (۳۳۳-۳۳۴)؛ (۳) جدول حداکثر ۱۲ endpoint با `<span class="method">` و `<code>` (۳۳۵-۳۳۸)؛ (۴) اگر probe باشد بلوک زنده ساخته می‌شود: `<p class="status" id="live-status">loading {probe} …</p>` + `<pre id="live-data" hidden></pre>` (۳۳۹-۳۴۳) — همان markup ای که `_WIDGET_JS` از رویش path را parse می‌کند؛ (۵) بازگشت `<section id="api">` با h2 و جدول و بلوک زنده (۳۴۴-۳۴۶).

### `_cards(items: list[tuple[str, str]]) -> str` — خطوط ۳۷۷-۳۸۱
- helper مشترک: لیست `(عنوان، توضیح)` → گرید `.card` با `h3`/`p`؛ خروجی تهی → `<p class="status">nothing to show yet</p>` (۳۸۰-۳۸۱). هر دو ستون `_esc` می‌شوند.

### ده سازندهٔ بدنه (هرکدام `(ctx: dict, entry: dict) -> str`؛ «One builder per template»، کامنت ۳۷۱-۳۷۵)
- **`_body_home` — ۳۸۴-۳۹۰:** hero با `site_name` و `tagline` + کارت‌های `Feature {i+1}` از `ctx["features"]` (با `or []` — مرده، بنگر §۷) + `_api_section`. `entry` مصرف نمی‌شود.
- **`_body_list` — ۳۹۳-۴۰۰:** hero با `entry["title"]` + شش کارت `#1..#6` با purpose screen یا «an entry of this collection» (۳۹۵-۳۹۷) + `_api_section`. دادهٔ واقعی ندارد؛ placeholder قاعده‌محور است.
- **`_body_detail` — ۴۰۳-۴۰۶:** hero + یک section با `purpose` screen یا «the full item, fetched from the API» + `_api_section`.
- **`_body_about` — ۴۰۹-۴۱۴:** hero با tagline + کارت‌های `What it does ({i+1})` از features. بدون `_api_section`.
- **`_body_contact` — ۴۱۷-۴۲۹:** اولین endpoint POST را می‌یابد (۴۱۸)؛ اگر بود یادداشت «submissions post to …» وگرنه «no POST endpoint exists … placeholder» (۴۱۹-۴۲۳)؛ فرم `onsubmit="return false"` با name/message/button send (۴۲۵-۴۲۸) + `_api_section`. فرم واقعاً submit نمی‌شود.
- **`_body_gallery` — ۴۳۲-۴۳۷:** hero + شش کارت `Work {i+1}` / «rendered from the site's data» + `_api_section`.
- **`_body_pricing` — ۴۴۰-۴۴۵:** hero + سه tier ثابت Basic/Pro/Team + `_api_section`. کاملاً ثابت.
- **`_body_dashboard` — ۴۴۸-۴۵۷:** جدول حداکثر ۲۰ endpoint با ستون‌های method/path/id (۴۴۹-۴۵۳)؛ خالی → «no endpoints to tabulate» + `_api_section`.
- **`_body_auth` — ۴۶۰-۴۷۳:** endpointهایی که pathشان `login/auth/register/session` دارد (۴۶۱-۴۶۳)؛ یادداشت «sign-in posts to …» یا placeholder (۴۶۴-۴۶۸)؛ فرم email/password با `onsubmit="return false"` (۴۷۰-۴۷۲). **تنها سازنده‌ای که `_api_section` ندارد** (بنگر §۷).
- **`_body_fallback` — ۴۷۶-۴۸۰:** hero با title و `purpose` screen یا «a page of this site» + `_api_section`.

### `_page(ctx: dict, pages: list[dict], entry: dict) -> str` — خطوط ۴۹۱-۵۰۹
- **منطق:** `body = _BODIES[entry["template"]](ctx, entry)` (۴۹۳) و سپس اسکلت کامل: `<!DOCTYPE html>` با `lang="{language یا en}"` و `dir="rtl"` شرطی از `ctx["rtl"]` (۴۹۸+۵۰۱)، `meta charset` + `meta viewport` (۵۰۲-۵۰۳)، `<title>{title} · {site_name}</title>` (۵۰۴)، `<style>{_CSS}</style>` (۵۰۵)، `_nav` (۵۰۶)، `<main>{body}</main>` (۵۰۷)، footer ثابت «built with Lazarus · fast mode» (۵۰۸)، `<script>{_WIDGET_JS}</script>` (۵۰۹).
- **TDC-07 (تیم گیت):** صفت `dir` پیش‌تر داخل expressionِ f-string محاسبه می‌شد (``{' dir=\"rtl\"' if ctx['rtl'] else ''}``) که در پایتون <۳.۱۲ SyntaxError است؛ اکنون در `dir_attr` (خط ۴۹۸) بیرون از f-string محاسبه می‌شود. گیت رگرسیون: `tests/test_syntax_compat.py`.
- **امنیت:** فقط `entry["template"]` نامتابع است؛ از واژگان بستهٔ `_BODIES` می‌آید. تمام مقادیر متغیر قبلاً `_esc` شده‌اند.

### `render_site(project) -> dict[str, str]` — خطوط ۵۱۶-۵۲۸
- **خروجی:** `{f"{DIST_DIR}/{slug}.html": html}` — مسیرهای نسبی به ریشهٔ پروژه، دقیقاً درختی که `toolchain.publish` کپی و `serve.py` مانت می‌کند (docstring ۵۱۷-۵۲۱).
- **منطق:** `ctx = _context(project)` (۵۲۲) و `plan = page_plan(project)` (۵۲۳) — که خودش دوباره `_context` صدا می‌زند؛ سپس برای هر entry یک صفحهٔ کامل با `_page(ctx, plan, entry)` (۵۲۶) و بازگشت (۵۲۷).
- **مصرف‌کننده:** `toolchain.quick_build` گام ۱ (toolchain.py:405)؛ در test_fastmode_fc.py:213/406 هم مستقیم صدا زده می‌شود.

### `render_page(project, slug: str) -> str` — خطوط ۵۳۱-۵۴۴
- **نقش:** بازرندرِ تک‌صفحه‌ای با slug — «hot rebuild» حلقهٔ edit (docstring ۵۳۳-۵۳۶).
- **منطق:** مثل `render_site` context و plan می‌سازد (۵۳۹-۵۴۰) و اولین entry با slug برابر را برمی‌گرداند (۵۴۱-۵۴۳).
- **raises:** slug ناشناخته → `KeyError(f"no page {slug!r} in this site's plan")` (۵۴۴) — عمداً؛ docstring: «a silent empty page would publish a hole where content was» (۵۳۶-۵۳۷).

## ۶) پوشش ترتیبی فایل

| خطوط | چه چیزی هست | چرا لازم است |
|---|---|---|
| ۱-۲۷ | docstring ماژول | قرارداد نهایی: چرا SSR ده‌قالبی به‌جای npm/Vite، ارجاع به spec §3 lever two، مالکیت واژگان با `catalog()`، و الزام HTML-escape |
| ۲۹-۳۴ | importها (`__future__`، `html`، `re`، `projects`) | حداقلِ وابستگی: دو ماژول stdlib + یک خویشاوند |
| ۳۶-۳۸ | کامنت + `MAX_PAGES = 12` | آینهٔ سقف ۱۲ واحدی blueprint؛ مهار رشد سایت |
| ۴۰-۴۳ | کامنت + `DIST_DIR = "frontend/dist"` | گره‌خوردن خروجی به قرارداد publish/serve/preview |
| ۴۵-۵۱ | کامنت بلاک قالب‌ها | قرارداد کلیدواژه‌ها: تطبیق روی کلمات خودِ screen، حروف کوچک، املای فارسیِ کاربر |
| ۵۳-۱۱۸ | `TEMPLATES` (ده entry) | واژگانِ بستهٔ قالب‌ها؛ هر entry سه کلید name/description/matches |
| ۱۲۰ | `DEFAULT_TEMPLATE` | پایانهٔ زنجیرهٔ انتخاب قالب |
| ۱۲۳-۱۳۱ | کامنت + `catalog()` | سمت machine-readable برای prompt سریع Agent B |
| ۱۳۴-۱۴۹ | `pick_template()` | انتخاب قالب با شواهد خالص؛ طولانی‌ترین hit می‌برد |
| ۱۵۲-۱۷۶ | کامنت + `_context()` | خواندن program/blueprint/proposal و ساخت context هشت‌کلیدی |
| ۱۷۹-۱۹۰ | `_endpoints()` | نرمال‌سازی endpointها با گارد تیپ |
| ۱۹۳-۱۹۵ | `_screens()` | فیلتر سختِ dict بودن screenها |
| ۱۹۸-۲۰۱ | `_is_rtl()` | تشخیص RTL از زبان |
| ۲۰۴-۲۱۵ | `_slug()` | نام فایل امن و یکتا از route |
| ۲۱۸-۲۵۵ | `page_plan()` | index-first، یک home، سقف ۱۲، ساخت plan |
| ۲۵۸-۳۰۸ | کامنت + `_CSS` | استایل مشترک تیره + پشتیبانی `[dir=rtl]` |
| ۳۱۱-۳۱۲ | `_esc()` | گیت واحد escape (ضد XSS) |
| ۳۱۵-۳۲۳ | `_nav()` | header/ناوبری با برندِ صفحهٔ جاری |
| ۳۲۶-۳۴۶ | `_api_section()` | بخش صداقت API: جدول + بلوک probe زنده یا پیام «static» |
| ۳۴۹-۳۶۸ | `_WIDGET_JS` | fetch نسبی + نمایش وضعیت/بدنه در مرورگر |
| ۳۷۱-۳۸۱ | کامنت سازنده‌ها + `_cards()` | helper گرید کارت مشترک |
| ۳۸۴-۴۸۰ | ده `_body_*` | بدنهٔ `<main>` هر قالب؛ همه از `_esc`/`_cards`/`_api_section` تغذیه می‌شوند |
| ۴۸۳-۴۸۸ | `_BODIES` | جدول گسيلِ نام قالب → سازنده |
| ۴۹۱-۵۰۹ | `_page()` | اسکلت کامل سند HTML از بدنهٔ قالب |
| ۵۱۲-۵۲۸ | کامنت + `render_site()` | نقطهٔ ورود build: همهٔ صفحات به‌صورت `{path: html}` |
| ۵۳۱-۵۴۴ | `render_page()` | نقطهٔ ورود edit: بازرندر تک‌صفحه با KeyError عمدی |

پوشش از خط ۱ تا ۵۴۴ بدون شکاف.

## ۷) بازبینی سخت‌گیرانه

1. **تداخل slug «index» و overwrite صفحهٔ خانه — `_slug`:۲۱۱ + `page_plan`:۲۳۹-۲۵۴ + `render_site`:۵۲۶-۵۲۷.** صفحهٔ خانه مستقیماً با `slug="index"` به plan می‌رود و `used` را پر نمی‌کند؛ گارد `while slug in used and slug != "index"` عمداً اجازه می‌دهد slug تکراریِ «index» بدون پسوند برگردد. اگر screen دومی هم route `/` داشته باشد (home_idx فقط اولی را برمی‌دارد) یا routeِ آن بعد از پاک‌سازی «index» شود، دو entry با slug «index» ساخته و در `render_site` کلید `frontend/dist/index.html` را **دوبار** می‌نویسند — خانهٔ رندرشده بی‌صدا overwrite می‌شود (ترتیب dict: ورودیِ بعدی می‌برد).
2. **دوبار `_context` در هر render — `render_site`:۵۲۳-۵۲۴ + `page_plan`:۲۲۸.** `page_plan` خودش `_context` را صدا می‌زند؛ `render_site` اول خودش یک بار صدا می‌زند → ۶ فایل‌خوانی JSON به‌جای ۳ در هر build و دو snapshot از blueprint؛ اگر blueprint بین دو خواندن تغییر کند plan و ctx ناسازگار می‌شوند. `render_page` هم همین دوبلی را دارد (۵۳۹-۵۴۰) برای هر صفحهٔ ویرایش.
3. **`_body_home`:۳۸۵-۳۸۶ کد مرده.** `[(…) for … in enumerate(ctx["features"])] or []` — comprehension روی لیست تهی خودش `[]` می‌دهد؛ `or []` بی‌اثر است (در `_body_about`:۴۱۰-۴۱۱ هم بدون `or []` همان معناست). نشانهٔ منشأ copy-paste.
4. **`_body_auth`:۴۶۰-۴۷۳ بدون `_api_section`.** نُه سازندهٔ دیگر بخش API/وضعیت زنده را دارند؛ صفحهٔ auth ندارد. احتمالاً عمدی (فرم ورود بی‌نیاز از جدول API) اما با قرارداد ضمنیِ «هر صفحه صداقت API را نشان می‌دهد» ناسازگار است و در تست‌ها هم قفل نشده.
5. **کوپلینگ ظریف markup↔JS — `_api_section`:۳۴۱-۳۴۳ ↔ `_WIDGET_JS`:۳۵۳.** path از `textContent` با `replace(/^loading/,"").replace("\u2026","").trim()` بیرون کشیده می‌شود. اگر path با «loading» شروع شود یا کاراکتر … را برگیرد (یا متن loading در نسخه‌های آینده عوض شود) probe مسیر غلط می‌زند؛ parse از روی متنِ نمایشی به‌جای data-attribute شکننده است.
6. **تطبیق substring در `pick_template`:۱۴۵-۱۴۸ — false positiveها.** کلیدواژه‌ها substring بررسی می‌شوند نه token؛ مثلاً «post» داخل «posting», «item» داخل «items», «us» داخل هر واژهٔ محتوی «us» (با آنکه «longest wins» از پیامدهای بد می‌کاهد، حذف نمی‌کند). همچنین متن پنج فیلد با هم join شده‌اند؛ کلیدواژهٔ چندکلمه‌ای مثل «main page» می‌تواند از مرزِ دو فیلد (مثلاً نامِ «main» + routeِ «page») تطبیق کاذب بسازد.
7. **فروپاشی routeهای غیر ASCII — `_slug`:۲۰۹.** `re.sub(r"[^a-z0-9-]+", "-", …)` هر route فارسی (مثلاً `/درباره`) را به `""` و سپس `"page"` می‌کاهد؛ چند صفحهٔ فارسی → `page`، `page-2`، … (نام‌های بی‌معنا ولی یکتا). در مقابل، گارد استثنایی «index» در همان حلقه (بند ۱) یکتایی را برای همان یک مورد می‌شکند — دو رفتار ناسازگار برای تداخل نام.
8. **برش بی‌صدا در `page_plan`:۲۴۶-۲۴۸.** screenهای فراتر از سقف ۱۲ بدون هیچ نشانه‌ای (تگ در plan، لاگ، یا فیلد `degraded`) حذف می‌شوند؛ `quick_build` فقط تعداد صفحات را لاگ می‌کند (toolchain.py:409). اگر blueprint درست ۱۲ واحد داشته باشد ولی یکی‌اش home نباشد، آخرین screen می‌افتد بدون ردِ قابل‌مشاهده.
9. **`_context`:۱۶۴-۱۶۵ ترتیب fallback نام.** اولویت با `design_context.project_name` است و `brief.project_name` سوم؛ اگر blueprint یک نام عمومی/پیش‌فرض بنویسد، نامِ صریحِ brief پوشیده می‌شود. رفتار تعمدی اما با احتمال نتیجهٔ کم‌کیفیت.
10. **`_is_rtl`:۲۰۰-۲۰۱ تطبیق substring زبان.** `"fa"` در هر زبانِ محتوی fa (مثل tagهای ترکیبی) true می‌دهد؛ برای `"ar"` از «arabic» استفاده شده که امن‌تر است ولی `"fa"` و `"ur"`-type برچسب‌های ناقص/ترکیبی می‌توانند false positive بدهند. heuristic پذیرفتنی، اما بی‌مستند.
11. **`_WIDGET_JS`:۳۶۲ برش ۲۰۰۰ نویسه‌ای.** بدنهٔ JSON در UI بریده می‌شود بدون هیچ نشانگر «… truncated»؛ کاربر ممکن است JSON نیمه را کامل بپندارد. ظریف و کم‌خطر.
12. **TODO/کد مردهٔ دیگر/ریسک امنیتی:** TODO صریح یافت نشد. ریسک امنیتی فعال (XSS) یافت نشد: تمام درون‌ریزی‌های متغیر از `_esc` می‌گذرند و `dir="rtl"`/`lang` از مقادیر بولی/escape شده می‌آیند؛ `_WIDGET_JS` ثابت است. نکتهٔ کارایی (بند ۲) و نکتهٔ صحت (بند ۱) جدی‌ترین‌های فایل‌اند.

## ۸) اتصال‌ها

**چه کسانی این فایل را مصرف می‌کنند** (Grep روی src/ و tests/ برای `quickbuild`):

| مصرف‌کننده | محل | دقیقاً چه |
|---|---|---|
| `src/lazarus/modules/toolchain.py` | ۳۷۵ (`from . import projects, quickbuild, runtime`) و ۴۰۵ (`pages = quickbuild.render_site(project)`) | گام ۱quick build: رندر SSR و نوشتن صفحات با `Editor.overwrite` (۴۰۶-۴۰۸)؛ خطا → `budget.degrade` و Step ناموفق، نه شکست build (۴۱۰-۴۱۲) |
| `tests/test_fastmode_fc.py` | ۲۶ (import)، ۱۸۶-۱۹۶ (`catalog`، `TEMPLATES`، `page_plan`، `_page`، `_context`)، ۲۰۴-۲۰۸ (`pick_template` با سه کیس شامل fallback)، ۲۱۳ و ۴۰۶ (`render_site`)، ۳۵۴ (monkeypatch `render_site` به boom — تست degrade)، ۵۴۴ (`len(TEMPLATES) == 10`) | قراردادهای قفل‌شده: ده قالب، تطبیق کلیدواژه، index-first، degrade در خطای رندر |

**این فایل چه چیزهایی را مصرف می‌کند:** `projects.read_json` (projects.py:230-235 — برگرداندن default روی فایل مفقود/خراب)، صفت‌های `Project.proposal_path`/`blueprint_path`/`program_path` (projects.py:88/92/96) و `Project.name` (projects.py:100). ارجاع مفهومی به `docs/fast-mode-spec.md` §2 row 3 و §3 (docstring خطوط ۴ و ۳۶). خروجی‌اش به `Editor.overwrite` (engine/editor.py) در toolchain و سپس `toolchain.publish` و مانت `serve.py` می‌ریزد — بدون import مستقیم.

## بسته‌شدن یافتهٔ QB-LIVE-010 — قالب‌های quick حالا دادهٔ واقعی رندر می‌کنند (۲۰۲۶-۱۰-۱۸، برنچ fix/qb-live-010-real-pages)

تا این commit خروجی SSR ده قالب، placeholder بود: `_body_list` شش کارت `#1..#6` با متن purpose، `_body_detail` یک جملهٔ وضعیت، و تنها بخش زندهٔ هر صفحه یک probe (`_WIDGET_JS`) که JSON خام یک endpoint را در `<pre>` می‌ریخت — کاربر quick build عملاً کنسول API می‌گرفت، نه سایت (باندل واقعی site-5fb78b8e: `posts.html` با کارت‌های شماره‌دار). از این commit: (۱) `_collection_endpoint(ctx, screen)` اولین GET بدون placeholder را که بیشترین اشتراک واژه‌ای با نام/route/purpose خود screen دارد برمی‌گرداند؛ (۲) `_body_list`/`_body_home`/`_body_detail` به‌جای placeholder، بخش `data-live-*` می‌سازند که اسکریپت مشترک `_LIVE_JS` سمت مرورگر با `fetch` پر می‌کند — کارت واقعی از title/name و summary/description/body (برش ۱۶۰ نویسه)، لینک هر کارت به صفحهٔ detail سایت با `?id=` (`_detail_slug`)، خانه با `data-live-limit="3"`؛ (۳) دیتیل با `URLSearchParams` آیتم را از collection پیدا می‌کند و title/body را می‌ریزد؛ (۴) وقتی GET خواندنی وجود ندارد بدنهٔ static صادق قبلی می‌ماند — هیچ‌چیز وانمود نمی‌کند. صفر کال مدل (اهرم quick دست‌نخورده)، یک `<script>` در هر صفحه، و همهٔ داده‌های fetch‌شده فقط با textContent وارد DOM می‌شوند (بدون innerHTML) — همان تضمین escape سمت سرور. تست‌ها: `tests/test_qb_live_010_pages.py` (۶ پروب) + به‌روزرسانی `test_render_site_produces_index_plus_one_page_per_screen` (fetch()==2: probe + renderer).

## امیتر پشتیبان استاندارد — render_fallback_site (PR #75، ۲۰۲۶-۱۰-۱۸)

همان مسیر رندر quick، این‌بار به‌عنوان تور ایمنی مسیر استاندارد: `render_fallback_site(project)` = page_plan (خانه + یک صفحه به‌ازای هر screen از blueprint) + کفِ اجباری `FLOOR_PAGES` (login→auth، admin→dashboard) که فقط اگر slug مشابه از قبل نباشد اضافه می‌شود — slug اختصاصی هیچ‌وقت سایه نمی‌زند. صفر کال مدل. پدافندی‌شدن `_context` از طریق `_engine_file`: پروژهٔ بدون فایل‌های engine (یا بدون attributeهای path، مثل پروژه‌های آزمون toolchain) هم صفحات کف را می‌گیرد — نام سایت از `getattr(project, "name", "")` با fallback «Lazarus site». تست‌ها: `tests/test_frontend_fallback.py` (۸ پروب).
