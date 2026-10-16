# مستند کامل فایل `tests/test_fast_mode_ui.py`

> تولیدشده در بازبینی عمیق ۴-عاملی LAZARUS · commit 00c699e · tag v5.13.3 · 2026-10-16

## ۱) شناسنامه

| ویژگی | مقدار |
|---|---|
| مسیر | `tests/test_fast_mode_ui.py` |
| تعداد خطوط واقعی | ۴۳۵ (`wc -l`) |
| حجم | ۱۸٬۳۴۳ بایت |
| نوع فایل | ماژول تست pytest (پایتون) با یک هارنس Node.js درون‌رشته‌ای |
| جایگاه در پکیج | ناحیهٔ FD (Agent D — Fast Mode / UI)؛ همسایهٔ `test_web.py` و `test_web_security.py`؛ مستند project-map آن‌ها این فایل را مرجع قرارداد fm می‌دانند (`web/app.py.md:396`، `config.py.md:192`) |
| نقش یک‌خطی | قفل‌کردن قرارداد بلاک `fm` (منبع یگانهٔ حقیقت برای مود/بودجه/وضعیت سایت زنده)، استثنای واحد CSP پیش‌نمایش iframe، و تست دود صفحهٔ چت دوستونه — شامل اجرای واقعی اسکریپت صفحه زیر Node با DOM استاب |

Docstring ماژول (خط ۱–۱۰) سه ستون را تعریف می‌کند (نقل): «The fm block is the page's single source of truth for mode, budgets and the live-site state, so the tests pin it to config»؛ «The frame-ancestors tests pin the one CSP relaxation the preview iframe is allowed (and only that one)»؛ «The node harness at the bottom executes the page's real script against a stub DOM and walks the fake events a real pipeline will one day send».

## ۲) جایگاه در معماری

این فایل مرز قراردادِ «بک‌اند ← قالب چت» را می‌آزماید: صفحهٔ `/admin/chat` داده‌های خود را از بلاک `fm` می‌گیرد که `_fm_payload` در `web/app.py` می‌سازد (خطوط ۲۷۸–۳۰۶) و از `/api/chat-history` (۱۱۰۹) و داخل payload پول `/api/build/<job_id>` (۸۸۸) سفر می‌کند؛ تست‌های ۱۱۰–۱۳۵ و ۱۳۸–۲۰۸ دقیقاً همین مسیر و ضدسخت‌کدبودن اعداد را می‌بندند. ستون دوم امنیتی است: `output_csp`/`create_output_app`/`admin_frame_origins` در `web/app.py` (۶۷–۹۱، ۴۴۲، ۴۹۳) تنها استثنای مجاز CSP یعنی `frame-ancestors` برای هواپیمای admin را کنترل می‌کنند و تست‌های ۲۱۳–۲۷۵ «فقط همین یک» بودن استثنا را قفل می‌کنند. ستون سوم اجرای واقعی جاوااسکریپت صفحه زیر Node است (`NODE_HARNESS`، خط ۳۱۹–۴۱۴) — رویدادهای قلابیِ پایپ‌لاین به توابع واقعی `fmApply`/`updateStages`/`fmOnJobFinished`/`addScopeCard` صفحه داده می‌شود و رفتار iframe/کارت بودجه/چیپ‌ها از بیرون assert می‌شود. هیچ چیز این فایل به موتور (engine) دست نمی‌زند؛ تنها وابستگی‌های src آن `core.config` و `web.app` و `modules.jobs` (فقط در تست پول) هستند.

## ۳) وابستگی‌ها

| واردشده | از کجا | دقیقاً برای چه |
|---|---|---|
| `json` | stdlib | ساخت/نوشتن `config.json` باکی (شکل قدیمی) در تست migration (۹۹) |
| `re` | stdlib | `_CSRF_INPUT` (۲۳)، استخراج `<script>`ها در `_chat_script` (۳۱۰)، پاک‌سازی کامنت و جستجوی literal بودجه (۲۹۹–۳۰۵) |
| `shutil` | stdlib | `shutil.which("node")` برای skipif هارنس (۴۱۷) |
| `subprocess` | stdlib | اجرای `node` روی هارنس با `timeout=60` (۴۲۹–۴۳۱) |
| `threading` | stdlib | `Event` برای همگام‌سازی job قلابی در تست پول (۱۴۲–۱۶۵) |
| `types` | stdlib | `SimpleNamespace` برای session آشغال (۲۰۲–۲۰۵) |
| `pytest` | pytest | دو فیکسچر `app_ctx`/`auth_client` و `pytest.mark.skipif` (۴۱/۶۱/۴۱۷) |
| `FAST_MODE_DEFAULTS`، `Config` | `lazarus.core.config` | مرجع اعداد پیش‌فرض (۷۳–۸۲، ۱۰۲–۱۰۳) و ساخت config واقعی روی home قلابی (۴۴–۴۶، ۱۰۰) |
| `create_app` (درون‌تابعی) | `lazarus.web.app` | ساخت اپ main برای فیکسچر (۵۴–۵۵) |
| `jobs` (درون‌تابعی) | `lazarus.modules` | `jobs.registry.start` و `jobs.RUNNING` در تست پول (۱۴۰، ۱۵۰، ۱۶۳) |
| `FM_EDITS_MAX`، `_fm_payload` (درون‌تابعی) | `lazarus.web.app` | قرارداد برش ۱۲ چیپ و payload مستقیم (۱۷۱، ۱۸۸) |
| `OUTPUT_CSP`، `output_csp`، `create_output_app`، `admin_frame_origins` (درون‌تابعی) | `lazarus.web.app` | ستون CSP (۲۱۵–۲۱۹، ۲۲۳، ۲۳۷، ۲۵۴، ۲۶۴) |

