# مستند کامل فایل `tests/test_fastmode_fc.py`

> تولیدشده در بازبینی عمیق ۴-عاملی LAZARUS · commit 00c699e · tag v5.13.3 · 2026-10-16

## ۱) شناسنامه

| ویژگی | مقدار |
|---|---|
| مسیر | `tests/test_fastmode_fc.py` |
| تعداد خطوط واقعی | ۶۸۲ (`wc -l`) |
| حجم | ۲۷٬۶۲۴ بایت |
| نوع فایل | ماژول تست pytest (پایتون ۳، `from __future__ import annotations`) |
| جایگاه در پکیج | ناحیهٔ FC (Agent C — Fast Mode) در مجموعهٔ تست‌ها؛ همسایهٔ `test_quick_mode.py` (مرزهای مود quick) و `test_runtime_repair.py` (که FakeProject مشابهی دارد) |
| نقش یک‌خطی | قفل‌کردن ادعاهای سند FC روی دو ستون «بیلد quick بدون venv/npm» و «حلقهٔ ویرایش چت با سقف ۲ کال/۱۲۰ ثانیه» — کاملاً آفلاین با فیکسچرهای جعلی |

Docstring ماژول (خط ۱–۱۵) صریحاً چهار ادعا را فهرست می‌کند که همین فایل باید آن‌ها را اثبات کند (نقل):
1. «the quick path never runs venv, pip or npm, and still publishes pages» — مسیر quick هرگز venv/pip/npm را اجرا نمی‌کند و با این حال صفحه‌ها منتشر می‌شوند.
2. «repair in quick is capped at two rounds and never blocks the build» — ترمیم در quick سقف دو دور دارد و هرگز بیلد را بلاک نمی‌کند.
3. «a backend that does not import degrades the build rather than failing it» — بک‌اندی که import نشود بیلد را degrade می‌کند نه fail.
4. «one chat edit costs at most two calls and 120 seconds, patches only the touched file, hot-rebuilds only the touched pages, and rolls the whole edit back when the smoke turns red» — هر ویرایش چت حداکثر ۲ کال و ۱۲۰ ثانیه، وصله فقط روی فایل لمس‌شده، هات‌ریبیلد فقط صفحات لمس‌شده، و rollback کامل وقتی smoke قرمز شود.

## ۲) جایگاه در معماری

این فایل لایهٔ قفلِ قرارداد ناحیهٔ FC است: بالاتر از ماژول‌ها می‌ایستد و هیچ‌چیز در پایپ‌لاین آن را صدا نمی‌زند؛ اجراکنندهٔ آن pytest است (دروازهٔ تست پروژه). سه خانوادهٔ ماژول را از سمت API عمومی‌شان می‌آزماید: `toolchain.build`/`toolchain.publish` (مسیر quick و تلمتری مرحله)، `quickbuild` (بستهٔ ۱۰ قالب و رندر SSR)، `live_edit.run_edit` (حلقهٔ ویرایش چت) و `budget.StageBudget` (سقف کال/زمان هر مرحله)؛ در انتهای فایل هم رفتار `session.Session.handle` در حالت LIVE (روتینگ پیام به job ویرایش، smalltalk و self-healing وضعیت `LIVE_EDITING`) را می‌بندد. همه‌چیز آفلاین است: فایل‌سیستم از `tmp_path` می‌آید، `ask_ai` با `StubAsk` جایگزین می‌شود، سرور با پچِ `runtime.start/stop/smoke_probe` جعلی می‌شود و پروب روت‌های live_edit هم خنثی می‌شود (خط ۴۳۱). مالکیت مفهومی: اعداد سقف در `test_quick_ceilings_are_the_spec_numbers` (خط ۵۲۶–۵۴۴) به نقل از `docs/fast-mode-spec.md §2` به‌عنوان «عدد spec نه پارامتر تیون‌پذیر» قفل شده‌اند؛ PR که این اعداد را جابه‌جا کند باید این تست را آگاهانه بشکند.

## ۳) وابستگی‌ها

| واردشده | از کجا | دقیقاً برای چه |
|---|---|---|
| `json` | stdlib | `json.dumps` در نوشتن `program.json`/`blueprint.json`/`proposal.json` (خط ۱۵۰–۱۵۵)، `json.loads` در `FakeJob.events` (۵۵) و خواندن manifest منتشرشده (۲۷۲) |
| `textwrap` | stdlib | `textwrap.dedent` در `_write` برای حذف تورفتگی رشته‌های چندخطی template (۱۰۸) |
| `Path` | `pathlib` | تایپ و ساخت درخت پروژه در `FakeProject` (۶۲–۷۱)، امضای `_write`/`_quick_project` (۱۰۵/۱۱۱) |
| `pytest` | pytest | `pytest.fixture` (۲۲۹/۴۰۱)، `pytest.raises` (۳۷۴/۳۸۵)، فیکسچرهای `tmp_path` و `monkeypatch` |
| `Editor` | `lazarus.engine.editor` | ساخت editor روی `src` برای `read`/`overwrite`/خواندن `journal` (۴۰۵–۴۰۷، ۴۳۷–۴۳۸، ۴۵۸–۴۵۹، ۴۶۴، ۴۸۰، ۴۹۰–۴۹۱، ۵۱۵، ۵۲۴، ۵۵۵–۵۶۲) |
| `budget`، `live_edit`، `quickbuild`، `runtime`، `session as S`، `toolchain` | `lazarus.modules` | ماژول‌های تحت تست؛ import گروهی با ادامه‌بک‌اسلش (۲۶–۲۷)؛ `S` نام‌کوتاه `session` است |
| `lib` (درون‌تابعی) | `lazarus.engine` | `lib.AIError` برای `pytest.raises` (۳۶۸، ۳۸۱ → ۳۷۴/۳۸۵) |
| `_candidate_files` (درون‌تابعی) | `lazarus.modules.live_edit` | تست سقف فایل‌های کاندید ویرایش (۵۴۹) |
| `Path as _P`، `tempfile as _tf` (درون‌تابعی) | `pathlib`/`tempfile` | پوشاندن ریشهٔ `TemporaryDirectory` با Path در `test_candidate_files_cap_at_two_matches` (۵۵۰–۵۵۱) |
| `SimpleNamespace` (درون‌تابعی) | `types` | ساخت شئ job سبک در `SyncRegistry.start` (۶۰۰–۶۰۵) |

## ۴) ثابت‌ها و متغیرهای سطح ماژول

