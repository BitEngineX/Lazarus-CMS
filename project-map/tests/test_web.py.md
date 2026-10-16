# مستند کامل فایل `tests/test_web.py`

> تولیدشده در بازبینی عمیق ۴-عاملی LAZARUS · commit 00c699e · tag v5.13.3 · 2026-10-16

## ۱) شناسنامه

| ویژگی | مقدار |
|---|---|
| مسیر | `tests/test_web.py` |
| تعداد خطوط | 933 (خروجی `wc -l`؛ چون خط پایانی newline ندارد، 934 خطِ محتوایی) |
| حجم | 36468 بایت (`stat -c %s`) |
| نوع فایل | پایتون — ماژول تست pytest |
| جایگاه در پکیج | `tests/` — بزرگ‌ترین ماژول تست ریپو؛ لایهٔ قرارداد لایهٔ وب (Flask) |
| نقش یک‌خطی | قفل‌کردن رفتار دوتاییِ `src/lazarus/web/app.py` (اپ ادمین + اپ خروجی): روت‌ها، CSRF، احراز هویت، traversal، CSP، rate limit، فهرست خطا و رفتار job/session |

محتوای تستی: **65 تابع تست** (خروجی `rg -c "^def test_"` = 65) که ۳ دکوراتور `@pytest.mark.parametrize` روی ۳ تابع (4+4+4) آن‌ها 12 کیس اضافه می‌سازد → 77 کیس جمع‌شدهٔ pytest. علاوه بر آن 4 fixture و 7 helper/کلاس کمکی دارد که خودشان «کتابخانهٔ زیرساخت» سه ماژول تست دیگر هم هستند (بخش ۸).

## ۲) جایگاه در معماری

این فایل خارج‌ترین حلقهٔ تست پایپ‌لاین LAZARUS است: پایپ‌لاین chat → Proposal → Blueprint → ISA → ASM → executor → وب‌سایت، در نهایت دو artifact وب می‌سازد — اپ ادمین (`create_app`) و اپ خروجی استاتیک (`create_output_app`) — و این فایل رفتار هر دو را با `app.test_client()` (بدون شبکه، بدون اجرای موتور) قفل می‌کند. هیچ چیزی از `src/` این فایل را import نمی‌کند؛ برعکس، این فایل «تأمین‌کنندهٔ fixture» برای `test_cleanup.py`، `test_web_security.py` و `test_fonts.py` است (import مستقیم fixture/هاپر در سطح ماژول — بخش ۸) و الگوی setup آن در `test_fast_mode_ui.py` تقلید شده است. مالکیت مفهومی: قراردادهای امنیتی T1.2 (مرز اعتماد دو origin و سفر نکردن کلید به URL ناآشنا)، T5.2 (سخت‌سازی لاگین)، T5.4 (کاتالوگ خطا) و T5.5 (بهداشت state)؛ به‌علاوه رگرسیون‌های صداقت UI (بدون spinner ساختگی، بدون نسخهٔ هاردکد). اجرای این تست‌ها هیچ کال AI و هیچ اجرای موتور ندارد؛ تنها threading واقعی آن‌ها از `jobs.Registry` می‌آید.

## ۳) وابستگی‌ها

| واردشده | از کجا | دقیقاً برای چه |
|---|---|---|
| `re` | stdlib (خط 2) | کامپایل `_CSRF_INPUT` (9) و `re.findall` در `test_no_template_hardcodes_a_version` (385) |
| `pytest` | وابستهٔ dev (خط 4) | `fixture`، `mark.parametrize`، `raises` (در این فایل فقط fixture/parametrize؛ `pytest.raises` مستقیم استفاده نشده) |
| `Config` | `lazarus.core.config` (خط 6) | ساخت config واقعی روی `tmp_path` در `app_ctx` (46) و `cfg.__class__()` در 302/315 |
| `tomllib` / `tomli` | stdlib 3.11+ / backport (خطوط 421-423 داخل `_load_pyproject`) | پارس `pyproject.toml` برای دو تست نسخه |
| `Path` | `pathlib` (داخل تست‌ها: 377، 400، 430، 449) | مسیر `templates/` و ریشهٔ ریپو برای خواندن `pyproject.toml` |
| `create_app` | `lazarus.web.app` (خط 59 داخل `app_ctx`) | اپ ادمین واقعی روی config موقت |
| `create_output_app` | `lazarus.web.app` (خط 77 داخل `output_client`) | اپ خروجی استاتیک روی `cfg.output_dir` |
| `TokenBucket` | `lazarus.web.app` (خط 584) | تست سرریز سطل‌های rate limit |
| `LoginGuard` | `lazarus.web.app` (خط 781) | تست رقابت رشته‌ای جدول تلاش‌های ناموفق |
| `jobs` (ماژول) | `lazarus.modules.jobs` (597، 624، 732) | `Registry` واقعی، `_KEEP_FINISHED`، ثبت/انتظار job |
| `session` (ماژول) | `lazarus.modules.session` (656، 820، 836، 850، 865) | ثابت‌های state (40-44) و `Session.handle` برای monkeypatch |
| `AIError` | `lazarus.engine.lib` (خط 835) | شبیه‌سازی خطای AI برای کاتالوگ خطا |
| `ExecutionError` | `lazarus.modules.executor` (خط 849) | شبیه‌سازی خطای اجرا برای کاتالوگ خطا |
| `CompileError` | `lazarus.engine.compiler_engine` (خط 864) | شبیه‌سازی خطای کامپایل برای کاتالوگ خطا |
| `lazarus` | پکیج ریشه (369، 432، 451) | `__version__` برای تست نسخهٔ رندرشده و تطبیق pyproject |
| `lazarus.web` | پکیج وب (379، 401) | `__file__` برای رسیدن به پوشهٔ `templates/` |
| `requests` | وابستهٔ پروژه (خط 878) | `requests.exceptions.ConnectionError` برای تست ترجمهٔ خطای شبکه |
| `threading` | stdlib (729، 779) | Event آزادکنندهٔ job و 8 رشتهٔ hammer روی `LoginGuard` |
| `time` | stdlib (595، 622، 730) | polling انتظار برای اتمام job |
| `logging` | stdlib (خط 901) | هندلر ثبت‌کننده برای اثبات رسیدن traceback به logger سرور |

هیچ importی از `src/` در سطح ماژول جز `Config` وجود ندارد؛ بقیهٔ importها عمداً داخل تابع/fixture هستند تا هزینهٔ import فقط در تست‌های مربوط پرداخت شود.

## ۴) ثابت‌ها و متغیرهای سطح ماژول

| نام | نوع | مقدار/پیش‌فرض | نقش و اثر |
|---|---|---|---|
| `_CSRF_INPUT` | `re.Pattern` (خط 9) | `r'name="csrf_token" value="([^"]+)"'` | از HTML هر صفحهٔ فرم‌دار، مقدار `csrf_token` را بیرون می‌کشد؛ تنها مصرف‌کننده `_csrf_of` (20) |

غیر از این، فایل ثابت سطح ماژول ندارد؛ همهٔ داده‌های موردی (حملات traversal، مسیرهای پارامتری، لیبل‌ها) داخل دکوراتورها/تست‌ها literal شده‌اند.

## ۵) کلاس‌ها و توابع

### ۵.۱) helperها و fixtureها (کامل)