## ۴) ثابت‌ها و متغیرهای سطح ماژول

| نام | نوع | مقدار/پیش‌فرض | نقش و اثر |
|---|---|---|---|
| `_CSRF_INPUT` | `re.Pattern` | `re.compile(r'name="csrf_token" value="([^"]+)"')` (خط ۲۳) | استخراج توکن CSRF از HTML صفحهٔ login — تنها راه POST معتبر در تست‌ها |
| `NODE_HARNESS` | `str` (raw) | خط ۳۱۹–۴۱۴ | اسکریپت کامل Node: DOM استاب + `eval` اسکریپت صفحه + شش سناریوی قلابی با خروجی `ok / FAIL` و پایان `HARNESS OK/HARNESS FAILED` |

دو فیکسچر (`app_ctx`، `auth_client`) و توابع کمکی در بخش ۵ تشریح شده‌اند. توجه: فیکسچرها به‌جای ثابت، توکن و کاربر (`ali`/`testpass123`) و `OUTPUT_URL` قلابی (`http://localhost:5200/`) را در بدنهٔ خود تعریف می‌کنند.

## ۵) کلاس‌ها و توابع

### ۵.۱ توابع و فیکسچرهای کمکی

**`_csrf_of(client) -> str` (خط ۲۶–۳۰)** — `GET /admin/login` را می‌گیرد (`get_data(as_text=True)`)، با `_CSRF_INPUT` جستجو می‌کند؛ اگر فیلد نبود `assert found, "login page rendered without a csrf_token field"`؛ گروه اول regex (توکن) برمی‌گردد.

**`_login(client, username="ali", password="testpass123")` (خط ۳۳–۳۸)** — `POST /admin/login` با `username`/`password`/`csrf_token = _csrf_of(client)`؛ پاسخ برگردانده می‌شود (۳۰۲ انتظاری در فیکسچر چک می‌شود).

**فیکسچر `app_ctx` (خط ۴۱–۵۸)** — «زمینهٔ اپ + config تازه». گام‌ها: `monkeypatch.setattr("pathlib.Path.home", lambda: tmp_path)` (۴۳)؛ `cfg = Config()` (۴۴)؛ دسترسی `cfg.generated_password` با `# noqa: B018 -- mirrors test_web's setup shape` (۴۵)؛ `cfg.complete_setup("ali", "testpass123")` (۴۶)؛ ساخت `cfg.output_dir` و نوشتن دو فایل قلابی خروجی: `index.html` = `<!DOCTYPE html>...GENERATED SITE...` و `style.css` = `body{color:red}` (۴۸–۵۲)؛ `from lazarus.web.app import create_app; app = create_app()`؛ `app.config.update(TESTING=True)` و `app.config["OUTPUT_URL"] = "http://localhost:5200/"` (۵۵–۵۷)؛ بازگرداندن `(app, cfg, "testpass123")`.

**فیکسچر `auth_client` (خط ۶۱–۶۸)** — از `app_ctx` فقط app را می‌گیرد، `app.test_client()` می‌سازد، `_login(c)` می‌زند و با `assert r.status_code == 302, f"login failed: {r.status_code}"` موفقیت را می‌بندد؛ سپس `c.csrf_token = _csrf_of(c)` را روی کلاینت می‌نهد (۶۷) و کلاینت را برمی‌گرداند.

**کلاس قلابی `Live` (درون‌تابعی، خط ۱۷۵–۱۸۰)** — session جعلی با `state = "live"` و `data = {"site_url": "http://localhost:5113/", "smoke": "GET / -> 200, 4120 bytes", "degraded": "سقف repair پر شد", "edits": ["تغییر"] * 20}` — ۲۰ چیپ برای آزمون برش به ۱۲.

### ۵.۲ تست‌ها (هر تست: نام | سناریو | گام‌ها | assertهای کلیدی | قرارداد قفل‌شونده)