| نام | نوع | مقدار/پیش‌فرض | نقش و اثر |
|---|---|---|---|
| `BLUEPRINT` | dict | خط ۸۰–۹۳ | blueprint کامل «رستوران نمونه»؛ کلیدهای درونی: `design_context.project_name="رستوران نمونه"` و `design_context.stack={}`؛ `api.endpoints` = دو endpoint با `id/method/path`: `menu_list`/`GET`/`/api/menu` و `order_create`/`POST`/`/api/orders`؛ `ui.screens` = سه صفحهٔ `home`(route `/`، purpose `landing`)، `menu`(route `/menu`، purpose `the dishes list`)، `contact`(route `/contact`، purpose `contact form`) — ورودی مستقیم `quickbuild.render_site`؛ نام‌های صفحهٔ خروجی (`index.html`، `menu.html`، `contact.html`) از `id` همین صفحات می‌آید |
| `PROPOSAL` | dict | خط ۹۵–۱۰۲ | فقط کلید `project_brief`: `project_name="رستوران نمونه"`، `one_liner="یک رستوران کوچک با منوی آنلاین"`، `core_features` سه‌تایی (`منوی آنلاین`، `ثبت سفارش`، `تماس با ما`)، `content_language="Persian"` — همین کلید آخری است که باعث `dir="rtl"` در خروجی رندر می‌شود (assert خط ۲۱۹) |

سایر نام‌های سطح ماژول، کلاس/تابع‌اند (بخش ۵). رشتهٔ فارسی «رستوران نمونه» هم در `BLUEPRINT` و هم در `PROPOSAL` تکرار شده و هر دو assert محتوایی (خط ۲۱۸) به آن وابسته‌اند.

## ۵) کلاس‌ها و توابع

### ۵.۱ کلاس‌های کمکی (helper)

**`class FakeJob` (خط ۳۰–۵۶)** — جانشینِ حداقلی `jobs.Job` برای ماژول‌های تحت تست (نقل docstring خط ۳۱: «Enough of a Job for the modules under test to log and step into»).

| صفت | نوع | مقدار اولیه | نقش |
|---|---|---|---|
| `lines` | `list[str]` | `[]` | آرشیو همهٔ `log`ها — مبنای `events()` |
| `steps` | `list[str]` | `[]` | آرشیو `step`/`at` |
| `_total` | `int` | ۰ | تنها آرگومان `plan`، هیچ‌جا خوانده نمی‌شود |
| `stopping` | `bool` | `False` | پرچم توقف که ماژول‌ها چک می‌کنند |

| متد | خط | ورودی | خروجی | منطق |
|---|---|---|---|---|
| `log` | ۳۹–۴۰ | `line: str` | — | `str(line)` را به `lines` می‌افزاید |
| `step` | ۴۲–۴۳ | `line: str` | — | به `steps` می‌افزاید |
| `plan` | ۴۵–۴۶ | `total: int` | — | `_total` را ست می‌کند |
| `at` | ۴۸–۴۹ | `index, now` | — | `f"[{index}] {now}"` را به `steps` می‌افزاید |
| `events` | ۵۱–۵۶ | — | `list[dict]` | هر خط `lines` که با `event:` شروع شود را `json.loads` می‌کند — مبدأ خطوط `event:{json}` که UI مصرف می‌کند |

**`class FakeProject` (خط ۵۹–۷۷)** — جانشین پروژه (docstring خط ۶۰: «The same stand-in `tests/test_runtime_repair.py` uses, plus engine»). سازنده (۶۲–۷۱): `root` را Path می‌کند، `src = root/src` را می‌سازد (`parents=True, exist_ok=True`)، پوشهٔ `engine` را می‌سازد و مسیرهای `program_path`/`blueprint_path`/`proposal_path` (داخل `engine/`) و `session_path` (`root/session.json`) را می‌سازد (فقط مسیر؛ فایل‌ها بعداً توسط `_quick_project` نوشته می‌شوند). `activate` و `set_name` (۷۳–۷۷) عمداً no-op — همان دو متدی که `session`/`toolchain` از پروژهٔ واقعی صدا می‌زنند.

**`class StubAsk` (خط ۱۵۹–۱۷۳)** — جانشین شمارنده‌دارِ `ask_ai` (docstring: «An `ask_ai` stand-in that counts and can be scripted per call»).

| صفت | نقش |
|---|---|
| `replies` | صف پاسخ‌ها (کپی از ورودی) |
| `calls` | شمارندهٔ کال — ستون اصلی assertهای سقف |
| `prompts` | آرشیو پرامپت‌های رسیده (اینجا فقط ذخیره می‌شود) |

`__call__(self, prompt, system="", max_tokens=0, **kwargs)` (۱۶۷–۱۷۳): کال را می‌شمارد، پرامپت را آرشیو می‌کند؛ اگر صف خالی باشد `AssertionError("the stub ran out of replies")` می‌پراند — یعنی هر «تمام‌شدن پاسخ» خودش شکست تست است و سقف رفتاری را نشانه می‌گیرد؛ پاسخِ callable را صدا می‌زند وگرنه همان رشته را برمی‌گرداند.

**`class FakeConfig` (خط ۵۸۲–۵۸۷)** — جانشین `core.config.Config` برای `Session`: `base_dir` و `output_dir = base/"output"` را نگه می‌دارد و `data` را با `{"api": {"url": "http://stub/v1/", "key": key, "model": "m"}}` و `key="k"` پیش‌فرض می‌سازد — کمتر از هر چیزی که `Session` در مسیرهای تست‌شده می‌خواند.

**`class SyncRegistry` (خط ۵۹۰–۶۰۷)** — رجیستری همگام (docstring خط ۵۹۱: «Runs the work function inline, the way `tests/test_session.py` does»). `active()` → `None` (۵۹۶–۵۹۷). `start(kind, work, *, label="")` (۵۹۹–۶۰۷): با `SimpleNamespace` شئ job می‌سازد (`id="job123"`، `label`، `kind`، متدهای `plan`/`at`/`log`/`step` همگی lambda-بی‌اثر، `stopping=False`)، نتیجهٔ `work(self.job)` را مستقیم (بدون thread) در `self.job.result` می‌نهد و همان job را برمی‌گرداند — رفتار jobs واقعی بدون موازی‌کاری.

### ۵.۲ توابع و فیکسچرهای کمکی

**`_write(src: Path, relative: str, text: str) -> None` (خط ۱۰۵–۱۰۸)** — والد مسیر نسبی را می‌سازد (`parents=True`) و `textwrap.dedent(text)` را با `encoding="utf-8"` می‌نویسد؛ واحد ساخت همهٔ فایل‌های درخت قلابی.