#### `_CSRF_INPUT` — ثابت، خط 9
بالا توضیح داده شد. گارد implicit: اگر login page فیلد csrf نداشته باشد، `_csrf_of` با assert پیام‌دار می‌میرد (21).

#### `def _csrf_of(client) -> str` — خطوط 12-22
- **ورودی:** هر test client فلاسک؛ **خروجی:** رشتهٔ توکن CSRF نشست.
- **منطق:** (1) GET `/admin/login` و گرفتن body متنی (19)؛ (2) جست‌وجوی `_CSRF_INPUT` (20)؛ (3) `assert found` با پیام `"login page rendered without a csrf_token field"` (21)؛ (4) برگرداندن گروه اول (22).
- **قرارداد:** توکن در session زندگی می‌کند و به هر تمپلیت تزریق می‌شود؛ پس یک GET برای mint کردنش کافی است (docstring 13-18). POST بعدی باید آن را برگرداند وگرنه `csrf_protect` (app.py:572) با 400 قبل از خودِ روت رد می‌کند.

#### `def _login(client, username="ali", password="testpass123") -> Response` — خطوط 25-30
POST فرم `/admin/login` با `username/password/csrf_token` که توکنش از `_csrf_of` همان client می‌آید (29). پاسخ موفق 302 است (توسط `auth_client` در 89 قفل می‌شود).

#### `def _post_json(client, path, payload) -> Response` — خطوط 33-40
POST با `json=payload` و هدر `X-CSRF-Token: client.csrf_token` (39-40). docstring صریح است: دوقلوی تست‌سوئیتِ wrapper فتچ `base.html` که به هر فراخوانی تغییر وضعیت، این هدر را اضافه می‌کند. پیش‌نیاز: client باید صفت `csrf_token` داشته باشد (فقط `auth_client` این‌طور است — 92).

#### `@pytest.fixture def app_ctx(tmp_path, monkeypatch) -> tuple[app, cfg, password]` — خطوط 43-65
- **گام‌ها:** (1) `pathlib.Path.home` → `tmp_path` (45) تا کل «خانهٔ» لازاروس (.lazarus/) ایزوله شود؛ (2) `Config()` و گرفتن `generated_password` (46-47)؛ (3) `complete_setup("ali", "testpass123")` (48)؛ (4) ساخت `output_dir` و بذرگذاری `index.html` با محتوای `GENERATED SITE` و `style.css` (50-54)؛ (5) نوشتن `secret.html` با `TOP SECRET` **خارج** از output_dir ولی داخل `tmp_path` — طعمهٔ traversal (56-57)؛ (6) `create_app()` با `TESTING=True` و `OUTPUT_URL = "http://localhost:5200/"` «انگار `__main__` اپ خروجی را بوت کرده» (59-64، ارجاع T1.2 در 62-63)؛ (7) بازگرداندن `(app, cfg, password)` (65).
- **عوارض جانبی:** نوشتن دیسک واقعی روی tmp؛ monkeypatch سراسری `Path.home` تا پایان تست.
- **نکته:** عنصر سوم (`password`) در هیچ unpack این فایل مصرف نمی‌شود (همیشه `_`)؛ الگوی setup در `test_fast_mode_ui.py:45` تقلید شده است.

#### `@pytest.fixture def client(app_ctx) -> FlaskClient` — خطوط 68-71
`app.test_client()` بدون لاگین — «کاربر ناشناس» برای تست 401/302.

#### `@pytest.fixture def output_client(app_ctx) -> FlaskClient` — خطوط 74-81
docstring: «origin خودِ سایت تولیدشده (T1.2): خروجی استاتیک، هیچ چیز دیگر». `create_output_app(cfg.output_dir)` + `TESTING=True` + test_client. این client هرگز CSRF ندارد چون اپ خروجی state ندارد.

#### `@pytest.fixture def auth_client(app_ctx) -> FlaskClient` — خطوط 84-93
(1) test_client تازه؛ (2) `_login` و `assert r.status_code == 302` با پیام شکست (88-89)؛ (3) mint دوبارهٔ توکن از صفحهٔ رندرشده و انبارش روی خود client به‌عنوان صفت پویا `c.csrf_token` (90-92) تا `_post_json` آن را بخواند؛ (4) برگرداندن client واردشده.

#### `def _load_pyproject() -> module` — خطوط 418-424
import شرطی `tomllib` و در `ModuleNotFoundError` (پایتون 3.10) `tomli` (420-423، ارجاع به dev extras در کامنت 422). خروجی: ماژول پارسر.

#### `class _FakeResp` — خطوط 484-490
- **صفات کلاس/نمونه:**

| عضو | نوع | نقش |
|---|---|---|
| `__init__(self, payload, status_code=200)` | سازنده | payload را در `self._payload` و کد را در `self.status_code` نگه می‌دارد |
| `json()` | متد | همان `_payload` را برمی‌گرداند (490) |

جایگزین پاسخ `requests` برای مسیرهایی که خروجی endpoint را JSON فرض می‌کنند.

#### `def _never_leaves(*args, **kwargs) -> NoReturn` — خطوط 493-494
`raise AssertionError("the request must never leave the machine")` — جایگزین `requests.get/post`؛ هر اتصال خارج از ماشین یعنی شکست قرارداد T1.2.

#### `def _finish(kind, payload=None, boom=None, *, done=3, total=3) -> Job` — خطوط 620-639
موتور شبیه‌سازی job برای گروه‌های «stage indicator» و «state hygiene»:
1. `work(job)` داخلی: `job.plan(total)`، `job.at(done, "working")`، اگر `boom` → `raise RuntimeError(boom)`، وگرنه برگرداندن `payload` (626-631).
2. `jobs.registry.start(kind, work, label=kind)` روی رجیستری **واقعی** چند-نخی (633).
3. حلقهٔ polling تا 300 بار با `time.sleep(0.02)` تا state از `running` خارج شود (634-637).
4. `assert state != "running"` با پیام `"job never finished"` (638) و برگرداندن `job` (639).
- **پیامد:** `payload["state"]` (وقتی داده شود) توسط مسیر job در session ثبت می‌شود — قرارداد `test_running_poll_reports_the_conversation_state`.

### ۵.۲) تست‌ها — قالب: «نام | سناریو | گام‌ها | assertهای کلیدی | چه قراردادی قفل می‌شود»

#### گروه A: باگ گزارش‌شده — روت preview (خطوط 96-119)

| نام (خط) | سناریو | گام‌ها | assertهای کلیدی | قرارداد قفل‌شده |
|---|---|---|---|---|
| `test_preview_route_exists` (98-102) | رگرسیون: ادمین به `/preview/...` لینک می‌داد و روتی نبود → Not Found | `output_client.get("/preview/index.html")` | status 200؛ `b"GENERATED SITE" in r.data` | اپ خروجی باید `/preview/<file>` را سرو کند |
| `test_admin_view_link_actually_resolves` (105-109) | لینک admin باید به origin خروجی و به فایلی موجود اشاره کند | GET `/admin` با auth_client؛ GET همان مسیر با output_client | `"http://localhost:5200/preview/index.html"` در بدنهٔ /admin؛ GET خروجی 200 | سازگاری دو سرِ لینک (OUTPUT_URL در app.py:735/916) |
| `test_preview_serves_css_with_right_type` (112-115) | MIME درست برای CSS | GET `/preview/style.css` | 200؛ `"text/css"` در `Content-Type` | سرو استاتیک با guessing نوع فایل |
| `test_preview_missing_file_404` (118-119) | فایل غایب | GET `/preview/nope.html` | 404 | 404 واقعی نه پاسخ HTML index |