**۱. `test_config_has_fast_mode_defaults` (خط ۷۳–۸۲)**
| نام | سناریو | گام‌ها | assertهای کلیدی | قرارداد قفل‌شونده |
|---|---|---|---|---|
| پیش‌فرض‌های fast-mode در نصب تازه (docstring: «A fresh install carries the spec's budgets, and only there») | home قلابی؛ `Config()` تازه | خواندن `cfg.data["fast_mode"]` | `default_depth == "quick"`؛ `total_seconds == 2000`؛ `max_calls == 17`؛ `set(stage_budgets) >= {"proposal","blueprint","build","install"}` | اعداد spec نصب تازه فقط از `FAST_MODE_DEFAULTS` می‌آیند (config.py:32–43) |

**۲. `test_config_migration_fills_fast_mode` (خط ۸۵–۱۰۵)**
| نام | سناریو | گام‌ها | assertهای کلیدی | قرارداد قفل‌شونده |
|---|---|---|---|---|
| مهاجرت config قدیمی (docstring: «A config written before Fast Mode picks the block up on first load») | نوشتن `~/.lazarus/config.json` با شکل قبل از Fast Mode (`build_depth: "standard"`, `is_first_run: False`, بدون `fast_mode`) | `Config()` روی همان base | `fm["total_seconds"] == FAST_MODE_DEFAULTS["total_seconds"]`؛ `fm["stage_budgets"] == FAST_MODE_DEFAULTS["stage_budgets"]`؛ `cfg.data["build_depth"] == "standard"` (کامنت ۱۰۴: «The operator's own choice is untouched») | مهاجرت بلاک را کامل و بدون دست‌زدن به انتخاب کاربر پر می‌کند |

**۳. `test_chat_history_ships_fm_block` (خط ۱۱۰–۱۲۰)**
| نام | سناریو | گام‌ها | assertهای کلیدی | قرارداد قفل‌شونده |
|---|---|---|---|---|
| درخواست اول صفحه fm می‌آورد (docstring: «The page's first request carries mode, budgets and site state») | `auth_client`؛ `GET /api/chat-history` → `get_json()["fm"]` | مقایسهٔ میدان‌به‌میدان با cfg | `fm["mode"] == cfg.data["build_depth"]`؛ `fm["budgets"] == stage_budgets`؛ `fm["total_seconds"]` و `fm["max_calls"]` برابر config؛ `fm["site"]["live"] is False`؛ `fm["site"]["output_url"] == "http://localhost:5200/"`؛ `fm["edits"] == []` | شکل کامل بلاک fm: mode/budgets/total_seconds/max_calls/site{live,output_url}/edits — همه از config، نه از هوا |

**۴. `test_fm_numbers_follow_config_not_hardcode` (خط ۱۲۳–۱۳۵)**
| نام | سناریو | گام‌ها | assertهای کلیدی | قرارداد قفل‌شونده |
|---|---|---|---|---|
| تغییر config → تغییر صفحه (docstring: «the no-hardcode rule, proven») | ست دستی `total_seconds=1000`، `max_calls=9`، `stage_budgets["blueprint"]=60`، `build_depth="standard"`؛ `cfg.save()` | `GET /api/chat-history` دوباره | `total_seconds == 1000`؛ `max_calls == 9`؛ `budgets["blueprint"] == 60`؛ `mode == "standard"` | هیچ عددی در مسیر payload سخت‌کد نیست؛ بلاک fm آینهٔ config است |

**۵. `test_poll_payload_carries_fm` (خط ۱۳۸–۱۶۵)**
| نام | سناریو | گام‌ها | assertهای کلیدی | قرارداد قفل‌شونده |
|---|---|---|---|---|
| پولِ حین اجرا هم fm دارد (docstring: «A running poll feeds the budgeted stage bar without a second request») | دو `Event` (`started`/`release`)؛ work قلابی که منتظر release می‌ماند؛ `jobs.registry.start("blueprint", work, label="blueprint")` | در حین running: `GET /api/build/{job.id}` → `get_json()` | `data["status"] == "working"`؛ `data["job_state"] == "running"`؛ `data["kind"] == "blueprint"`؛ `data["fm"]["mode"] in ("quick","standard")`؛ `data["fm"]["budgets"]["blueprint"] == 420`؛ `data["fm"]["site"]["output_url"] == "http://localhost:5200/"` | payload پول شامل بلاک fm بدون درخواست دوم؛ بودجهٔ blueprint پیش‌فرض ۴۲۰s در payload می‌آید؛ پاک‌سازی در `finally`: release + حلقهٔ ۱۰۰×۵۰ms تا پایان `RUNNING` (۱۶۰–۱۶۵) |

**۶. `test_fm_payload_reads_session_best_effort` (خط ۱۶۸–۱۹۴)**
| نام | سناریو | گام‌ها | assertهای کلیدی | قرارداد قفل‌شونده |
|---|---|---|---|---|
| خواندن best-effort از session (docstring ۱۶۹–۱۷۰: «read as empty before FC's edit loop exists, never raising») | مستقیم `_fm_payload(cfg, Live(), "http://localhost:5200/")`؛ سپس `_fm_payload(cfg, None, "")` | دو فراخوانی | زنده: `site["live"] is True`؛ `site["url"] == "http://localhost:5113/"`؛ `smoke == "GET / -> 200, 4120 bytes"`؛ `degraded == "سقف repair پر شد"`؛ `len(edits) == FM_EDITS_MAX` (۱۲ از ۲۰ — کامنت ۱۸۷: «a chip strip, not a wall»)؛ خالی: `live is False`، `url == ""`، `smoke == ""`، `edits == []` | نقش session به‌عنوان منبع site/smoke/degraded/edits + برش به `FM_EDITS_MAX` + صادق‌بودن خالی‌ها بدون exception |

**۷. `test_fm_payload_tolerates_junk_session_fields` (خط ۱۹۷–۲۰۸)**
| نام | سناریو | گام‌ها | assertهای کلیدی | قرارداد قفل‌شونده |
|---|---|---|---|---|
| session آشغال صفحه را نمی‌اندازد (docstring: «A malformed session file must not take the chat page down with it») | `SimpleNamespace` با `site_url: 12345`، `edits: "not-a-list"`، `smoke: {"not":"a string"}`، `degraded: ["nope"]` | `_fm_payload(cfg, junk, "")` | `site["url"] == ""` (کامنت ۲۰۷: «a non-string url is no url»)؛ `edits == []` و `smoke == ""` و `degraded == ""` | گرداندن نوع هر فیلد (دقیق‌سازی نوع در `_fm_payload`، app.py:۳۰۶) — شکست خوردن صفحات چت غیرممکن می‌شود |

**۸. `test_output_csp_default_stays_unembeddable` (خط ۲۱۳–۲۱۹)**
| نام | سناریو | گام‌ها | assertهای کلیدی | قرارداد قفل‌شونده |
|---|---|---|---|---|
| بدون اجداد مجاز → سیاست تاریخی (docstring: «the historical policy, byte for byte») | `output_csp()` و `output_csp([])` | — | `output_csp() == OUTPUT_CSP`؛ `"frame-ancestors 'none'" in` هر دو | پیش‌فرض غیرقابل embed؛ لیست خالی همان پیش‌فرض است (نه فضای خالی) |

**۹. `test_output_csp_opens_framing_only_for_named_origins` (خط ۲۲۲–۲۳۲)**
| نام | سناریو | گام‌ها | assertهای کلیدی | قرارداد قفل‌شونده |
|---|---|---|---|---|
| فقط فریم‌دادن باز می‌شود، هیچ دیوار دیگری (کامنت ۲۲۹: «Exactly one directive relaxes; the rest of the wall stands») | `output_csp(["http://localhost:5000","http://127.0.0.1:5000"])` | — | `"frame-ancestors http://localhost:5000 http://127.0.0.1:5000" in csp`؛ `"frame-ancestors 'none'" not in csp`؛ `connect-src 'none'` و `form-action 'none'` و `script-src 'self' 'unsafe-inline'` باقی‌اند | تنها رهاسازی CSP برای iframe پیش‌نمایش = frame-ancestors با مبدأهای نامی |

**۱۰. `test_output_app_serves_frame_ancestors_header` (خط ۲۳۵–۲۴۹)**
| نام | سناریو | گام‌ها | assertهای کلیدی | قرارداد قفل‌شونده |
|---|---|---|---|---|
| هدر روی HTML تولیدشده (docstring: «The header on generated HTML names the admin plane as embedder») | `create_output_app(cfg.output_dir, frame_ancestors=["http://localhost:5000"])`؛ `TESTING=True` | `GET /preview/index.html` و `GET /preview/style.css` | CSP پاسخ HTML شامل `frame-ancestors http://localhost:5000`؛ روی CSS «هیچ CSP» نیست (۲۴۸–۲۴۹: «Non-HTML carries no CSP at all (as before)») | هدر CSP فقط روی HTML سرو می‌شود و مبدأ admin را نام می‌برد |

**۱۱. `test_output_app_without_ancestors_keeps_none` (خط ۲۵۲–۲۶۰)**
| نام | سناریو | گام‌ها | assertهای کلیدی | قرارداد قفل‌شونده |
|---|---|---|---|---|
| فراخوان بدون opt-in → سیاست غیرقابل embed (docstring: «Every caller that does not opt in keeps the un-embeddable policy») | `create_output_app(cfg.output_dir)` بدون آرگومان | `GET /preview/index.html` | `"frame-ancestors 'none'" in headers["Content-Security-Policy"]` | امضای سازندهٔ `create_output_app` بدون `frame_ancestors` رفتار تاریخی را حفظ می‌کند |

**۱۲. `test_admin_frame_origins` (خط ۲۶۳–۲۷۵)**
| نام | سناریو | گام‌ها | assertهای کلیدی | قرارداد قفل‌شونده |
|---|---|---|---|---|
| منطق مبدأهای مجاز admin | چهار فراخوانی `admin_frame_origins` | — | `("127.0.0.1", 5000) == ["http://localhost:5000","http://127.0.0.1:5000"]`؛ پورت `0` و `None` → `is None` (۲۶۸: «No port (the output app started standalone) -> no grant at all»)؛ برای `192.168.1.5:5000` هم `http://192.168.1.5:5000` هم `http://localhost:5000` هست؛ در خروجی `0.0.0.0` هیچ مبدأیی حاوی `"0.0.0.0"` نیست (۲۷۱: «A concrete LAN host is named as itself; 0.0.0.0 is not an origin») | قواعد اعطای embed: لوکال‌ها جفت‌شان، استقلال بدون پورت، حذف wildcard-جانشین 0.0.0.0 |

**۱۳. `test_chat_page_renders_two_column_shell` (خط ۲۸۰–۲۸۸)**
| نام | سناریو | گام‌ها | assertهای کلیدی | قرارداد قفل‌شونده |
|---|---|---|---|---|
| اسکلت AI Studio رندر می‌شود (docstring: «The AI Studio layout, the selector, the budget line, the panels») | `GET /admin/chat` | جستجوی ۱۴ نشانه در HTML: `fm-shell`، `fm-chat-col`، `fm-preview`، `fm-mode-pill`، `data-mode="quick"`، `data-mode="standard"`، `fmModePills`، `stage-budget`، `fmFrame`، `fmEditChips`، `fmStatusStrip`، `fm-mobile-tabs`، `setMode(`، `fmRefresh(` | هر needle با پیام `f"chat page lost {needle}"` | شناسه‌ها/کلاس‌ها/توابع JS اسکلت صفحه دوستونه قفل‌اند — تغییر نام هرکدام تست را آگاهانه می‌شکند |

**۱۴. `test_chat_page_ships_no_hardcoded_budget` (خط ۲۹۱–۳۰۵)**
| نام | سناریو | گام‌ها | assertهای کلیدی | قرارداد قفل‌شونده |
|---|---|---|---|---|
| بدون بودجهٔ سخت‌کد در صفحه (docstring ۲۹۲–۲۹۶: اعداد مشخصهٔ ۴۲۰/۹۶۰/۱۸۰ نباید بیرون از کامنت بیایند؛ ۲۰۰۰ms پول بودجه نیست و سقف کل با خوانش دینامیک چک می‌شود) | `script = _chat_script(page)`؛ `body = re.sub(r"//[^\n]*", "", script)` | جستجوی `\b420\b`/`\b960\b`/`\b180\b` در body؛ سپس حضور خوانش‌های `total_seconds`، `max_calls`، `budgets` | هیچ literal نبود باشد (`f"budget literal {literal} is hardcoded in the page script"`)؛ هر سه فیلد خوانده شود (`f"script never reads fm.{field}"`) | اعداد spec فقط از fm خوانده می‌شوند؛ اسکریپت باید دینامیک بخواند نه literal بنویسد |

**۱۵. `test_js_smoke_mode_card_and_preview_refresh` (خط ۴۱۷–۴۳۵) — با `NODE_HARNESS` (۳۱۹–۴۱۴)**
| نام | سناریو | گام‌ها | assertهای کلیدی | قرارداد قفل‌شونده |
|---|---|---|---|---|
| اجرای واقعی اسکریپت صفحه زیر Node (docstring ۴۲۰–۴۲۲: «Run the page's actual script under node with a stub DOM and walk the fake events») | استخراج اسکریپت با `_chat_script`؛ نوشتن آن و `NODE_HARNESS` در tmp_path؛ `subprocess.run(["node", harness, script], capture_output=True, text=True, timeout=60)` | `returncode == 0`؛ `"FAIL" not in stdout`؛ `"HARNESS OK" in stdout` | رفتار واقعی JS صفحه در شش سناریو (پایین) — skipif بدون node (۴۱۷–۴۱۸) |

هارنس (محتوای `NODE_HARNESS`) — DOM استاب «به‌اندازهٔ لازم و نه بیشتر» (کامنت ۳۲۱–۳۲۲: «A DOM just wide enough for the chat script: per-id singletons, generic element stubs, and nothing that could execute the page's logic for it»):
- `classList()` (۳۲۳–۳۲۶): Set با add/remove و `toggle(c, f)` دوسطحی (undefined = معکوس؛ بقیه صریح) و `contains`.
- `el(id)` (۳۲۷–۳۳۳): استاب عناصر با `style/dataset/children/textContent/className/removed`، `appendChild`، `remove`، `querySelector()` (هر بار عنصر تازه) و `addEventListener` بی‌اثر.
- `document` استاب (۳۳۵–۳۳۹): `getElementById` با singleton در `byId`، `createElement`، `querySelectorAll:()=>[]`، `body`.
- `Node={ELEMENT_NODE:1}` (۳۴۰)، `window.open` ثبت‌کنندهٔ `global.__opened` (۳۴۱)، `global.fetch=()=>Promise.reject(new Error('offline'))` (۳۴۲).
- `eval(fs.readFileSync(process.argv[2],'utf8'))` (۳۴۴) — اسکریپت واقعی صفحه بارگذاری و اجرا می‌شود؛ سپس `out`/`assert` محلی (۳۴۶–۳۴۷) که FAIL را هم چاپ و هم `process.exitCode=1` می‌کند.
- سناریو ۱ (۳۴۹–۳۶۷): `fmApply` با سایت زنده (`site.live:true, url:5100, output_url:5200`، `total_seconds:2000, max_calls:17`، `edits:['تیتر هیرو را عوض کن']`) → iframe از url runtime (۳۶۱)، کارت مود «۳۳» دقیقه و «۱۷» کال و «قابل‌نمایش» (۳۶۲–۳۶۴)، placeholder ویرایشی «تغییر» (۳۶۵)، یک چیپ (۳۶۶)، خط smoke در نوار وضعیت (۳۶۷).
- سناریو ۲ (۳۶۹–۳۷۶): `updateStages('live',{job_state:'running',kind:'install',done:3,total:5,now:'publishing',elapsed:1200})` → بودجهٔ ۹۶۰s = «۱۶:۰۰»، سپری ۱۲۰۰s = «۲۰:۰۰»، «فراتر» بودگی صریح، کلاس `on` روی `stageBar`.
- سناریو ۳ (۳۷۸–۳۸۲): `fmOnJobFinished({event:'preview_ready'})` → src فریم عوض می‌شود و `fm_refresh=` در آن هست (cache-bust).
- سناریو ۴ (۳۸۳–۳۹۲): `fmOnJobFinished({state:'live'})` هم رفرش می‌کند؛ ساعت با `Date.now` جابه‌جا و هر بار ۱۰۰۰ms پیش می‌رود (کامنت ۳۸۴–۳۸۵: «two refreshes in one real millisecond would share a cache-buster and the assertion would lie for timing reasons») تا cache-busterها متمایز باشند.
- سناریو ۵ (۳۹۴–۴۰۳): `addScopeCard()` → آخرین پیام در `chatMessages`، جعبه با `className === 'fm-scope-card'`، فرزند صفر «Quick» و فرزند یک «۱۷» — کارت scope یک کارت واقعی DOM با همان اعداد است.
- سناریو ۶ (۴۰۵–۴۰۹): `fmApply` با `site.live:false` → iframe از مبدأ استاتیک output (۵۲۰۰) پیش‌نمایش می‌گیرد (۴۰۹: «static output origin previews when not live»).
- پایان (۴۱۱–۴۱۳): چاپ گزارش و `HARNESS OK` یا `HARNESS FAILED`.

## ۶) پوشش ترتیبی فایل

| خطوط | چه چیزی هست | چرا لازم است |
|---|---|---|
| ۱–۱۰ | docstring ماژول | تعریف سه ستون تست: قرارداد fm، CSP پیش‌نمایش، هارنس Node |
| ۱۱–۲۰ | importها: json/re/shutil/subprocess/threading/types (۱۱–۱۶)، pytest (۱۸)، `FAST_MODE_DEFAULTS, Config` از core.config (۲۰) | همهٔ نمادهای مصرفی؛ فاصلهٔ import متمرکز |
| ۲۱–۳۰ | `_CSRF_INPUT` (۲۳) + `_csrf_of` (۲۶–۳۰) | استخراج CSRF از صفحهٔ login — پیش‌نیاز هر POST |
| ۳۱–۳۸ | `_login` | POST login با توکن؛ کاربر/رمز پیش‌فرض ali/testpass123 |
| ۳۹–۵۸ | فیکسچر `app_ctx` | home قلابی + Config کامل‌شده + فایل‌های output قلابی + اپ TESTING با OUTPUT_URL قلابی |
| ۵۹–۶۸ | فیکسچر `auth_client` | کلاینت لاگین‌شده با assertion 302 و ذخیرهٔ `c.csrf_token` |
| ۶۹–۸۲ | بنر «config: the single source» (۷۱) + تست ۱ | قفل پیش‌فرض‌های fast-mode روی نصب تازه |
| ۸۳–۱۰۵ | تست ۲ | مهاجرت config قبل از Fast Mode |
| ۱۰۶–۱۲۰ | بنر «the fm payload contract» (۱۰۸) + تست ۳ | شکل کامل fm در `/api/chat-history` |
| ۱۲۱–۱۳۵ | تست ۴ | اثبات no-hardcode از طریق تغییر config |
| ۱۳۶–۱۶۵ | تست ۵ | fm داخل payload پول `/api/build/<id>` با job thread واقعی + پاک‌سازی finally |
| ۱۶۶–۱۹۴ | تست ۶ | خوانش best-effort از session و برش ۱۲ چیپ + خالی‌های صادق |
| ۱۹۵–۲۰۸ | تست ۷ | تاب‌آوری در برابر فیلدهای session آشغال |
| ۲۰۹–۲۱۹ | بنر «the preview iframe's CSP» (۲۱۱) + تست ۸ | پیش‌فرض `frame-ancestors 'none'` بایت‌به‌بایت |
| ۲۲۰–۲۳۲ | تست ۹ | فقط frame-ancestors شل می‌شود؛ بقیهٔ دیوار CSP سرجایش |
| ۲۳۳–۲۴۹ | تست ۱۰ | هدر روی HTML تولیدشده و نبود CSP روی CSS |
| ۲۵۰–۲۶۰ | تست ۱۱ | سازندهٔ بدون opt-in → 'none' |
| ۲۶۱–۲۷۵ | تست ۱۲ | قواعد `admin_frame_origins` (جفت لوکال، پورت 0/None، حذف 0.0.0.0) |
| ۲۷۶–۲۸۸ | بنر «the page itself» (۲۷۸) + تست ۱۳ | ۱۴ نشانهٔ اسکلت صفحهٔ چت دوستونه |
| ۲۸۹–۳۰۵ | تست ۱۴ | ممنوعیت literalهای بودجه در اسکریپت + الزام خوانش fm |
| ۳۰۶–۳۱۴ | `_chat_script` | استخراج اسکریپت صفحه با نشانگر `const STAGES=` و شکست صریح اگر یافت نشد |
| ۳۱۵–۳۴۴ | بنر «the real script, executed» (۳۱۷) + آغاز `NODE_HARNESS` (۳۱۹): `fs`، `classList`، `el`، `byId`، `document`/`Node`/`window`/`fetch` استاب و `eval` (۳۴۴) | DOM استاب حداقلی و اجرای اسکریپت واقعی |
| ۳۴۵–۳۶۷ | `out`/`assert` محلی (۳۴۶–۳۴۷) + سناریو ۱ | سایت زنده: iframe runtime، کارت مود (۳۳/۱۷/قابل‌نمایش)، placeholder، چیپ، smoke |
| ۳۶۸–۳۹۲ | سناریوهای ۲–۴ | سہ‌گانهٔ بودجه (۱۶:۰۰/۲۰:۰۰/فراتر)، رفرش `preview_ready`، رفرش `state:'live'` با ساعت مصنوعی |
| ۳۹۳–۴۱۴ | سناریوهای ۵–۶ + پایان هارنس | کارت scope واقعی DOM و پیش‌نمایش استاتیک؛ خروجی `HARNESS OK/FAILED` |
| ۴۱۵–۴۳۵ | `skipif` بدون node (۴۱۷–۴۱۸) + `test_js_smoke_mode_card_and_preview_refresh` | اجرای subprocess با timeout=۶۰ و سه assert نهایی (returncode/بدون FAIL/HARNESS OK) |

## ۷) بازبینی سخت‌گیرانه

1. **خط ۲۹۹–۳۰۲ — پاک‌سازی کامنت ناقص در تست no-hardcode:** فقط `//`خطی حذف می‌شود (`re.sub(r"//[^\n]*", "", script)`)؛ کامنت بلوکی `/* */` و محتوای رشته‌ها حذف نمی‌شوند؛ اگر قالب روزی «420» را در رشته یا URL (مثلاً پارامتر `?x=420`) بنویسد، تست false-positive می‌کند و قالبِ بی‌گناه را سرزنش می‌کند — عکس آن (عبور سخت‌کد واقعی از داخل کامنت بلوکی) هم ممکن است.
2. **خط ۶۷ — `c.csrf_token` بلااستفاده در این فایل:** روی کلاینت ست می‌شود اما هیچ POST بعدی این فایل توکن را با آن ارسال نمی‌کند (تنها POST فایل، `_login` داخل خودش توکن می‌سازد) — ویژگی مردهٔ منسوب به «mirrors test_web's shape» که خواننده را به مسیر CSRF-protected گمراه می‌کند.
3. **خط ۳۴۲ — fetch استاب هارنس `Promise.reject` بی‌گیرنده می‌سازد:** هر `fetch` واقعی در اسکریپت صفحه یک unhandled rejection تولید می‌کند که در Node ≥ 15 به‌طور پیش‌فرض کرش process است؛ یعنی هارنس عملاً فقط اسکریپتی را می‌پذیرد که در این مسیرها fetch نکند یا خطا را بگیرد — محدودیت پنهانِ پوشش.
4. **خط ۴۱۷–۴۱۸ — skipif کورِ پوشش:** در runner بدون node، کل سناریوهای JS بی‌اجرای سبز می‌مانند؛ هیچ شمارش «skip» قراردادی گزارش نمی‌شود — ریسک بازگشتِ به‌عقب JS که فقط روی runner دارای node دیده می‌شود.
5. **خط ۳۱۲ — نشانگر شکنندهٔ `_chat_script`:** تشخیص اسکریپت صفحه با حضور `"const STAGES="` است؛ تغییر نام/شکل این ثابت در قالب → `AssertionError("chat script not found in the rendered page")` (۳۱۴) و شکست دو تست (۱۴ و ۱۵) با پیامی که ریشهٔ واقعی (قالب) را نمی‌گوید.
6. **خط ۱۵۸ — literal پیش‌فرض ۴۲۰ در تست پول:** `data["fm"]["budgets"]["blueprint"] == 420` با روحیهٔ no-hardcode خود فایل (۲۹۱–۳۰۵) در تضاد ظاهری است؛ این عدد مقدار پیش‌فرض `FAST_MODE_DEFAULTS` را قفل می‌کند نه صفحه را — تغییر آگاهانهٔ spec باید اینجا هم بشکند، ولی تمایز دو نوع قفل (config vs template) در کامنت نیامده.
7. **خط ۱۶۰–۱۶۵ — نشت بالقوه thread در مسیر شکست:** اگر `release.set()` بعد از timeout اجرا شود ولی job به هر دلیل از `RUNNING` خارج نشود، حلقهٔ ۱۰۰×۵۰ms تمام می‌شود و thread کار با `jobs.registry` سراسری زنده می‌ماند (تست بعدی روی همان registry می‌تازد)؛ همچنین `started.wait(5)` (۱۵۲) و `release.wait(5)` (۱۴۷) سقف‌های سختِ ۵ ثانیه‌ای‌اند — در runner کند ریسک flaky.
8. **خط ۳۶۲ — assert substring ضعیف:** `N.textContent.indexOf('33')` برای «۳۳ دقیقه» (۲۰۰۰s) حتی در متن‌هایی مثل «333» یا «۱۳۳» هم صادق است؛ اعداد فارسی/لاتین فرمت آینده هم رضایت می‌دهد — pin ضعیف اما کم‌شکننده.
9. **خط ۳۹۷–۳۹۸ — pin ساختاری عمیق DOM کارت scope:** `msg.children[1].children[0].children[0]` ساختار سه‌لایهٔ فرزندان را قفل می‌کند؛ هر بازآرایی بی‌اثرِ markup پیام‌ها تست ۵ هارنس را می‌شکند (عمدی ولی ترد) — تنها مکانیزم کنترل «کارت واقعی DOM» همین است.
10. **خط ۴۵ — عبارت بی‌اثر عمدی:** `cfg.generated_password  # noqa: B018` عملاً هیچ نمی‌کند (Config خودش صفت را در `config.py:109` ست می‌کند)؛ نگه‌داشتنش فقط «شبیه‌سازی شکل test_web» است — هزینهٔ ادراکی بدون اثر.
11. **خط ۲۷۲–۲۷۴ — نیمه‌پوشش LAN:** assert فقط «بودن» مبدأ host و localhost را می‌جوید و ترتیب/تکرار را نه؛ اگر `admin_frame_origins` بعداً localhost را حذف کند (تغییر تصمیم امنیتی) تست ۲۷۲ فقط به‌خاطر `in` می‌شکند اما قراردادِ «دقیقاً این لیست» بسته نمی‌شود.
12. **خط ۵۷ — `OUTPUT_URL` فقط در اپ main:** فیکسچر آن را ست می‌کند ولی تست‌های CSP خروجی (`create_output_app`) مستقل‌اند؛ توافق پنهان این است که `create_output_app` خودش frame_ancestors را از آرگومان می‌گیرد نه از config — اگر روزی خواندن از config اضافه شود، تست ۱۱ (بدون opt-in) دیگر همان تضمین را نمی‌دهد.

## ۸) اتصال‌ها

**این فایل چه می‌خواند/صدا می‌زند (سمت src):**
- `core.config`: `Config()` (۴۴/۷۶/۱۰۰)، `Config.hash_password` (۹۲)، `complete_setup` (۴۶)، `generated_password` (۴۵)، `data["fast_mode"]`/`build_depth`/`save` (۷۷–۸۱، ۱۲۶–۱۳۰، ۱۰۵)، `FAST_MODE_DEFAULTS` (۱۰۲–۱۰۳).
- `web.app`: `create_app` (۵۵)، `FM_EDITS_MAX`/`_fm_payload` (۱۷۱، ۱۸۲، ۱۹۱، ۲۰۶)، `OUTPUT_CSP`/`output_csp` (۲۱۵–۲۳۱)، `create_output_app` (۲۴۰، ۲۵۷)، `admin_frame_origins` (۲۶۶–۲۷۵)، روت‌های `/admin/login` (۲۷، ۳۴)، `/admin/chat` (۲۸۲، ۲۹۷)، `/api/chat-history` (۱۱۳، ۱۳۱)، `/api/build/<job_id>` (۱۵۳)، `/preview/index.html` و `/preview/style.css` (۲۴۵، ۲۴۹، ۲۵۹).
- `modules.jobs`: `jobs.registry.start("blueprint", work)` (۱۵۰) و `jobs.RUNNING` (۱۶۳) — تنها تماس این فایل با لایهٔ modules.

**چه چیزی این فایل را ارجاع/اجرا می‌کند (Grep در src/ و tests/ و کل ریپو):**
- در `src/` هیچ ارجاعی نیست؛ اجرا با pytest است (skipif node در ۴۱۷).
- سندهای `project-map/` این فایل را ۹ بار مرجع قرارداد دانسته‌اند: `web/app.py.md:396` (جدول نمادهای مصرفی: ۵۴–۵۵، ۱۷۱، ۱۹۹، ۲۱۵–۲۱۹، ۲۲۳–۲۲۵، ۲۳۷–۲۴۰، ۲۵۴–۲۵۷، ۲۶۴–۲۷۵)، `core/config.py.md:192`، `modules/__init__.py.md:75` (خط ۱۴۰: الگوی import زیرماژول)، `modules/budget.py.md:147` (مصرف UI از telemetry/degraded در ۱۷۹–۱۸۶)، `modules/session.py.md:427` (تست غیرمستقیم)، `modules/repair.py.md:260` (پیام «سقف repair پر شد» در ۱۷۹/۱۸۶)، `web/__init__.py.md:50`، `web/templates/admin.html.md:147` (استفاده از `/admin/chat` در ۲۸۲، ۲۹۷، ۴۲۳).
- هم‌خانواده‌های تست: `test_web.py` (شکل مشابه setup در فیکسچر — کامنت خط ۴۵)، `test_web_security.py`، `test_config.py`/`test_migration.py` (هم‌پوشان ستون config).