**`_quick_project(tmp_path: Path, *, broken: bool = False, depth: str = "quick") -> FakeProject` (خط ۱۱۱–۱۵۶)** — درخت بیلد quick را می‌سازد (docstring ۱۱۳–۱۱۸: «backend core, no frontend machinery»؛ حالت `broken` یعنی «backend/broken.py is invalid Python *and* is imported by app.py, so the tree's first import is where it dies -- the exact shape the repair pass exists for»). گام‌ها: `FakeProject(tmp_path)`؛ نوشتن `backend/__init__.py` خالی (۱۲۰)؛ در حالت `broken` نوشتن `backend/broken.py` با محتوای نامعتبر `"this is not python ("` (۱۲۲) و `backend/app.py`ای که `from . import broken  # noqa: F401` دارد (۱۲۳–۱۳۶) و `create_app()` با `GET /api/menu` می‌سازد؛ در حالت سالم همان `app.py` بدون import شکسته (۱۳۸–۱۴۹)؛ نوشتن `program.json` با `{"source": {"project_name": "رستوران نمونه", "depth": depth}, "instructions": [], "todo": []}` (۱۵۰–۱۵۳)؛ نوشتن `blueprint.json` = `BLUEPRINT` (۱۵۴) و `proposal.json` = `PROPOSAL` (۱۵۵).

**`_patch_reply(path: str, new_text: str) -> str` (خط ۱۷۶–۱۷۸)** — پاسخ مدلِ وصله‌ده را شبیه‌سازی می‌کند: `f"PATH: {path}\n```{lang}\n{new_text}```"` که `lang` بر اساس پسوند `.py` → `python` وگرنه `html` است — یعنی قفلِ فرمت پچِ `PATH:`+فنس است که `live_edit` پارس می‌کند.

**فیکسچر `no_servers` (خط ۲۲۹–۲۵۳)** — docstring: «No real server in a test process: record start/stop/smoke instead» و نکتهٔ مهم (۲۳۳–۲۳۵): «The runtime module is patched directly -- every lazy `from . import runtime` inside toolchain and live_edit gets this same module object». سه شمارندهٔ `{"start": 0, "stop": 0, "smoke": 0}` را نگه می‌دارد و `runtime.start` (۲۳۸–۲۴۰ → `Step("serve", True, "http://localhost:5150/")` و شمارش)، `runtime.stop` (۲۴۲–۲۴۴ → `True`) و `runtime.smoke_probe` (۲۴۶–۲۴۸ → `Step("smoke", True, "GET / -> 200, 100 bytes")`) را با `monkeypatch` جایگزین می‌کند؛ دیکشنری شمارنده‌ها را برمی‌گرداند.

**فیکسچر `live_site` (خط ۴۰۱–۴۳۲)** — «A built quick site, published, with the runtime faked out». گام‌ها: پروژهٔ quick سالم (۴۰۴)؛ `Editor(str(project.src))` (۴۰۵)؛ خروجی `quickbuild.render_site(project)` مرتب‌شده با `editor.overwrite` در درخت `src` نوشته می‌شود (۴۰۶–۴۰۷)؛ `toolchain.publish(project.src, output_dir)` پیش‌نمایش را می‌سازد (۴۰۸–۴۰۹)؛ سه فیک `runtime.start/stop/smoke_probe` با شمارنده‌های `restarts/stopped/smokes` (۴۱۱–۴۲۹) که `fake_smoke` رویت‌پذیر است: `ok = calls.get("smoke_ok", True)` (۴۲۳) تا تست‌ها بتوانند smoke را قرمز کنند؛ خنثی‌سازی `live_edit._probe_routes` با lambda → `[]` (۴۳۰–۴۳۱؛ توضیح خط ۴۳۰: «Route probes would hit a real port; there is no server in tests»)؛ بازگرداندن `(project, output_dir, calls)`.

**`_session(tmp_path, project)` (خط ۶۱۰–۶۱۴)** — `FakeConfig(tmp_path)` + `SyncRegistry` + `S.Session(config, project=project, registry=registry)` را می‌سازد و سه‌تایی برمی‌گرداند (در عمل هر چهار تستِ بخش session سه‌خطی خود را inline تکرار می‌کنند و این helper بلااستفاده است — یافتهٔ بخش ۷).

### ۵.۳ تست‌ها (هر تست: نام | سناریو | گام‌ها | assertهای کلیدی | قرارداد قفل‌شونده)

**۱. `test_the_template_pack_has_exactly_ten_templates` (خط ۱۸۵–۱۸۹)**
| نام | سناریو | گام‌ها | assertهای کلیدی | قرارداد قفل‌شونده |
|---|---|---|---|---|
| بستهٔ قالب دقیقاً ۱۰ عضو | کاتالوگ quickbuild | `quickbuild.catalog()`؛ مقایسه با `quickbuild.TEMPLATES` | `len(catalog)==10`؛ `len(TEMPLATES)==10`؛ مجموعهٔ `t["id"]`ها == کلیدهای `TEMPLATES` | تعداد قالب‌های wheel = ۱۰ و یکدستی کاتالوگ با دیکشنری قالب‌ها |

**۲. `test_every_template_renders_a_whole_escaped_page` (خط ۱۹۲–۲۰۰)**
| نام | سناریو | گام‌ها | assertهای کلیدی | قرارداد قفل‌شونده |
|---|---|---|---|---|
| هر قالب صفحه‌ای کامل و escape‌شده رندر می‌کند | پروژهٔ quick، همهٔ مدخل‌های page_plan | برای هر entry: `quickbuild._page(_context(project), page_plan(project), entry)` | شروع با `<!DOCTYPE html>`؛ `<style>` و `</html>` داخل خروجی؛ `"<script>alert" not in html` | هر صفحهٔ رندرشده سند HTML کامل است و دادهٔ مدل‌نوشته هرگز raw عبور نمی‌کند (کامنت ۱۹۹: «Model-written data crosses escaped, never raw») |

**۳. `test_pick_template_matches_screens_and_falls_back` (خط ۲۰۳–۲۰۸)**
| نام | سناریو | گام‌ها | assertهای کلیدی | قرارداد قفل‌شونده |
|---|---|---|---|---|
| تطبیق هیوریستیک قالب و fallback | سه screen ورودی | `pick_template` با نام/purpose انگلیسی، فارسی و نام ناشناس | `("Contact us","contact form")→"contact"`؛ `("Pricing plans","توضیح تعرفه")→"pricing"`؛ `{"name":"Mystery page"}→"fallback"` | تطبیق کلیدواژه‌ای دوزبانه و مسیر fallback برای صفحهٔ ناشناس |

**۴. `test_render_site_produces_index_plus_one_page_per_screen` (خط ۲۱۱–۲۲۲)**
| نام | سناریو | گام‌ها | assertهای کلیدی | قرارداد قفل‌شونده |
|---|---|---|---|---|
| خروجی رندر: index + یک صفحه به‌ازای هر screen | پروژهٔ quick | `pages = quickbuild.render_site(project)` | `set(pages) == {"frontend/dist/index.html","frontend/dist/menu.html","frontend/dist/contact.html"}`؛ نام «رستوران نمونه» در index؛ `'dir="rtl"'` در index؛ `"/api/menu"` در index؛ `index.count("fetch(") <= 1` | نقشهٔ مسیر خروجی، تزریق نام از brief، RTL از `content_language`، جدول endpoint و محدودیت fetch به ویجت خود صفحه (کامنت ۲۲۱–۲۲۲) |

**۵. `test_quick_build_publishes_ssr_pages_without_venv_or_npm` (خط ۲۵۶–۲۷۳)**
| نام | سناریو | گام‌ها | assertهای کلیدی | قرارداد قفل‌شونده |
|---|---|---|---|---|
| بیلد quick صفحات SSR را بدون venv/npm منتشر می‌کند | پروژهٔ سالم + `no_servers` | `toolchain.build(project, output_dir, job=FakeJob(), ask=None)` | `result["ok"] is True`؛ `result["mode"]=="quick"`؛ `pip`/`npm install`/`npm run build` در نام گام‌ها نیستند؛ `ssr`/`publish`/`serve` هستند؛ `index.html` و `menu.html` در output فایل‌اند؛ manifest (`toolchain.PUBLISH_MANIFEST`) `index.html` را در `files` دارد | گرید گام‌های quick (نبود pip/npm، بودن ssr→publish→serve) و انتشار با manifest |

**۶. `test_quick_build_does_not_reach_for_a_venv` (خط ۲۷۶–۲۸۰)**
| نام | سناریو | گام‌ها | assertهای کلیدی | قرارداد قفل‌شونده |
|---|---|---|---|---|
| quick سراغ venv نمی‌رود | پروژهٔ quick | همان `toolchain.build` | `not (project.src / ".venv").exists()` | هیچ `.venv`ای در درخت پروژهٔ quick ساخته نمی‌شود |

**۷. `test_quick_build_degrades_when_the_backend_never_imports` (خط ۲۸۳–۲۹۸)**
| نام | سناریو | گام‌ها | assertهای کلیدی | قرارداد قفل‌شونده |
|---|---|---|---|---|
| بک‌اند شکسته بیلد را بلاک نمی‌کند | `_quick_project(broken=True)`؛ `StubAsk(["still not python"] * 4)` (کامنت ۲۸۷–۲۸۸: «Each rejected rewrite costs up to two calls inside one round») | `toolchain.build` با stub | `ok is True`؛ `degraded is True`؛ `any("does not import" in d for d in degradations)`؛ `index.html` منتشر شده؛ `not no_servers["start"]` | اهمال‌به‌جای‌شکست: صفحات منتشر می‌شوند، پیام degradation صادقانه می‌آید و سرویسی که import نمی‌کند استارت نمی‌خورد («pages ship, honesty stays» — docstring ۲۸۵) |

**۸. `test_quick_repair_is_capped_at_two_rounds` (خط ۳۰۱–۳۱۵)**
| نام | سناریو | گام‌ها | assertهای کلیدی | قرارداد قفل‌شونده |
|---|---|---|---|---|
| شکستی که دو دور واقعی را زنده می‌گذرد دیگر کال خرج نمی‌کند | پروژهٔ شکسته؛ `StubAsk(["still not python"] * 10)`؛ `FakeJob` | `toolchain.build` | `stub.calls <= 4` (با کامنت صریح ۳۰۹–۳۱۱: «Literal bounds, not the module constants… Two rounds × two attempts per file is the call ceiling»)؛ `(result.get("repairs") or {}).get("import")` → `outcome.get("rounds", 0) <= 2`؛ `degraded is True` | سقف دو دور ترمیم quick با عدد لفظی (نه ثابت ماژول) و سقف ۴ کال حاصل از ۲ دور × ۲ تلاش درون‌فایلی |

**۹. `test_quick_build_repairs_when_the_fix_lands` (خط ۳۱۸–۳۳۱)**
| نام | سناریو | گام‌ها | assertهای کلیدی | قرارداد قفل‌شونده |
|---|---|---|---|---|
| ترمیمِ موفق → import، publish، serve و smoke | پروژهٔ شکسته؛ `StubAsk([_patch_reply("backend/broken.py", "VALUE = 41\n")])` | `toolchain.build` | `ok is True`؛ `degraded is False`؛ `no_servers["start"] == 1 and no_servers["smoke"] == 1`؛ `"backend/broken.py" in outcome["fixed"]` | مسیر شادِ ترمیم: فیکس واقعی بیلد را سبز می‌کند و در گزارش `repairs.import.fixed` ثبت می‌شود (docstring ۳۱۹: «A repair that names a real fix imports, publishes, serves and smokes») |

**۱۰. `test_quick_build_reports_stage_telemetry` (خط ۳۳۴–۳۴۱)**
| نام | سناریو | گام‌ها | assertهای کلیدی | قرارداد قفل‌شونده |
|---|---|---|---|---|
| تلمتری مرحلهٔ build گزارش می‌شود | پروژهٔ سالم | `toolchain.build`؛ `result["telemetry"]` | `telemetry["stage"]=="build"`؛ `telemetry["seconds"] < toolchain.QUICK_MAX_SECONDS`؛ `{"calls","retries","seconds","degraded"} <= set(telemetry)` | شکل تلمتری مرحله + زیرسقف زمانی ۷۲۰ ثانیه‌ای spec برای بیلد quick |

**۱۱. `test_standard_depth_never_takes_the_quick_path` (خط ۳۴۴–۳۶۰)**
| نام | سناریو | گام‌ها | assertهای کلیدی | قرارداد قفل‌شونده |
|---|---|---|---|---|
| مسیر استاندارد دست‌نخورده است (docstring ۳۴۶: «The standard path is untouched») | `_quick_project(depth="standard")`؛ `quickbuild.render_site` با `boom` پچ می‌شود که `AssertionError` می‌پراند | `toolchain.build` با پروژهٔ بدون venv/npm — طبق کامنت ۳۵۵–۳۵۶ در install شکست می‌خورد (رفتار قدیمی) | `"quick" not in seen`؛ `result.get("mode") != "quick"` | depth=standard هرگز وارد رندر SSR quick نمی‌شود |

**۱۲. `test_stage_budget_refuses_after_the_call_ceiling` (خط ۳۶۷–۳۷۷)**
| نام | سناریو | گام‌ها | assertهای کلیدی | قرارداد قفل‌شونده |
|---|---|---|---|---|
| سقف کال → رد با AIError | `budget.StageBudget("edit", 2, 120)`؛ `ask = wrap_ask(lambda: "ok")` | دو کال موفق، کال سوم | کال‌های ۱و۲ `"ok"`؛ `pytest.raises(lib.AIError)` روی سوم؛ `budget_obj.calls == 2`؛ `degraded is True` | StageBudget با `("edit", 2, 120)` سقف کال را دقیق اجرا و رد را با `lib.AIError` اعلام می‌کند |

**۱۳. `test_stage_budget_refuses_after_the_time_ceiling` (خط ۳۸۰–۳۸۹)**
| نام | سناریو | گام‌ها | assertهای کلیدی | قرارداد قفل‌شونده |
|---|---|---|---|---|
| سقف زمان صفر → رد از همان کال اول | `StageBudget("edit", 10, 0.0)` (کامنت: «no seconds at all») | یک کال | `pytest.raises(lib.AIError)`؛ `calls == 0`؛ `telemetry()["degraded"] is True` | بودجهٔ زمانی تمام‌شده حتی یک کال هم اجازه نمی‌دهد و تلمتری degraded صادق است |

**۱۴. `test_stage_budget_telemetry_matches_the_spec_shape` (خط ۳۹۲–۳۹۴)**
| نام | سناریو | گام‌ها | assertهای کلیدی | قرارداد قفل‌شونده |
|---|---|---|---|---|
| شکل تلمتری مطابق spec | `StageBudget("build", 8, 720).telemetry()` | — | `set(telemetry) >= {"stage","calls","retries","seconds","degraded"}` | پنج کلید حداقلی تلمتری (سنجش با `>=`، پس کلید اضافه مثل `degradations` نمی‌شکند) |

**۱۵. `test_edit_cycle_patches_rebuilds_and_emits_the_event_sequence` (خط ۴۳۵–۴۵۹)**
| نام | سناریو | گام‌ها | assertهای کلیدی | قرارداد قفل‌شونده |
|---|---|---|---|---|
| چرخهٔ ویرایش: وصله + ریبیلد + دنبالهٔ event | فیکسچر `live_site`؛ خواندن `contact.html`، جایگزینی «Contact us» با «Contact us (edited)»؛ `StubAsk([_patch_reply(...)])` | `live_edit.run_edit(project, "تیتر صفحهٔ تماس را عوض کن", job=FakeJob(), ask=stub, output_dir=output_dir)` | `ok is True`؛ `applied == ["frontend/dist/contact.html"]`؛ `stub.calls == 1` (کامنت ۴۴۷: «≤2 calls»)؛ دنبالهٔ event دقیقاً `["edit_started","patched","rebuilt","preview_ready"]` و همه دارای `eta_s`؛ `"contact.html" in (output_dir/"contact.html")` (هات‌ریبیلد همان صفحه)؛ `calls["restarts"] == 0` (صفحه restart نمی‌خواهد)؛ `telemetry["seconds"] < live_edit.MAX_SECONDS`؛ مسیر فایل در `Editor(...).journal` هست | دنبالهٔ رویداد مصرفی UI با ETA، سقف ۱ کال برای پیام شفاف، هات‌ریبیلد نرم برای HTML و ثبت در journal editor |

**۱۶. `test_edit_of_backend_code_restarts_and_smokes` (خط ۴۶۲–۴۷۴)**
| نام | سناریو | گام‌ها | assertهای کلیدی | قرارداد قفل‌شونده |
|---|---|---|---|---|
| ویرایش کد بک‌اند → restart + smoke | `live_site`؛ خواندن `backend/app.py`؛ replace «kabab»→«kabab koobideh»؛ `StubAsk([_patch_reply(...)])` | `run_edit(project, "نام غذا را اصلاح کن", ...)` | `ok is True`؛ `applied == ["backend/app.py"]`؛ `calls["restarts"] == 1 and calls["smokes"] == 1` | تشخیص نوع فایل: پایتون → ری‌استارت سرور و پروب smoke، برخلاف HTML |

**۱۷. `test_a_broken_backend_patch_is_rolled_back_whole` (خط ۴۷۷–۴۹۴)**
| نام | سناریو | گام‌ها | assertهای کلیدی | قرارداد قفل‌شونده |
|---|---|---|---|---|
| وصله‌ای که سایت را می‌شکند کامل برمی‌گردد (docstring ۴۷۸: «A patch that breaks the site is reverted to its savepoint») | `live_site`؛ `calls["smoke_ok"] = False` (۴۸۱)؛ وصله = فایل قبلی + `"\n# broken\n"` | `run_edit(project, "چیزی را عوض کن", ...)` | `ok is False`؛ `rolled_back == ["backend/app.py"]`؛ محتوای بعدی `== before` بایت‌به‌بایت (۴۹۰–۴۹۱)؛ `calls["restarts"] >= 2` (کامنت ۴۹۲: «down on the patch, up on the old code»)؛ آخرین event == `"preview_ready"` | rollback به savepoint با محتوای عیناً پیشین، دوبار ری‌استارت (پایین/بالا) و پیش‌نمایشِ نهایی حتی بعد از شکست |

**۱۸. `test_edit_never_spends_more_than_two_calls` (خط ۴۹۷–۵۰۹)**
| نام | سناریو | گام‌ها | assertهای کلیدی | قرارداد قفل‌شونده |
|---|---|---|---|---|
| سقف ۲ کال در حلقهٔ ویرایش | `StubAsk(["not a patch at all"] * 5)` | `run_edit(project, "عوضش کن", ...)` | `stub.calls <= live_edit.MAX_CALLS`؛ `applied == []`؛ `telemetry["calls"] <= MAX_CALLS`؛ اولین event `edit_started` و آخرین `preview_ready` | پاسخ بی‌صله چرخه را نمی‌کشد؛ سقف کال هم در استاب هم در تلمتری رعایت و دنبالهٔ event سالم است |

**۱۹. `test_edit_of_an_unusable_reply_answers_honestly` (خط ۵۱۲–۵۲۴)**
| نام | سناریو | گام‌ها | assertهای کلیدی | قرارداد قفل‌شونده |
|---|---|---|---|---|
| پاسخ بی‌وصله: کال خرج می‌شود، هیچ چیز عوض نمی‌شود، صادقانه می‌گوید (docstring ۵۱۳) | `StubAsk(["I am sorry, I cannot do that."] * 4)` | `run_edit(project, "یه چیز دیگه", ...)` | `applied == [] and ok is False`؛ `stub.calls <= MAX_CALLS`؛ محتوای `frontend/dist/index.html` بعد از عمل == قبل (۵۲۴) | عدم تغییر بی‌اجازه + `ok=False` صادقانه برای پاسخ بی‌اثر |

**۲۰. `test_quick_ceilings_are_the_spec_numbers` (خط ۵۲۶–۵۴۴)**
| نام | سناریو | گام‌ها | assertهای کلیدی | قرارداد قفل‌شونده |
|---|---|---|---|---|
| قفل اعداد spec (docstring ۵۲۷–۵۳۵ به نقل از `docs/fast-mode-spec.md §2`؛ «A PR that moves one of these is changing the spec and must say so on the epic -- the pin makes that impossible to do quietly») | بدون فیکسچر؛ فقط خواندن ثابت‌ها | — | `QUICK_MAX_CALLS == 8`؛ `QUICK_MAX_SECONDS == 720`؛ `QUICK_REPAIR_ROUNDS == 2`؛ `QUICK_AGENT_MAX_CALLS == 4`؛ `QUICK_AGENT_ROUNDS == 2`؛ `live_edit.MAX_CALLS == 2`؛ `live_edit.MAX_SECONDS == 120`؛ `live_edit.MAX_FILES == 2`؛ `len(quickbuild.TEMPLATES) == 10` | نُه سقف/عدد spec به‌صورت لفظی — سندی اجراشدنیِ جدول بودجهٔ fast-mode (توجه: `QUICK_AGENT_MAX_SECONDS` قفل نشده — یافتهٔ ۷.۴) |

**۲۱. `test_candidate_files_cap_at_two_matches` (خط ۵۴۷–۵۶۵)**
| نام | سناریو | گام‌ها | assertهای کلیدی | قرارداد قفل‌شونده |
|---|---|---|---|---|
| سقف فایل کاندید در هر پیام = ۲ (docstring ۵۴۸: «at most two candidates, whatever matches») | `TemporaryDirectory` + سه فایل با stemهای منطبق بر کلمات پیام: `contact.html`، `menu.html`، `app.html` | `picked = _candidate_files(editor, "contact menu app")` | `len(picked) <= live_edit.MAX_FILES`؛ `len(picked) == 2` | هیوریستیک انتخاب فایل هرگز بیش از `MAX_FILES` (۲) نامزد نمی‌دهد حتی وقتی سه تطبیق هست |

**۲۲. `test_a_valid_html_patch_reaches_the_preview` (خط ۵۶۸–۵۷۵)**
| نام | سناریو | گام‌ها | assertهای کلیدی | قرارداد قفل‌شونده |
|---|---|---|---|---|
| وصلهٔ HTML معتبر به پیش‌نمایش می‌رسد | `StubAsk([_patch_reply("frontend/dist/index.html", "<html><body><h1>جدید</h1></body></html>")])` | `run_edit(project, "عنوان اصلی را عوض کن", ...)` | `ok is True`؛ `"جدید" in (output_dir/"index.html").read_text()` | مسیر وصله→فایل output بدون واسطه؛ محتوای فارسی سالم عبور می‌کند |

**۲۳. `test_a_live_session_routes_a_substantive_message_to_an_edit_job` (خط ۶۱۷–۶۳۲)**
| نام | سناریو | گام‌ها | assertهای کلیدی | قرارداد قفل‌شونده |
|---|---|---|---|---|
| پیام معنادار در LIVE به job ویرایش می‌رود | `Session(config, project, SyncRegistry)`؛ `sess.data["state"] = S.LIVE; sess.save()`؛ `S.lib.ask_ai` با `StubAsk(["garbage reply"])` پچ می‌شود (کامنت ۶۲۵: «the inline edit must spend nothing») | `out = sess.handle("تیتر صفحهٔ تماس را عوض کن")` | `out["job"] or out["status"] == S.WORKING`؛ `sess.state == S.LIVE` (کامنت ۶۳۱: «settled back after the inline run»)؛ `registry.job.kind == "edit"` | روتینگ پیام معنادار در LIVE به job با `kind="edit"` و بازگشت وضعیت به LIVE بعد از اجرای inline (کال مدل session خرج نمی‌شود) |

**۲۴. `test_a_live_session_answers_smalltalk_with_zero_jobs` (خط ۶۳۵–۶۴۶)**
| نام | سناریو | گام‌ها | assertهای کلیدی | قرارداد قفل‌شونده |
|---|---|---|---|---|
| smalltalk در LIVE بدون job | همان چیدمان، بدون پچ ask | `sess.handle("سلام")` | `out["status"] == S.CHAT`؛ `registry.job is None` (کامنت ۶۴۶: «no call, no job») | سلام/تعارف هرگز job و کال نمی‌سازد؛ مسیر چت عادی |

**۲۵. `test_a_vague_short_message_asks_instead_of_editing` (خط ۶۴۹–۶۶۱)**
| نام | سناریو | گام‌ها | assertهای کلیدی | قرارداد قفل‌شونده |
|---|---|---|---|---|
| پیام مبهم کوتاه → نردبان شفاف‌سازی، بدون job (docstring ۶۵۰: «Non-substantive blur at LIVE gets the clarification ladder, no job») | همان چیدمان | `sess.handle("یه چیز دیگه")` | `out["status"] == S.CHAT`؛ `registry.job is None` | پیام بی‌معنا در LIVE به ویرایش تبدیل نمی‌شود — مرزِ «معنادار» بین تست ۲۳ و ۲۵ قفل است |

**۲۶. `test_live_editing_state_heals_to_live_when_no_job_runs` (خط ۶۶۴–۶۷۵)**
| نام | سناریو | گام‌ها | assertهای کلیدی | قرارداد قفل‌شونده |
|---|---|---|---|---|
| self-healing وضعیت خراب (docstring ۶۶۵: «A crash's fingerprint: LIVE_EDITING on disk, no thread behind it») | `sess.data["state"] = S.LIVE_EDITING; sess.save()` | `sess.handle("سلام")` | `sess.state == S.LIVE` | وضعیت یتیم `LIVE_EDITING` با اولین پیام به `LIVE` ترمیم می‌شود |

**۲۷. `test_edit_messages_exist_in_both_families` (خط ۶۷۸–۶۸۲)**
| نام | سناریو | گام‌ها | assertهای کلیدی | قرارداد قفل‌شونده |
|---|---|---|---|---|
| پیام‌های ویرایش در هر دو خانوادهٔ زبان | حلقهٔ چهار کلید | برای `edit_started`، `edit_done`، `edit_rolled_back`، `edit_nothing` | هر کلید در `S._MESSAGES["Persian"]` و `S._MESSAGES["English"]` هست | چهارگانِ پیام UI ویرایش دوزبانه و کامل است |

## ۶) پوشش ترتیبی فایل

| خطوط | چه چیزی هست | چرا لازم است |
|---|---|---|
| ۱–۱۵ | docstring ماژول | بیان چهار ادعای FC که بقیهٔ فایل آن‌ها را اثبات می‌کند — سند نیتِ تست |
| ۱۶–۲۸ | `from __future__` (۱۷)، importهای stdlib `json`/`textwrap`/`Path` (۱۹–۲۱)، `pytest` (۲۳)، `Editor` (۲۵)، import گروهی `lazarus.modules` با `session as S` و ادامه‌بک‌اسلش (۲۶–۲۷) | همهٔ نمادهای مصرفی فایل؛ import ماژولی (نه نماد) که آدرس‌دهی `monkeypatch.setattr(runtime, ...)` را ممکن می‌کند |
| ۲۹–۵۶ | کلاس `FakeJob` | جانشین سبک Job برای log/step/plan/at/events بدون jobs واقعی |
| ۵۷–۷۷ | کلاس `FakeProject` | درخت پروژهٔ قلابی با `src` و فایل‌های `engine/*.json`؛ سازگاری duck-typing با پروژهٔ واقعی |
| ۷۸–۹۳ | ثابت `BLUEPRINT` | blueprint ورودی رندر quick: ۲ endpoint و ۳ screen |
| ۹۴–۱۰۲ | ثابت `PROPOSAL` | brief فارسی؛ مبدأ `content_language` و RTL |
| ۱۰۳–۱۰۸ | `_write` | نوشتن dedent-شدهٔ utf-8 در درخت قلابی |
| ۱۰۹–۱۵۶ | `_quick_project` | سازندهٔ درخت کامل quick (سالم/شکسته، depth دلخواه) |
| ۱۵۷–۱۷۳ | `StubAsk` | استاب ask شمارنده‌دار با صف پاسخ و شکست صریح پس از اتمام |
| ۱۷۴–۱۷۸ | `_patch_reply` | مولد پاسخ پچ `PATH:`+فنس با تشخیص python/html |
| ۱۷۹–۱۸۹ | بنر «quickbuild: the template pack» + تست ۱ | قفل تعداد ۱۰ قالب |
| ۱۹۰–۲۰۰ | تست ۲ | سلامت و escape رندر تک‌تک قالب‌ها |
| ۲۰۱–۲۰۸ | تست ۳ | هیوریستیک انتخاب قالب + fallback |
| ۲۰۹–۲۲۲ | تست ۴ | نقشهٔ خروجی render_site و نشانه‌های RTL/نام/endpoint/fetch |
| ۲۲۳–۲۵۳ | بنر «the quick build path» (۲۲۵–۲۲۷) + فیکسچر `no_servers` | خنثی‌سازی سرور واقعی با شمارش start/stop/smoke |
| ۲۵۴–۲۷۳ | تست ۵ | گرید گام‌های بیلد quick + انتشار و manifest |
| ۲۷۴–۲۸۰ | تست ۶ | عدم ساخت `.venv` |
| ۲۸۱–۲۹۸ | تست ۷ | degrade به‌جای fail برای بک‌اندِ import‌نشو |
| ۲۹۹–۳۱۵ | تست ۸ | سقف دو دور ترمیم با مرزهای لفظی (۴ کال) |
| ۳۱۶–۳۳۱ | تست ۹ | مسیر موفق ترمیم → publish/serve/smoke |
| ۳۳۲–۳۴۱ | تست ۱۰ | تلمتری مرحلهٔ build و سقف ۷۲۰s |
| ۳۴۲–۳۶۰ | تست ۱۱ | مصونیت مسیر standard از مسیر quick |
| ۳۶۱–۳۷۷ | بنر «the stage budget» (۳۶۳–۳۶۵) + تست ۱۲ | رد با AIError پس از سقف کال (edit: 2/120) |
| ۳۷۸–۳۸۹ | تست ۱۳ | رد از کال اول با بودجهٔ زمانی صفر |
| ۳۹۰–۳۹۴ | تست ۱۴ | شکل حداقلی تلمتری |
| ۳۹۵–۴۳۲ | بنر «the chat edit loop» (۳۹۷–۳۹۹) + فیکسچر `live_site` | سایت quick منتشرشده با runtime قلابی و `_probe_routes` خنثی |
| ۴۳۳–۴۵۹ | تست ۱۵ | چرخهٔ کامل ویرایش HTML: دنبالهٔ event، سقف کال، هات‌ریبیلد، journal |
| ۴۶۰–۴۷۴ | تست ۱۶ | ویرایش پایتون → restart + smoke |
| ۴۷۵–۴۹۴ | تست ۱۷ | rollback کامل وصلهٔ شکننده |
| ۴۹۵–۵۰۹ | تست ۱۸ | سقف ۲ کال روی پاسخ بی‌وصله |
| ۵۱۰–۵۲۴ | تست ۱۹ | صادق‌گویی روی پاسخ غیرقابل‌استفاده |
| ۵۲۵–۵۴۴ | تست ۲۰ | قفل نُه عدد spec (بودجه‌ها و سقف‌ها) |
| ۵۴۵–۵۶۵ | تست ۲۱ | سقف ۲ کاندید فایل در هیوریستیک |
| ۵۶۶–۵۷۵ | تست ۲۲ | عبور وصلهٔ HTML معتبر تا پیش‌نمایش |
| ۵۷۶–۶۱۴ | بنر «the session side» (۵۷۸–۵۸۰) + `FakeConfig` (۵۸۲–۵۸۷) + `SyncRegistry` (۵۹۰–۶۰۷) + `_session` (۶۱۰–۶۱۴) | زیرساخت تست‌های session: config قلابی و رجیستری همگام |
| ۶۱۵–۶۳۲ | تست ۲۳ | روتینگ پیام معنادار LIVE → job ویرایش |
| ۶۳۳–۶۴۶ | تست ۲۴ | smalltalk → چت، بدون job/کال |
| ۶۴۷–۶۶۱ | تست ۲۵ | پیام مبهم → شفاف‌سازی، بدون job |
| ۶۶۲–۶۷۵ | تست ۲۶ | self-healing `LIVE_EDITING`→`LIVE` |
| ۶۷۶–۶۸۲ | تست ۲۷ | وجود ۴ کلید پیام ویرایش در فارسی و انگلیسی |

## ۷) بازبینی سخت‌گیرانه

1. **خط ۳۱۳–۳۱۴ — assert با مسیر پیش‌فرضِ بی‌صدا:** `(result.get("repairs") or {}).get("import") or {}` سپس `outcome.get("rounds", 0) <= 2`؛ اگر `toolchain` ساختار `repairs` را تغییر دهد یا کلید `"import"` جابه‌جا شود، شرط با مقدار پیش‌فرض `0 <= 2` vacuous-سبز می‌گذرد — تست فقط حالت تخطی را می‌بندد نه حضور گزارش را.
2. **خط ۲۸۹ — شکنندگی عمدی استاب:** `StubAsk(["still not python"] * 4)` بر فرض «هر دور حداکثر ۲ کال درون‌فایلی» (کامنت ۲۸۷–۲۸۸) است؛ هر تغییری در تعداد تلاش‌های درون‌فایلی، به‌جای assert معنادار، با `AssertionError("the stub ran out of replies")` از خود استاب می‌شکند — قفل رفتاری است ولی پیام خطا مبدأ واقعی را گم می‌کند.
3. **خط ۴۹۲ — قرارداد ری‌استارت فقط با `>= 2`:** کامنت می‌گوید «down on the patch, up on the old code» اما assert `>= 2` ری‌استارت سوم/اضافی را می‌پذیرد؛ `== 2` دقیق‌تر بود.
4. **خط ۵۳۶–۵۴۴ — سقفِ قفل‌نشده:** در تست قفل اعداد، `QUICK_AGENT_MAX_SECONDS` (۲۴۰.۰؛ `toolchain.py:82`) تنها سقف عددی quick است که پین نشده؛ تغییر بی‌سروصدای آن از این دروازه عبور می‌کند.
5. **خط ۳۴۰ — مقایسه با زمان واقعی:** `telemetry["seconds"] < QUICK_MAX_SECONDS` روی ثانیهٔ دیوارِساعت است؛ آفلاین عملاً همیشه سبز است ولی در محیط کندِ CPU ثانیه‌ها می‌توانند به ۷۲۰ نزدیک شوند (ریسک flaky تئوریک).
6. **خط ۱۹۶–۱۹۶ و ۵۵۳–۵۵۴ — ناسازگاری سبک:** در تست ۲۱ به‌جای فیکسچر استاندارد `tmp_path` از `tempfile.TemporaryDirectory` + `Path as _P` استفاده شده — بی‌دلیل و ناهماهنگ با بقیهٔ فایل؛ خطای احتمالی پاک‌سازی به context manager سپرده شده.
7. **خط ۶۱۰–۶۱۴ — helper مرده:** `_session` تعریف شده ولی هر چهار تستِ بخش session چیدمان را inline تکرار می‌کنند (۶۲۰–۶۲۲، ۶۳۷–۶۳۹، ۶۵۲–۶۵۴، ۶۶۷–۶۶۹) — کد تکراری و helper بی‌مصرف.
8. **خط ۴۴۷ — ناهم‌خوانی کامنت و assert:** کامنت «≤2 calls» ولی assert `stub.calls == 1` است؛ سقف ۲ فقط در تست ۱۸ (۵۰۵) جداگانه بسته می‌شود — خود این تست سقف را نمی‌بندد، «دقیقاً یک کال» را می‌بندد.
9. **خط ۱۹۹–۲۰۰ — پین ضد-XSS نمونه‌ای است:** فقط `"<script>alert" not in html`؛ اگر escape بشکند و payload دیگری (مثلاً `<script>fetch`) عبور کند این assert نمی‌گیرد — سیاست escape واقعی در quickbuild باید مستند/تست‌شدهٔ مستقل باشد.
10. **خط ۲۴۰/۴۱۵ — قفل سازندهٔ `toolchain.Step`:** هر دو فیکسچر `Step("serve", True, "...")` را با ترتیب موضعی می‌سازند؛ تغییر امضای `Step` در src همهٔ fakeها را یک‌جا می‌شکند (عمدی ولی پنهان — هیچ کمکی امضا را نام نمی‌برد).
11. **خط ۶۲–۷۷ — duck-typing شکنندهٔ `FakeProject`:** فقط `activate`/`set_name` no-op دارند؛ اگر `session`/`toolchain` متد جدیدی از پروژه بخواهند، شکست `AttributeError` با پیام گمراه‌کننده در وسط تست است (الگوی مشترک با `test_runtime_repair.py` — هماهنگ، ولی ریسک مشترک).
12. **خط ۸۲–۸۵ — endpoint بی‌پوشش:** `order_create`/`/api/orders` در `BLUEPRINT` هست ولی هیچ تستی آن را پروب یا در خروجی چک نمی‌کند (فقط `/api/menu` در ۲۲۰)؛ جدول endpoint فقط نیمه‌بسته است.
13. **خط ۴۵۳ — هات‌ریبیلد «فقط همان صفحه» نیمه‌بسته:** کپی‌شدن `contact.html` چک می‌شود اما assertی نیست که بقیهٔ صفحات (index/menu) دست‌نخورده مانده باشند — «nothing else was copied» (کامنت ۴۵۲) نصفه قفل است.
14. **خط ۶۲۶ — پچ سراسری `S.lib.ask_ai`:** monkeypatch روی attribute ماژول `lib` است (نه روی instance)؛ امن چون اجرا sync است، ولی اگر روزی Session کار را به thread بسپارد، stub از thread دیگر هم دیده می‌شود — نکته‌ای برای تست‌های آینده.

## ۸) اتصال‌ها

**این فایل چه می‌خواند/صدا می‌زند (سمت src):**
- `toolchain`: `build` (۲۶۱/۲۷۸/۲۹۲/۳۰۷/۳۲۵/۳۳۷/۳۵۷)، `publish` (۴۰۹)، `Step` (۲۴۰/۴۱۵)، `PUBLISH_MANIFEST` (۲۷۲)، سقف‌های `QUICK_*` (۳۴۰، ۵۳۶–۵۴۰).
- `quickbuild`: `catalog`/`TEMPLATES` (۱۸۶–۱۸۹)، `page_plan`/`_page`/`_context` (۱۹۴–۱۹۶)، `pick_template` (۲۰۴–۲۰۸)، `render_site` (۲۱۳، ۳۵۴، ۴۰۶).
- `budget.StageBudget` (۳۷۰/۳۸۳/۳۹۳)؛ `lib.AIError` (۳۷۴/۳۸۵)؛ `live_edit.run_edit`/`MAX_CALLS`/`MAX_SECONDS`/`MAX_FILES`/`_candidate_files` (۴۴۲+، ۵۰۵–۵۰۷، ۵۴۱–۵۴۳، ۵۴۹/۵۶۳).
- `runtime.start/stop/smoke_probe` — فقط به‌عنوان هدف monkeypatch (۲۵۰–۲۵۲، ۴۲۷–۴۲۹).
- `session as S`: `Session.handle` (۶۲۸/۶۴۳/۶۵۸/۶۷۳)، `state`/`data`/`save`، ثابت‌های `LIVE`/`LIVE_EDITING`/`CHAT`/`WORKING` (۶۲۳–۶۳۱، ۶۴۵، ۶۶۰، ۶۷۰–۶۷۵)، `_MESSAGES` (۶۸۰–۶۸۲)، `S.lib.ask_ai` (۶۲۶).
- `Editor.read/overwrite/journal` (۴۰۵–۴۰۷، ۴۳۷–۴۳۸، ۴۵۸–۴۵۹، ۴۶۴، ۴۸۰، ۴۹۰، ۵۱۵، ۵۲۴، ۵۵۵–۵۶۲).

**چه چیزی این فایل را ارجاع/اجرا می‌کند (Grep در src/ و tests/ و کل ریپو):**
- در `src/` هیچ import/ارجاعی وجود ندارد (قاعدهٔ تست‌ها)؛ اجرا با pytest (دروازهٔ تست پروژه) است.
- در `tests/` فایل مستقل است و فقط از سند خودش به `tests/test_runtime_repair.py` (خط ۶۰) ارجاع دارد (الگوی مشترک FakeProject)؛ همسایه‌های ناحیه: `test_quick_mode.py`، `test_web.py` (سطح HTTP edit)، `test_session.py`.
- در سندهای `project-map/` این فایل به‌عنوان مرجع قرارداد ۱۲ بار ارجاع شده: `toolchain.py.md:169`، `budget.py.md:68/92/95/126/145`، `live_edit.py.md:143`، `session.py.md:421`، `repair.py.md:259`، `lib.py.md:71/306`، `modules/__init__.py.md:75`، `compiler_engine.py.md:256`، `json/proposal_blank.json.md:28/114`.
- نام‌بردن `docs/fast-mode-spec.md §2` در خط ۵۳۰ — این فایل سندِ اجراشدنیِ جدول بودجهٔ همان spec است.