#### گروه B: مرز اعتماد — T1.2 (خطوط 122-148)

| نام (خط) | سناریو | گام‌ها | assertهای کلیدی | قرارداد قفل‌شده |
|---|---|---|---|---|
| `test_admin_origin_never_serves_generated_files` (124-127) | اپ ادمین هیچ catch-all خروجی ندارد | GET `/index.html` و `/style.css` روی `client` ادمین | هر دو 404 | تفکیک دو origin؛ فایل‌های تولیدی فقط در origin خروجی |
| `test_admin_root_renders_landing_not_generated_site` (130-133) | ریشهٔ ادمین لندینگ است نه سایت تولیدشده | GET `/` روی client ادمین | 200؛ `b"GENERATED SITE" not in r.data` | `/` ادمین هیچ‌وقت محتوای تولیدی نشود |
| `test_preview_route_redirects_to_the_output_origin` (136-140) | لینک‌های قدیمی زنده می‌مانند ولی فایل از اینجا سرو نمی‌شود | GET `/preview/index.html` روی اپ ادمین | 302؛ `Location` با `"http://localhost:5200/"` شروع شود | رفتار redirect اپ ادمین (app.py:735) |
| `test_output_app_html_carries_a_network_free_csp` (143-148) | صفحهٔ تولیدشده اسکریپت خودش را دارد ولی به هیچ‌جا دست نمی‌رسد | GET `/preview/index.html` و خواندن هدر CSP | `connect-src 'none'`، `form-action 'none'`، `frame-ancestors 'none'` در CSP | سه‌گانهٔ CSP خروجی (app.py:69-70) |

#### گروه C: path traversal (خطوط 151-168)

| نام (خط) | سناریو | گام‌ها | assertهای کلیدی | قرارداد قفل‌شده |
|---|---|---|---|---|
| `test_traversal_blocked` (153-163، parametrize 4 حمله) | 4 امضای حمله: `../secret.html`، `../../secret.html`، `..%2f..%2fsecret.html`، `foo/../../secret.html` | برای هر حمله دو پیشوند `/preview/` و `/` روی output_client | هر دو 404 با پیام `f"{prefix}{attack} leaked"`؛ `b"TOP SECRET" not in r.data` | گارد traversal اپ خروجی؛ فایل secret بیرون از output هرگز قابل‌دسترس نیست |
| `test_disallowed_extension_blocked` (166-168) | پسوند/مسیر ممنوع | GET `/../.lazarus/config.json` روی ادمین؛ GET `/preview/anything.exe` روی خروجی | هر دو 404 | گارد پسوند و گارد escape از ریشهٔ مجاز |

#### گروه D: احراز هویت (خطوط 171-229)

| نام (خط) | سناریو | گام‌ها | assertهای کلیدی | قرارداد قفل‌شده |
|---|---|---|---|---|
| `test_admin_pages_require_login` (173-179، parametrize 4 مسیر) | `/admin`, `/admin/chat`, `/admin/settings`, `/admin/settings/api` | GET ناشناس هر مسیر | 302 و `"/admin/login" in Location` | دیوار لاگین روی همهٔ صفحات ادمین |
| `test_api_post_requires_login` (182-186، parametrize 4 مسیر) | `/api/chat`, `/api/save-password`, `/api/save-api`, `/api/add-model` | POST ناشناس با `json={}` | 401 | APIهای تغییر وضعیت بدون session نمی‌شوند |
| `test_api_get_requires_login` (189-191) | خواندن‌ها هم محافظت می‌خواهند | GET ناشناس `/api/chat-history` و `/api/models-list` | هر دو 401 | حتی خواندن state/مدل‌ها بدون لاگین ممنوع |
| `test_login_with_wrong_password_fails` (194-199) | رمز غلط ورود نمی‌دهد | GET /admin → 302؛ `_login(password="nope")` → 200 (بازنمایش فرم)؛ GET /admin دوباره → 302 | هر سه assert بالا | لاگین ناموفق session نمی‌سازد؛ فرم بازرندر می‌شود |
| `test_logout_clears_session` (202-207) | خروج POST با CSRF است (T5.2) | GET /admin → 200؛ POST `/logout` با `csrf_token` → 302؛ GET /admin → 302 | هر سه assert | logout فقط با POST+token session را پاک می‌کند |
| `test_logout_refuses_get_and_bare_post` (210-217) | GET نباید session را پاک کند؛ POST بی‌توکن 400 | GET `/logout` (پاسخ مهم نیست)؛ GET /admin → هنوز 200؛ POST `/logout` بدون توکن → 400؛ GET /admin → باز 200 | چهار assert (213-217) | GET هرگز session را نمی‌کشد؛ POST بی‌CSRF → 400 (csrf_protect) |
| `test_login_rate_limited` (220-229) | throttle روی لاگین؛ توکن عمداً یک‌بار mint و 12 بار مصرف می‌شود تا csrf_protect قبل از throttle واقعی‌ترین چیدمان مرورگر باشد (کامنت 221-223) | 12× POST `/admin/login` با `password="bad"` و یک توکن مشترک | `429 in codes` | 429 بعد از آستانهٔ تلاش (پیش از آنکه تست به آستانهٔ دقیق وابسته شود) |

#### گروه E: نشت راز (خطوط 232-254)

| نام (خط) | سناریو | گام‌ها | assertهای کلیدی | قرارداد قفل‌شده |
|---|---|---|---|---|
| `test_admin_page_leaks_no_secrets` (234-245) | هیچ صفحهٔ ادمین hash/secret_key/کلید فعال/کلید مدل ذخیره‌شده را نشان ندهد | `cfg.data["api"]["key"]` + `cfg.add_model(...)` + `cfg.save()`؛ سپس GET چهار صفحه | نبودِ `password_hash`، `secret_key`، `"sk-super-secret-key"`، `"sk-saved-model-key"` در هر بدنه (242-245) | رازها فقط سمت سرور؛ رندر عاری از credential |
| `test_models_list_never_ships_keys` (248-254) | لیست مدل‌ها redacted و index-addressable است | add_model؛ GET `/api/models-list` و `get_json()` | `models[0]["name"] == "provider-b"`؛ `"key" not in models[0]` | قرارداد لیست بی‌کلید + آدرس‌دهی با index (که `/api/save-api` مصرف می‌کند) |

#### گروه F: کارت مدل فعال — T1.6 (خطوط 257-353)

| نام (خط) | سناریو | گام‌ها | assertهای کلیدی | قرارداد قفل‌شده |
|---|---|---|---|---|
| `test_active_model_card_shows_the_active_provider` (259-275) | کارت قبلاً models[0] را نشان می‌داد نه config.api (ارجاع zone-4 crosscheck C1 در docstring)؛ حالا رندر سمت سرور | add_model «first-saved»؛ تنظیم `api.url/model` به مقادیر فعال؛ save؛ GET `/admin/settings/api`؛ برش صفحه بین `"CURRENT MODEL"` و `"Saved Models"` | `"active-model-id"` و URL فعال در کارت؛ `"first-saved" not in card`؛ `"Loading..." not in page` | کارت از config.api رندر می‌شود؛ هیچ fetch سمت کلاینت برای مقدار اولیه |
| `test_active_model_card_without_a_configured_model` (278-284) | مدل فعال خالی | `api["model"]=""` + save؛ GET صفحه | `"No model configured" in page`؛ بدون `Loading...` | حالت خالی صادق و سمت سرور |
| `test_use_saved_model_activates_its_own_key` (287-305) | «Use» باید کل entry را کپی کند نه فقط url+model با کلید قدیمی (رگرسیون جفت‌شدن provider با credential بیگانه) | config فعال A + add_model B؛ POST `/api/save-api` با `{"model_index": 0}`؛ ساخت `cfg.__class__()` تازه از دیسک (302) | url/key/model فعال همگی == مقادیر B (`https://b.example/v1`، `sk-b-key`، `provider-b`) | سرور کل entry را از index کپی می‌کند؛ کلید از لیست redacted نمی‌آید |
| `test_use_saved_model_with_bad_index_is_rejected` (308-316) | index خارج از محدوده | config فعال A؛ POST save-api با `model_index: 7` | 200؛ `fresh.data["api"]["key"] == "sk-active-key"` — هیچ چیز تغییر نکرد (316) | index نامعتبر no-op امن است، نه crash و نه تغییر نیمه‌کاره |
| `test_test_saved_model_uses_its_own_key` (319-347) | تستِ مدل ذخیره‌شده با url+کلید خودش | monkeypatch `web_app.requests.post` با `fake_post` که url/Authorization را در `seen` ثبت و `FakeResponse` 200 با `choices` برمی‌گرداند؛ POST `/api/test-model` با `model_index: 0` | `ok is True`؛ `seen["url"] == "https://b.example/v1/chat/completions"`؛ `seen["auth"] == "Bearer sk-b-key"` | تست مدل از entry ذخیره‌شده می‌خواند نه از config فعال |
| `test_secret_key_not_hardcoded` (350-353) | secret_key اپ باید از config بیاید | مقایسهٔ `app.secret_key` با `cfg.data["secret_key"]` و با یک hash literal معروف قدیمی | برابری اول؛ نابرابری با `"42f161997178fe6461f6c1f9adff5571"` | secret از `secrets.token_hex` (config.py:90/129)؛ literal مردهٔ قدیمی ممنوع |

#### گروه G: نسخه و صداقت UI (خطوط 356-457)

| نام (خط) | سناریو | گام‌ها | assertهای کلیدی | قرارداد قفل‌شده |
|---|---|---|---|---|
| `test_pages_show_the_real_version` (358-371) | جعبهٔ نسخه از `lazarus.__version__` بیاید نه literal (docstring توضیح می‌دهد این تست literal را در رلیز بعد می‌شکند و stale نشان نمی‌دهد؛ فقط `/admin` چک می‌شود چون `/` در حضور سایت تولیدی تمپلیت رندر نمی‌کند — 366-367) | import `__version__`؛ GET `/admin` | `f"v{__version__}"` در بدنه | نسخهٔ رندرشده == نسخهٔ ماژول (`lazarus/__init__.py:3` = 5.13.3) |
| `test_no_template_hardcodes_a_version` (374-387) | هیچ تمپلیتی نسخهٔ literal خودش را حمل نکند | glob `templates/*.html` و `re.findall(r"v\d+\.\d+(?:\.\d+)?")` روی هر فایل | `offenders == []` با فهرست `name:line` در پیام | منبع یگانهٔ نسخه |
| `test_no_template_shows_theater_or_fabricated_commands` (390-408) | دو رگرسیون صداقت: spinner ساختگی «Security check» و انیمیشن دستورهای CLI وجودنداشته (`build \"landing page\"`، `deploy --instant`، `curl -X POST /api/build`) — docstring: «UI که قابلیت از خود می‌سازد کاربر را به بی‌اعتمادی به همهٔ صفحات عادت می‌دهد» | خواندن هر تمپلیت | نبودِ `"Security check passed"`، `"deploy --instant"`؛ و نه («build \» در متن یا «landing page» در متن) — یعنی فقط هم‌رخدادی هر دو ممنوع است (408) | عدم ساختگی‌سازی قابلیت در UI |
| `test_admin_activity_says_only_what_is_known` (411-415) | لیست فعالیت زمان‌های ساختگی نمی‌سازد | GET `/admin` | نبودِ `"just now"`؛ بودِ `"Signed in as"` | بدون دروغ زمانی؛ فقط آنچه واقعاً دانسته می‌شود |
| `test_packaged_version_matches_the_module` (427-441) | pyproject نسخه را dynamic می‌گیرد تا drift نکند | ریشه از `lazarus.__file__.parents[2]`؛ پارس `pyproject.toml` با `_load_pyproject` | `"version" not in project`؛ `"version" in dynamic`؛ `tool.setuptools.dynamic.version == {"attr": "lazarus.__version__"}`؛ `lazarus.__version__` غیرخالی | اتصال build-system به ماژول |
| `test_tomli_backport_is_pinned_for_python_310` (444-457) | قفل رگرسیون ماتریس CI 3.10 (#50): حذف pin شرطی tomli از dev extras دوباره `import tomllib` fallback را می‌شکند | پارس pyproject؛ جست‌وجوی dev extras | وجود دست‌کم یک ورودی حاوی `tomli` و `'python_version < "3.11"'` | pin شرطی backport در `[project.optional-dependencies].dev` |

#### گروه H: گارد چت (خطوط 460-469)

| نام (خط) | سناریو | گام‌ها | assertهای کلیدی | قرارداد قفل‌شده |
|---|---|---|---|---|
| `test_chat_without_api_configured_returns_message` (462-465) | چت بدون پیکربندی API | POST `/api/chat` با `{"message": "یه سایت بساز"}` | 200؛ `status == "error"` | پیام ساختاریافته، نه 500 و نه سکوت |
| `test_chat_empty_message` (468-469) | پیام whitespace | POST با `"  "` | 400 | ورودی خالی رد می‌شود |

#### گروه I: سایت عمومی (خطوط 472-477)

| نام (خط) | سناریو | گام‌ها | assertهای کلیدی | قرارداد قفل‌شده |
|---|---|---|---|---|
| `test_root_serves_generated_site` (474-477) | ریشهٔ origin خروجی index را سرو می‌کند | GET `/` روی output_client | 200؛ `b"GENERATED SITE" in r.data` | ریشهٔ origin خروجی == سایت تولیدی |

#### گروه J: کلید هرگز به URL ناآشنا سفر نمی‌کند — T1.2 (خطوط 480-575)

| نام (خط) | سناریو | گام‌ها | assertهای کلیدی | قرارداد قفل‌شده |
|---|---|---|---|---|
| `test_fetch_models_refuses_plain_http_to_a_remote_host` (497-503) | HTTP ساده به هاست دور، حتی با کلید، ممنوع | monkeypatch `requests.get` → `_never_leaves`؛ POST `/api/fetch-models` با `http://attacker.example/v1` | `"کلید" in error` (فارسی) | گارد scheme مقصد؛ کلید هرگز در درخواست HTTP ساده نمی‌رود |
| `test_fetch_models_allows_https` (506-518) | HTTPS مجاز است | fake_get ثبت‌کنندهٔ url/auth که `{"data": [{"id": "m2"},{"id": "m1"}]}` برمی‌گرداند | `models == ["m1","m2"]` (مرتب‌شده)؛ `auth == "Bearer sk-x"` | مسیر مجاز + مرتب‌سازی خروجی + هدر Authorization |
| `test_fetch_models_allows_loopback_http` (521-527) | HTTP فقط برای loopback | stub با `{"data": []}`؛ url `http://127.0.1:1234/v1` | `models == []` | استثنای loopback برای مدل‌های لوکال (ollama و مانند آن) |
| `test_fetch_models_respects_the_allowlist` (530-539) | allowlist سراسری | `cfg.data["api_url_allowlist"]=["api.openai.com"]` + save؛ `_never_leaves`؛ POST به attacker.example | `"api_url_allowlist" in error` | allowlist ذخیره‌شده در config قبل از هر خروج اعمال می‌شود |
| `test_test_model_refuses_the_active_key_to_a_remote_http_url` (542-554) | اکسفیلتریشن اثبات‌شده: `api_key=""` قبلاً به کلید فعال fallback می‌کرد | کلید فعال `sk-active`؛ `_never_leaves` روی `requests.post`؛ POST `/api/test-model` با url دور HTTP و key خالی | `ok is False`؛ `"کلید" in error` | fallback کلید فعال به مقصد نامطمئن ممنوع |
| `test_test_model_allows_https` (557-565) | مسیر مجاز تست مدل | stub پاسخ `choices` | `ok is True` | HTTPS+کلید صریح مجاز |
| `test_saved_model_test_is_guarded_too` (568-575) | model_index هم همان قاعده را دارد | add_model با url HTTP لوکال‌نما (`http://box.lan/v1`)؛ `_never_leaves`؛ POST test-model با index 0 | `ok is False`؛ `"کلید" in error` | ورودی‌های ذخیره‌شده هم از گارد scheme مستثنی نیستند |

#### گروه K: بهداشت state — T5.5 (خطوط 578-613)

| نام (خط) | سناریو | گام‌ها | assertهای کلیدی | قرارداد قفل‌شده |
|---|---|---|---|---|
| `test_token_bucket_is_bounded` (582-590) | 3000 IP کاش‌شده قبلاً 3000 سطل زندهٔ هرگز-آزادشده می‌ساخت (docstring؛ ارجاع zone-4 C2 در app.py:211) | `TokenBucket(rate=1000.0, capacity=10, maxlen=100)`؛ 150 کلید `allow` | `len(bucket._buckets) <= 100`؛ `bucket.allow("ip-0") is True` (کلید دیده‌شده دوباره refil می‌شود) | سقف maxlen + تخلیهٔ LRU-ish + کارکرد پس از تخلیه |
| `test_finished_job_pool_is_pruned` (593-604) | `_prune` قبلاً فقط در start اجرا می‌شد؛ فرایند بی‌کار استخر finished را جمع نمی‌کرد | `jobs_mod.Registry()` واقعی؛ `_KEEP_FINISHED + 4` بار start با کارِ فوری `"ok"` و polling تا اتمام هر job | `len(registry.finished()) <= jobs_mod._KEEP_FINISHED` (=8، jobs.py:41) | برش استخر finished حتی بدون start جدید |
| `test_sweep_records_no_empty_lines` (607-613) | job بی‌پاسخ نباید خط خالی در transcript بگذارد | `_finish("blueprint", {"status":"done","files":[],"response":""})`؛ دو بار GET `/api/chat-history` (اولی sweep، دومی JSON) | هیچ پیام `role=="assistant"` با `content==""` در history | sweep عاری از خط خالی |

#### گروه L: نشانگر مرحله و پاسخ‌هایی که کسی تماشا نمی‌کرد (خطوط 616-716)

| نام (خط) | سناریو | گام‌ها | assertهای کلیدی | قرارداد قفل‌شده |
|---|---|---|---|---|
| `test_chat_history_carries_state_and_running_job` (642-647) | صفحه نوار مرحله را از همین می‌سازد | GET `/api/chat-history` | `{"history","state","job"} ⊆ keys`؛ `state=="idle"`؛ `job==""` | payload سه‌فیلدی قرارداد UI |
| `test_every_session_state_is_a_step_on_the_bar` (650-661) | هر state شناخته‌شده باید پله‌ای در نوار داشته باشد؛ دو لیست به‌جای اعتماد دستی، با هم چک می‌شوند | GET `/admin/chat`؛ برای هر state در `PROPOSAL_REVIEW, BLUEPRINT_REVIEW, PROGRAM_REVIEW, BUILT, LIVE` (session.py:40-44) | `f"{state}:" in page` | قفل متقابل session↔نوار مراحل chat.html |
| `test_running_poll_reports_the_conversation_state` (664-675) | وسط بیلد نوار باید پله‌های پشت سر را بشناسد؛ بدون state در هر poll، پله‌های تمام‌شده در طول ۱۵ دقیقه خالی می‌شدند (docstring) | `_finish` با payload شامل `"state": "blueprint_review"`، done=total=10؛ GET `/api/build/<id>` | `state=="blueprint_review"`؛ `done==total==10` | poll همیشه state مکالمه را حمل می‌کند |
| `test_failed_poll_still_reports_a_state` (678-684) | مرده‌ی یک مرحله نوار را نمی‌کشد | `_finish(..., boom="quota exhausted")`؛ GET poll | `status=="error"`؛ `state=="idle"` (session حرکت نکرد)؛ `"quota exhausted" in response` | خطا هم state دارد و پیامش منتقل می‌شود |
| `test_reply_survives_a_browser_that_stopped_polling` (687-695) | علامت گزارش‌شده: مرحله تمام شد، تب بسته شد، ترنسکریپت روی خط progress بدون پاسخ ماند | `_finish` با response فارسی «نقشهٔ فنی آماده شد»؛ GET history | `any("نقشهٔ فنی آماده شد" in m["content"])` | sweep پاسخ رهاشده را به transcript برمی‌گرداند |
| `test_swept_reply_is_recorded_exactly_once` (698-706) | sweep نباید چیزی را که poll جمع کرده دوباره اضافه کند | `_finish` با `"READY-ONCE"`؛ دو GET poll (دومی دیر)؛ GET history (sweep)؛ شمارش | `sum(...) == 1` برای content==READY-ONCE | idempotency جمعِ poll+sweep |
| `test_swept_reply_lands_before_the_next_message` (709-716) | پاسخ بازیابی‌شده سر جای خودش می‌نشیند نه بعد از نوبت بعدی | `_finish` با `"BLUEPRINT-DONE"`؛ POST `/api/chat` با `"سلام"` (خطای بدون-API به‌عنوان نوبت بعدی)؛ خواندن history | `texts.index("BLUEPRINT-DONE") < texts.index("سلام")` | ترتیب زمانی transcript در بازیابی |

#### گروه M: دکمهٔ توقف (خطوط 719-765)

| نام (خط) | سناریو | گام‌ها | assertهای کلیدی | قرارداد قفل‌شده |
|---|---|---|---|---|
| `test_stop_reaches_the_running_job` (723-754) | رگرسیون: `Session.stop` و `Job.request_stop` بودند و در هر مرحله چک می‌شدند ولی هیچ روتي به آن‌ها نمی‌رسید | work با `job.plan(50)`، `job.at(2,"grinding")` و انتظار روی `release.wait(timeout=10)`؛ start روی registry؛ sleep 0.2؛ POST `/api/stop` با auth؛ سپس `release.set()` و polling | 200؛ `status=="working"` (درخواست شد نه تمام شد)؛ در پایان `state=="stopped"` | روت stop به قلب job می‌رسد و job واقعاً stopped می‌شود |
| `test_stop_with_nothing_running_says_so` (757-761) | دکمه دو بار هم امن است | POST `/api/stop` بی‌job فعال | 200؛ `status != "error"` | پیام، نه 500 |
| `test_stop_requires_login` (764-765) | stop هم پشت دیوار لاگین | POST ناشناس `/api/stop` | 401 | stop تغییر وضعیت است |

#### گروه N: سخت‌سازی احراز هویت — T5.2 (خطوط 768-813)

| نام (خط) | سناریو | گام‌ها | assertهای کلیدی | قرارداد قفل‌شده |
|---|---|---|---|---|
| `test_x_frame_options_on_every_response` (772-774) | ضد-clickjacking روی همهٔ پاسخ‌ها حتی 404 | GET `/`, `/admin/login`, `/nope-not-here` | `X-Frame-Options == "DENY"` در هر سه | هدر سراسری (app.py:691) |
| `test_login_guard_survives_concurrent_records` (777-794) | `threaded=True` یعنی دو لاگین می‌توانستند جدول را read-modify-write کنند (docstring) | `LoginGuard(path=tmp_path/"guard.json")`؛ 8 رشته × 20 بار `record("1.2.3.4")` | `len(guard._attempts["1.2.3.4"]) == 160` — هیچ update گم نشده | قفل داخلی LoginGuard (app.py:154) و صحت 160 ثبت |
| `test_wrong_username_still_costs_a_pbkdf2` (797-813) | تایمینگ‌تل: نام‌کاربری غلط مجانی جواب «آیا کاربر هست؟» نمی‌دهد | Config روی tmp؛ شمارش‌گرِ `hashlib.pbkdf2_hmac` با wrapper؛ `cfg.login("wrong-user","whatever123")` | `is False`؛ `calls` غیرخالی با پیام «a wrong username must still burn one PBKDF2» | مسیر user-ناموجود هم یک PBKDF2 می‌سوزاند (config.py:216) |

#### گروه O: کاتالوگ خطا — T5.4 (خطوط 815-934)

| نام (خط) | سناریو | گام‌ها | assertهای کلیدی | قرارداد قفل‌شده |
|---|---|---|---|---|
| `test_chat_failure_names_no_raw_exception` (818-831) | انفجار session قبلاً `str(e)` را می‌فرستاد: مسیر، پرامپت، همه‌چیز | monkeypatch `Session.handle` با boom حاوی `/home/ali/.lazarus`؛ POST `/api/chat` | 500؛ `status=="error"`؛ `"/home/ali" not in response`؛ `"RuntimeError" not in response` | خطای ناشناخته → پیام کاتالوگ‌شده؛ traceback سمت سرور |
| `test_aierror_is_translated_honestly` (834-844) | AIError ترجمهٔ صادقانه | boom با `AIError("no usable reply")` | `"سرویس هوش مصنوعی" in error`؛ `"no usable reply" not in error` | کلاس شناختهٔ شمارهٔ ۱ کاتالوگ (lib.AIError) |
| `test_execution_error_is_translated_honestly` (847-859) | ExecutionError یکی از سه کلاس T5.4 | boom با `ExecutionError("NameError: boom at /home/ali/.lazarus/app.py")` | `"اجرای کد تولیدشده" in error`؛ مسیر و `NameError` غایبند | کاتالوگ شمارهٔ ۲ (executor.ExecutionError) |
| `test_compile_error_is_translated_honestly` (862-874) | CompileError یکی از سه کلاس T5.4 | boom با `CompileError("unknown opcode EMIT_X at /tmp/program.json")` | `"برنامهٔ تولیدشده" in error`؛ `/tmp/program.json` و `EMIT_X` غایبند | کاتالوگ شمارهٔ ۳ (compiler_engine.CompileError:82) |
| `test_fetch_models_translates_network_errors` (877-888) | خطای شبکهٔ requests هم ترجمه می‌شود | stub که `requests.exceptions.ConnectionError("refused to 10.0.0.1")` می‌دهد | `"اتصال" in error`؛ `"10.0.0.1" not in error` | IP/جزئیات شبکه به کلاینت نشت نمی‌کند |
| `test_job_error_string_passes_bounded` (891-896) | خطای خام بلند job در یک جمله سقف می‌خورد | `_finish(..., boom="x"*400)`؛ poll | `len(response) <= 205`؛ `response.endswith("...")` | سقف متن خطا (~200 + سه‌نقطه) |
| `test_unhandled_500_answers_json_and_logs` (899-920) | آخرین خط دفاع؛ traceback در log می‌ماند | روت آزمایشی `/api/boom` روی اپ fixture؛ `PROPAGATE_EXCEPTIONS=False`؛ هندلر logging که LogRecordها را می‌گیرد | 500؛ `"خطای داخلی سرور" in error`؛ `"raw internal detail" not in error`؛ `records` غیرخالی | مسیر `/api/*` → JSON کاتالوگ؛ traceback به `app.logger` |
| `test_unhandled_500_renders_an_honest_html_page` (923-934) | همان 500 برای صفحات HTML | روت `/boom-page`؛ GET | 500؛ `"خطای داخلی سرور"` در بدنه | صفحهٔ خطای صادق (error.html) برای مسیرهای غیر-API |

## ۶) پوشش ترتیبی فایل

| خطوط | چه چیزی هست | چرا لازم است |
|---|---|---|
| 1 | docstring ماژول: «Web tests: preview route, auth gating, path traversal, rate limit» | بیانیهٔ مأموریت فایل |
| 2-6 | importهای سطح ماژول (`re`, `pytest`, `Config`) | فقط آنچه همهٔ تست‌ها لازم دارند در سطح ماژول |
| 9 | ثابت `_CSRF_INPUT` | استخراج CSRF در یک نقطه |
| 12-22 | `_csrf_of` | mint توکن CSRF برای POSTهای فرم |
| 25-30 | `_login` | ورود استاندارد ali/testpass123 |
| 33-40 | `_post_json` | دوقلوی تستِ wrapper فتچ base.html |
| 43-65 | fixture `app_ctx` | خانهٔ ایزوله، بذر سایت، secret طعمه، دو app و OUTPUT_URL |
| 68-71 | fixture `client` | کاربر ناشناس اپ ادمین |
| 74-81 | fixture `output_client` | origin خروجی (T1.2) |
| 84-93 | fixture `auth_client` | کاربر واردشده + `csrf_token` صفت پویا |
| 96-102 | `test_preview_route_exists` | ریشهٔ رگرسیون «باگ گزارش‌شده» |
| 105-109 | `test_admin_view_link_actually_resolves` | سازگاری دو سر لینک View |
| 112-115 | `test_preview_serves_css_with_right_type` | MIME css |
| 118-119 | `test_preview_missing_file_404` | 404 واقعی |
| 122-127 | `test_admin_origin_never_serves_generated_files` | تفکیک origin |
| 130-133 | `test_admin_root_renders_landing_not_generated_site` | ریشهٔ ادمین |
| 136-140 | `test_preview_route_redirects_to_the_output_origin` | redirect قدیمی‌ها |
| 143-148 | `test_output_app_html_carries_a_network_free_csp` | CSP سه‌بندی خروجی |
| 151-163 | پارامتری `test_traversal_blocked` (4 حمله × 2 پیشوند) | گارد traversal |
| 166-168 | `test_disallowed_extension_blocked` | پسوند ممنوع |
| 171-179 | پارامتری `test_admin_pages_require_login` (4 مسیر) | دیوار صفحه‌ها |
| 182-186 | پارامتری `test_api_post_requires_login` (4 مسیر) | دیوار POSTها |
| 189-191 | `test_api_get_requires_login` | دیوار GETها |
| 194-199 | `test_login_with_wrong_password_fails` | رمز غلط |
| 202-207 | `test_logout_clears_session` | logout POST+CSRF (T5.2) |
| 210-217 | `test_logout_refuses_get_and_bare_post` | GET هرگز logout نمی‌کند |
| 220-229 | `test_login_rate_limited` | 429 throttle |
| 232-245 | `test_admin_page_leaks_no_secrets` | ضد-نشت در ۴ صفحه |
| 248-254 | `test_models_list_never_ships_keys` | لیست redacted |
| 257-275 | `test_active_model_card_shows_the_active_provider` | T1.6 — کارت صادق |
| 278-284 | `test_active_model_card_without_a_configured_model` | حالت خالی |
| 287-305 | `test_use_saved_model_activates_its_own_key` | کپی کل entry |
| 308-316 | `test_use_saved_model_with_bad_index_is_rejected` | index نامعتبر no-op |
| 319-347 | `test_test_saved_model_uses_its_own_key` | تست با url/key ذخیره‌شده (FakeResponse + fake_post) |
| 350-353 | `test_secret_key_not_hardcoded` | secret از config |
| 356-371 | `test_pages_show_the_real_version` | نسخهٔ ماژول در /admin |
| 374-387 | `test_no_template_hardcodes_a_version` | ممنوعیت literal نسخه در تمپلیت‌ها |
| 390-408 | `test_no_template_shows_theater_or_fabricated_commands` | ضد-نمایشگری |
| 411-415 | `test_admin_activity_says_only_what_is_known` | بدون زمان ساختگی |
| 418-424 | helper `_load_pyproject` | پارسر شرطی tomllib/tomli |
| 427-441 | `test_packaged_version_matches_the_module` | dynamic version |
| 444-457 | `test_tomli_backport_is_pinned_for_python_310` | قفل pin 3.10 (#50) |
| 460-465 | `test_chat_without_api_configured_returns_message` | چت بدون پیکربندی |
| 468-469 | `test_chat_empty_message` | پیام خالی → 400 |
| 472-477 | `test_root_serves_generated_site` | ریشهٔ خروجی |
| 480-482 | بنر کامنت T1.2 («The key never travels…») | سرفصل گروه J |
| 484-490 | کلاس `_FakeResp` | پاسخ ساختگی requests |
| 493-494 | `_never_leaves` | سیم کشیِ «هرگز خارج نمی‌شود» |
| 497-503 | `test_fetch_models_refuses_plain_http_to_a_remote_host` | HTTP دور ممنوع |
| 506-518 | `test_fetch_models_allows_https` | مسیر مجاز + مرتب‌سازی |
| 521-527 | `test_fetch_models_allows_loopback_http` | استثنای loopback |
| 530-539 | `test_fetch_models_respects_the_allowlist` | allowlist |
| 542-554 | `test_test_model_refuses_the_active_key_to_a_remote_http_url` | ضد-اکسفیلتریشن |
| 557-565 | `test_test_model_allows_https` | تست مدل مجاز |
| 568-575 | `test_saved_model_test_is_guarded_too` | گارد entry ذخیره‌شده |
| 578-580 | بنر T5.5 «State hygiene: bounded buckets, honest sweeps» | سرفصل گروه K |
| 582-590 | `test_token_bucket_is_bounded` | سقف سطل‌ها |
| 593-604 | `test_finished_job_pool_is_pruned` | برش استخر finished |
| 607-613 | `test_sweep_records_no_empty_lines` | بدون خط خالی |
| 616-618 | بنر «stage indicator…» | سرفصل گروه L |
| 620-639 | helper `_finish` | موتور job همگام |
| 642-647 | `test_chat_history_carries_state_and_running_job` | قرارداد payload |
| 650-661 | `test_every_session_state_is_a_step_on_the_bar` | قفل متقابل session↔نوار |
| 664-675 | `test_running_poll_reports_the_conversation_state` | state در poll |
| 678-684 | `test_failed_poll_still_reports_a_state` | خطا هم state دارد |
| 687-695 | `test_reply_survives_a_browser_that_stopped_polling` | sweep نجات پاسخ |
| 698-706 | `test_swept_reply_is_recorded_exactly_once` | idempotency |
| 709-716 | `test_swept_reply_lands_before_the_next_message` | ترتیب transcript |
| 719-721 | بنر «The stop button» | سرفصل گروه M |
| 723-754 | `test_stop_reaches_the_running_job` | روت stop مؤثر |
| 757-761 | `test_stop_with_nothing_running_says_so` | stop دوباره امن |
| 764-765 | `test_stop_requires_login` | 401 stop |
| 768-770 | بنر T5.2 «guard lock, timing, framing» | سرفصل گروه N |
| 772-774 | `test_x_frame_options_on_every_response` | DENY سراسری |
| 777-794 | `test_login_guard_survives_concurrent_records` | رقابت 8×20 |
| 797-813 | `test_wrong_username_still_costs_a_pbkdf2` | ضد-تایمینگ‌تل |
| 815-816 | بنر T5.4 «error catalog…» | سرفصل گروه O |
| 818-831 | `test_chat_failure_names_no_raw_exception` | بدون str(e) خام |
| 834-844 | `test_aierror_is_translated_honestly` | کاتالوگ ۱ |
| 847-859 | `test_execution_error_is_translated_honestly` | کاتالوگ ۲ |
| 862-874 | `test_compile_error_is_translated_honestly` | کاتالوگ ۳ |
| 877-888 | `test_fetch_models_translates_network_errors` | خطای شبکه |
| 891-896 | `test_job_error_string_passes_bounded` | سقف خطا |
| 899-920 | `test_unhandled_500_answers_json_and_logs` | 500 JSON + log |
| 923-934 | `test_unhandled_500_renders_an_honest_html_page` | 500 HTML صادق |

پوشش از خط 1 تا 934 بدون شکاف (خط 934 همان assert پایانی بدون newline است).

## ۷) بازبینی سخت‌گیرانه

1. **:384 — glob غیربازگشتی در گیت ضد-نسخهٔ سخت‌کد.** `templates.glob("*.html")` فقط سطح اول را می‌بیند؛ اگر زیرپوشه‌ای در `templates/` اضافه شود، از این گیت و گیت نمایشگری (:404) می‌گریزد — همان یافتهٔ ثبت‌شده برای `test_fonts.py:50`. اگر ساختار فعلی تخت بماند بی‌اثر است ولی قرارداد شکننده است.
2. **:408 — شرط ORِ ضعیف در گیت ضد-نمایشگری.** `assert "build \\" not in text or "landing page" not in text` فقط هم‌رخدادی دقیق این دو رشته را ممنوع می‌کند؛ دستور ساختگی با انگلی متفاوت (مثلاً `deploy` تنها، یا `build "shop"`) سبز می‌ماند. خطوط 406-407 قوی‌ترند (ممنوعیت تک‌رشته‌ای دقیق).
3. **:609 — ارجاع رو به جلو.** `test_sweep_records_no_empty_lines` در خط 609 `_finish` را صدا می‌زند در حالی که تعریفش در 620 است؛ در زمان اجرا درست است (resolve در call-time) اما خواندن ترتیبی فایل را گمراه می‌کند و اگر helper به بخش دیگری برود بی‌صدا شکننده می‌شود.
4. **:610-611 — دو GET متوالی از `/api/chat-history`.** اولی عمداً sweep را می‌اندازد و دور ریخته می‌شود، دومی JSON می‌خواند؛ اگر سرور sweep را در همان پاسخ ترکیب کند، تست همچنان پاس می‌شود — یعنی تست بین «sweep جدا» و «sweep درجا» تفاوت قائل نیست؛ فقط نتیجهٔ نهایی را قفل می‌کند (شفاف‌سازی رفتار، نه باگ).
5. **:794 — وابستگی white-box و فرض پنجرهٔ بلند.** `len(guard._attempts["1.2.3.4"]) == 160` به صفت خصوصی وابسته است و درست بودنش به این بسته که در 8×20 ثبت پشت‌سرهم هیچ‌کدام از پنجرهٔ `LOGIN_WINDOW` بیرون نیفتند؛ کوچک‌شدن window در آینده این تست را flaky می‌کند.
6. **:593-604 — تست زمان‌محور با نخ واقعی.** حلقهٔ polling (602-603) و همتایشان در :634-637 و :750-753 با سقف 300×(10ms/20ms) کار می‌کنند؛ روی CI بسیار کند، assert با پیام «job never finished» می‌میرد (شکست آشکار، ولی flaky بالقوه).
7. **:893-896 — سقف شل.** `<= 205` به‌جای سقف دقیق 200+3؛ اگر کسی cap را به 205 ببرد تست سبز می‌ماند. فقط `endswith("...")` دقیق است.
8. **:271 — اتصال متنی ترد به تمپلیت.** برش کارت با `split("CURRENT MODEL")` و `"Saved Models"`؛ هر تغییر عنوان/ترجمهٔ api_settings.html این دو تست (:259-284) را می‌شکند. آگاهانه‌قراردادی است ولی نام رشته‌ها در هیچ ثابت مشترکی نیست.
9. **:650-661 — کوربینی مشترک با UI.** پنج state (40-44) قفل شده‌اند اما `LIVE_EDITING` (session.py:49) در هیچ تستی نیامده — همان کوری نوار مراحل برای ویرایش زنده که در `chat.html.md` ثبت شد، در سطح تست هم بازتاب دارد: هیچ قفلی جلوی غیبتِ پلهٔ `live_editing` در نوار را نمی‌گیرد.
10. **:302/:315 — `cfg.__class__()` متکی به monkeypatch فعال.** ساخت Config دوم از دیسک فقط تا وقتی `Path.home` پچ است درست است؛ اگر همین الگو در تستی خارج از `app_ctx` کپی شود روی خانهٔ واقعی می‌نویسد/می‌خواند (ریسک توسعهٔ آینده، نه باگ فعلی).
11. **:156-158 — پوشش `%2f` به رفتار Werkzeug وابسته است.** حملهٔ URL-encoded از طریق test client پاس داده می‌شود و نتیجه به decodِ سرور/Werkzeug نسخهٔ فعلی وابسته است؛ ارتقای Werkzeug می‌تواند معنای این کیس را بی‌تغییر نگه دارد یا نکند — تست رگرسیون درست اما دامنه‌اش همین مسیر تست است.
12. **پوشش‌نمایده‌ها (gap):** موفقیتِ `/api/save-password` و `/api/add-model` (فقط 401 قفل شده)، ماندگاری دیسکی `LoginGuard` بین restart (docstring app.py:138 ادعایش دارد، تستی ندارد)، و صفحات `/admin/settings` ذخیره‌ی form واقعی — این‌ها به `test_web_security.py` و `test_fast_mode_ui.py` سپرده شده‌اند یا اصلاً پوشش ندارند.

## ۸) اتصال‌ها

**این فایل چه می‌خواند/فرا می‌خواند (به src/):**
- `lazarus.core.config.Config` — `complete_setup` (config.py:225)، `generated_password`، `add_model` (:242)، `data`/`save` (:167)، `login` (:181، مسیر PBKDF2 دوم :216)، `secret_key` (:90/:129).
- `lazarus.web.app` — `create_app` (:537)، `create_output_app` (:442)، `TokenBucket` (:205، allow :221)، `LoginGuard` (:135، record :193، _attempts :155)، `csrf_protect` (:572)، هدر `X-Frame-Options` (:691)، `errorhandler(500)` (:694)، روت‌های `/admin/login` (:773)، `/logout` (:796)، `/api/stop` (:873)، `/api/build/<job_id>` (:888)، `/api/fetch-models` (:946)، `/api/test-model` (:973)، `/api/save-api` (:1056)، `/api/chat-history` (:1109)، `/api/models-list` (:1159)، config `OUTPUT_URL` (:682/:735/:916/:1133)، CSP خروجی (:69-70).
- `lazarus.modules.jobs` — `Registry.start/active/finished/get` (:250/:241/:222/:218)، `_KEEP_FINISHED` (:41)، شمارنده‌های `Job.plan/at`.
- `lazarus.modules.session` — ثابت‌های state (:40-44) و `Session.handle`.
- `lazarus.engine.lib.AIError`، `lazarus.modules.executor.ExecutionError`، `lazarus.engine.compiler_engine.CompileError` (:82) — سه کلاس کاتالوگ T5.4.
- `lazarus.__version__` (`src/lazarus/__init__.py:3` = `"5.13.3"`) و `pyproject.toml` (dynamic version + pin شرطی tomli).
- `src/lazarus/web/templates/*.html` — فقط به‌عنوان متن برای دو گیت ضد-نسخه/ضد-نمایشگری.

**چه کسانی این فایل را مصرف می‌کنند (Grep در tests/ و src/):**
- `tests/test_cleanup.py:14` — `from test_web import app_ctx` (import fixture در سطح ماژول).
- `tests/test_web_security.py:24` — `from test_web import (_csrf_of, _login, _post_json, …)`.
- `tests/test_fonts.py:15` — `from test_web import app_ctx, client`.
- `tests/test_fast_mode_ui.py:45` — کامنت «mirrors test_web's setup shape» (الگو، نه import).
- در `src/` هیچ ارجاعی وجود ندارد (طبیعی برای تست)؛ در `docs/reviews/zone-4*.md` ارجاع تحلیلی هست.
- پیامد معماری: `test_web.py` عملاً یک conftest دوم است؛ حذف/تغییرنام fixtureهایش سه ماژول دیگر را می‌شکند — انتقالشان به `tests/conftest.py` بدهی شناخته‌شدهٔ این ناحیه است.
