# مستند کامل فایل `tests/test_web_security.py`

> تولیدشده در بازبینی عمیق ۴-عاملی LAZARUS · commit 00c699e · tag v5.13.3 · 2026-10-16
> **بازبینی TDC-01 (تیم گیت QA):** مارکر `xfail(strict=False)` قفل ۴ حذف شد، پاس خلأوار بسته شد و قفل زنده و جهش‌اثبات است — سندهای ۵.۵ و ۷ به‌روز شده‌اند.

## ۱) شناسنامه

| ویژگی | مقدار |
|---|---|
| مسیر | `tests/test_web_security.py` |
| تعداد خطوط واقعی | ۲۱۰ (خط ۱ تا ۲۱۰؛ خاتمه با newline) |
| حجم | ۸۴۰۷ بایت |
| نوع فایل | Python — ماژول تست pytest |
| جایگاه در پکیج | لایهٔ تست‌های وب (`tests/`)؛ همسایهٔ `test_web.py` (تأمین‌کنندهٔ fixture) و `test_fast_mode_ui.py` |
| نقش یک‌خطی | قفل‌کردن رگرسیون‌های امنیتی وب (T1.5 / C1-5، issue #11): رد CSRF، فلگ‌های کوکی سشن، محدودیت نرخ چت، عدم سفر کلید فعال به URL دلخواه مهاجم + اولین پوشش رفتاری پنج روته بی‌تست |

docstring فایل (خطوط ۱–۱۷) صریحاً بیان می‌کند: چهار تست منفیِ حاضرند که نبودشان اجازهٔ می‌داد «حذف کامل `csrf_protect`» کل سوت را سبز نگه دارد (اثبات‌شده با mutation در zone-4-crosscheck)؛ «هر قفل اینجا باید همان لحظه‌ای که دفاعش حذف می‌شود قرمز شود — این نقطهٔ وجود این فایل است.»

## ۲) جایگاه در معماری

این فایل در لایهٔ تست می‌ایستد و فقط از بیرون به `src/lazarus/web/app.py` حمله می‌کند: با `app.test_client()` (بدون شبکه، بدون اجرای موتور) چهار دفاع امنیتی ادمین را قفل می‌کند — `csrf_protect` (before_request در app.py:571-592)، فلگ‌های `SESSION_COOKIE_HTTPONLY`/`SESSION_COOKIE_SAMESITE` (app.py:545-546)، `TokenBucket` چت با `CHAT_RATE=10/60` و `CHAT_BURST=10` (app.py:131-132، 549) و مسیر خروج کلید API از `/api/test-model` (app.py:973). هیچ فایلی از `src/` یا `tests/` این فایل را import نمی‌کند؛ برعکس، این فایل مصرف‌کنندهٔ هارنس مشترک `tests/test_web.py` است (import مستقیم helper/fixture در سطح ماژول، خط ۲۴–۲۵) و همراه `test_cleanup.py` و `test_fonts.py` یکی از سه مصرف‌کنندهٔ آن هارنس است. مالکیت مفهومی: قراردادهای امنیتی T1.5/C1-5 (issue #11) و پوشش پنج روته که تا پیش از این فایل هیچ تستی نداشتند: `/api/save-depth`، `/api/stats`، `/api/fetch-models`، `/api/remove-model`، `/api/save-username`. اجرای آن هیچ کال AI ندارد (چت از مسیر canned بدون API می‌گذرد) و در CI فقط از طریق `pytest` اجرا می‌شود.

## ۳) وابستگی‌ها

| واردشده | از کجا | دقیقاً برای چه |
|---|---|---|
| `pytest` | کتابخانهٔ pytest (خط ۱۸) | **حذف شد در فیکس TDC-01** — تنها مصرفش `pytest.mark.xfail` قفل ۴ بود؛ پس از حذف مارکر، import مرده می‌شد و برداشته شد |
| `Config` | `lazarus.core.config` (خط ۲۰) | بازخوانی دیسکیِ اثر POSTها: `data["build_depth"]` (۱۳۳)، `data.get("models")` (۱۷۷)، `data["username"]` (۱۸۹) |
| `_csrf_of`, `_login`, `_post_json` | `tests/test_web.py` (خط ۲۴، با `# noqa: F401`) | helperهای مشترک: ضرب سشن CSRF، لاگین فرمی، POST JSON با هدر `X-CSRF-Token` (`_csrf_of`/`_login` مستقیم صدا زده نمی‌شوند جز در `_login`ِ درون fixture؛ import برای fixtureها لازم است) |
| `app_ctx`, `auth_client`, `client` | `tests/test_web.py` (خط ۲۵) | fixtureها: `app_ctx` → `(app, cfg, password)` با `Path.home`→`tmp_path`؛ `auth_client` → تست‌کلاینتِ لاگین‌شده با `csrf_token` الصاقی؛ `client` → تست‌کلاینت ناشناس |
| `lazarus.web.app` | `import lazarus.web.app as web_app` (خط ۲۷) | دسترسی به ماژول برای `monkeypatch.setattr(web_app.requests, ...)` (۱۱۹، ۱۵۶) — جاسوس خروجی HTTP واقعی |

نکته: import دوم از `test_web` دو خط است و هر دو بدون استفادهٔ مستقیم لغوی در همین فایل‌اند (`# noqa: F401`) — الگوی «fixture را از ماژول همسایه قرض بگیر»؛ کارکردشان در `auth_client`/`client`/`app_ctx` است که pytest از طریق registry ماژول `test_web` رجیستر می‌کند.

## ۴) ثابت‌ها و متغیرهای سطح ماژول

| نام | نوع | مقدار/پیش‌فرض | نقش و اثر |
|---|---|---|---|
| (متغیر ماژولی) | — | — | **هیچ** انتسابی در سطح ماژول وجود ندارد؛ تنها تعریف‌ها: class `_FakeResponse` و ۱۳ تابع تست. تمام داده‌های تست داخل بدنهٔ تست‌ها ساخته می‌شوند (مثل `seen={}` در ۱۱۲/۱۴۸ و لیست `calls` در ۲۰۱–۲۰۷) |

## ۵) کلاس‌ها و توابع

### ۵.۱ کلاس `_FakeResponse` (خطوط ۳۰–۳۸)

جانشین مینیمالِ `requests.Response` برای دو روتهٔ خروجی (`/api/test-model` و `/api/fetch-models`).

| صفت/متد | امضا | نقش |
|---|---|---|
| `__init__` | `(self, payload, status_code=200)` | `payload` را در `self._payload` و کد را در `self.status_code` نگه می‌دارد |
| `json` | `(self) -> payload` | همان payload را برمی‌گرداند (بدون serialize) |

چهار صفت دارد: `_payload`، `status_code` (خوانده‌شده در مسیرهای app) و دو متد. هر صفت دیگری که مسیر app از `requests.Response` بخواند (مثل `raise_for_status`، `text`) این جانشین ندارد — مرز قرارداد این استاب.

### ۵.۲ تست‌ها — قفل ۱: رد CSRF (خطوط ۴۱–۶۱)

| نام (خط) | سناریو | گام‌ها | assertهای کلیدی | چه قراردادی قفل می‌شود |
|---|---|---|---|---|
| `test_authenticated_post_without_csrf_token_rejected` (۴۳) | POST لاگین‌شده بدون هیچ توکنی نباید موفقِ بی‌صدا باشد | `auth_client.post("/api/save-depth", json={"depth":"quick"})` بدون هدر CSRF | `status_code == 400`؛ `"CSRF" in r.get_json()["error"]` (متن دقیق خطای app.py:591) | `csrf_protect` برای سشن لاگین‌شده اجباری است؛ حذفش = قرمز (جهش‌اثبات‌شده) |
| `test_authenticated_post_with_forged_csrf_token_rejected` (۵۰) | توکن جعلی که سشن mint نکرده | همان POST با `headers={"X-CSRF-Token": "forged-by-attacker"}` | `status_code == 400` | مقایسهٔ `hmac.compare_digest` (app.py:589-590) توکن ناشناس را می‌بیند؛ токِن ساختگی ≠ توکن سشن |
| `test_public_post_without_csrf_token_rejected` (۵۷) | روتهای عمومیِ تغییردهندهٔ state هم محافظت می‌شوند | `client.post("/admin/login", data={username, password})` بدون csrf | `status_code == 400` | شاخهٔ `PUBLIC_POST_ROUTES` (app.py:562): لاگین/ستاپ حتی عمومی بودن هم قبل از auth گیت CSRF دارند |

### ۵.۳ تست‌ها — قفل ۲: فلگ‌های کوکی (خطوط ۶۴–۷۶)

| نام (خط) | سناریو | گام‌ها | assertهای کلیدی | چه قراردادی قفل می‌شود |
|---|---|---|---|---|
| `test_session_cookie_ships_httponly_and_samesite` (۶۶) | دفاع سطح مرورگرِ CSRF باید روی سیم (wire) باشد | `_login(client)` → پاسخ 302 → خواندن هدر `Set-Cookie` | `r.status_code == 302`؛ `"HttpOnly" in set_cookie`؛ `"SameSite=Lax" in set_cookie` | `SESSION_COOKIE_HTTPONLY=True` و `SESSION_COOKIE_SAMESITE="Lax"` (app.py:545-546) واقعاً به پاسخ لاگین می‌رسند؛ HttpOnly مانع خواندن کوکی توسط اسکریپتِ سایت تولیدی (مرز اعتماد C1-2) و SameSite=Lax مانع ارسال cross-site |

### ۵.۴ تست‌ها — قفل ۳: محدودیت نرخ چت (خطوط ۷۹–۹۲)

| نام (خط) | سناریو | گام‌ها | assertهای کلیدی | چه قراردادی قفل می‌شود |
|---|---|---|---|---|
| `test_chat_11th_message_inside_window_is_429` (۸۱) | سطل توکن «۱۰ پیام در دقیقه»؛ پیام ۱۱ باید رد شود | حلقهٔ ۱۰ بار `_post_json(auth_client, "/api/chat", {"message":"سلام"})` با assert 200 در هر بار؛ سپس پیام یازدهم «یازدهم» | ده پاسخ اول `200`؛ یازدهم `429`؛ `r.get_json()["status"] == "error"` | `TokenBucket(CHAT_RATE=10/60, CHAT_BURST=10)` (app.py:131-132/549) و پاسخ 429 با بدنهٔ فارسی (app.py:848-850)؛ چون پیام‌ها مسیر canned می‌روند (بدون API)، چیزی که سنجیده می‌شود خودِ limiter است نه کال AI |

### ۵.۵ تست‌ها — قفل ۴: کلید فعال به URL دلخواه مهاجم نمی‌رود (خطوط ۹۵–۱۲۵)

| نام (خط) | سناریو | گام‌ها | assertهای کلیدی | چه قراردادی قفل می‌شود |
|---|---|---|---|---|
| `test_active_key_never_sent_to_attacker_url` (۱۰۲) | `/api/test-model` نباید کلید فعال را به origin انتخابی فراخوان بفرستد | `cfg.data["api"].update(url="https://ok.example/v1", key="sk-active-secret", model="model-ok")` + `cfg.save()`؛ `monkeypatch` روی `web_app.requests.post` با `fake_post` که url/auth دیده‌شده را در `seen` ضبط می‌کند؛ سپس `_post_json(auth_client, "/api/test-model", {"api_url": "http://attacker.example/v1"})` — بدون `api_key` در payload تا مسیر fallback کلید فعال رخ دهد | `status_code == 200`؛ `get_json()["ok"] is False` (ردِ صریح گارد، نه 404 بی‌صدا)؛ `seen == {}` (هیچ URL و هدر Authorization بیرون نرفته) | قرارداد C1-2/issue #8 (T1.2): مقصدِ کلید فعال کنترل‌شده باشد. **وضعیت پس از TDC-01 (تیم گیت):** مارکر `xfail(strict=False)` (قبلاً ۱۰۲–۱۰۵) حذف شد — قفل از XPASSِ بی‌اثر با exit صفر به آزمون عادی اجباری تبدیل شد؛ حفرهٔ پاس خلأوار (روت حذف/رینیم‌شده → `seen` خالی → سبز بی‌معنا) با assert روی خود پاسخ بسته شد؛ جهش‌اثبات: `error = None` به‌جای `_key_destination_error` → قرمز در assert `ok is False`؛ revert → سبز |

### ۵.۶ تست‌ها — پوشش پنج روتهٔ بی‌تست (خطوط ۱۲۸–۲۱۰)

| نام (خط) | سناریو | گام‌ها | assertهای کلیدی | چه قراردادی قفل می‌شود |
|---|---|---|---|---|
| `test_save_depth_roundtrip_persists` (۱۳۰) | ذخیرهٔ عمق ساخت باید دیسکی شود | `_post_json(..., "/api/save-depth", {"depth":"quick"})` سپس `Config()` تازه | پاسخ `ok is True`؛ `Config().data["build_depth"] == "quick"` | ماندگاری واقعی (نه فقط پاسخ 200): `cfg()` هر request تازه می‌سازد (app.py:594-596) و دیسک tmp منبع حقیقت است |
| `test_save_depth_rejects_unknown_value` (۱۳۶) | اعتبارسنجی depth | `_post_json(..., {"depth":"mega"})` | `"error" in r.get_json()` | سفید‌لیستِ `depth` (`quick`/`deep`) در app.py:1136؛ مقدار ناشناخته رد می‌شود |
| `test_stats_returns_counters_dict` (۱۴۱) | شکل پاسخ stats | `auth_client.get("/api/stats")` | `200`؛ `isinstance(r.get_json(), dict)` | قرارداد لَین `/api/stats` (app.py:1151): دیکشنری شمارنده‌ها؛ بدون ادعای کلیدهای دقیق (عمداً شل) |
| `test_fetch_models_lists_sorted_nonempty_ids` (۱۴۷) | فهرست مدل‌ها: مرتب، بدون id خالی، به مقصد درست با auth درست | `monkeypatch` روی `web_app.requests.get` با `fake_get`؛ `_post_json(..., "/api/fetch-models", {"api_url": "https://prov.example/v1", "api_key": "sk-x"})` با payload سرور: `{"data":[{"id":"model-b"},{"id":""},{"id":"model-a"}]}` | `models == ["model-a","model-b"]` (مرتب و بدون خالی)؛ `seen["url"] == "https://prov.example/v1/models"`؛ `seen["auth"] == "Bearer sk-x"` | نرمال‌سازی پاسخ پرووایدر (idهای خالی حذف، sort)، اتصال به `<url>/models` و هدر `Authorization: Bearer` (app.py:946+) |
| `test_fetch_models_requires_url_and_key` (۱۶۴) | ورودی ناقص رد می‌شود | `_post_json(..., {"api_url": "https://x/v1"})` — کلید غایب | `"error" in json`؛ `json["models"] == []` | گیت ورودی fetch-models؛ پاسخ خطا باید آرایهٔ خالی هم بدهد (قرارداد شکل خطا) |
| `test_remove_model_roundtrip` (۱۷۰) | حذف با index و ماندگاری | `cfg.add_model("m1",...)` + `cfg.add_model("m2",...)` + `cfg.save()`؛ `_post_json(..., "/api/remove-model", {"index": 0})`؛ `Config()` تازه | پاسخ `ok is True`؛ `[m["name"] for m in Config().data.get("models",[])] == ["m2"]` | حذف عنصر درست از فهرست و ماندگاری دیسکی آن |
| `test_remove_model_rejects_non_numeric_index` (۱۸۰) | index غیرعددی | `_post_json(..., {"index": "zero"})` | `"error" in json` | گایت type-safe روی index (بدون ValueError/500) |
| `test_save_username_roundtrip` (۱۸۵) | تغییر نام کاربری با پسورد درست | `_post_json(..., "/api/save-username", {"password":"testpass123","new_username":"mohi"})`؛ `Config()` تازه | `ok is True`؛ `Config().data["username"] == "mohi"` | مسیر تغییر اعتبارنامه + ماندگاری (app.py:1040) |
| `test_save_username_wrong_password_rejected` (۱۹۲) | پسورد غلط | همان با `"password": "not-the-password"` | `"error" in json` | تأیید پسورد قبل از تغییر نام کاربری |
| `test_previously_uncovered_routes_reject_anonymous` (۱۹۸) | ۴۰۱ قبل از هر چیز برای هر پنج روت | حلقه روی `calls`: post/get با `client` (ناشناس) و payload واقعی برای هر پنج روت | `r.status_code == 401` در هر پنج مورد (پیام خطا شامل `path`) | گیت `require_login` روی پنج روت (app.py:846 و همتاها)؛ هیچ‌کدام هرگز به فراخوان ناشناس جواب نداده‌اند و اکنون این هم قفل است |

### ۵.۷ fixtureها (قرضی از `tests/test_web.py` — نه تعریف در این فایل)

این فایل هیچ fixtureی تعریف نمی‌کند؛ سه fixture مصرفی در test_web.py:44-93 تعریف شده‌اند و برای دقت سند خلاصه می‌شوند:
- `app_ctx(tmp_path, monkeypatch)` → `Path.home` را به `tmp_path` می‌بندد؛ `Config()` می‌سازد، `complete_setup("ali","testpass123")` می‌زند؛ در `output_dir` فایل‌های `index.html`/`style.css` و بیرون از آن `secret.html` (برای تست traversal) می‌نویسد؛ `create_app()` با `TESTING=True` و `OUTPUT_URL="http://localhost:5200/"`؛ خروجی `(app, cfg, password)`.
- `client(app_ctx)` → `app.test_client()` ناشناس.
- `auth_client(app_ctx)` → تست‌کلاینت + `_login` (assert 302) + `c.csrf_token = _csrf_of(c)` برای `_post_json`.
- helper `_post_json(client, path, payload)` → POST با هدر `X-CSRF-Token: client.csrf_token` (تایپِ JS wrapper در base.html).
- helper `_login(client, username="ali", password="testpass123")` → POST فرم با `csrf_token` استخراج‌شده توسط `_csrf_of` از صفحهٔ login.

## ۶) پوشش ترتیبی فایل

| خطوط | چه چیزی هست | چرا لازم است |
|---|---|---|
| ۱–۱۷ | docstring ماژول | قرارداد فایل: چهار قفل + داستان جهش (mutation-proven در zone-4-crosscheck) + فهرست پوشش پنج روت |
| ۱۸ | — | import `pytest` در فیکس TDC-01 حذف شد (تنها مصرفش مارکر قفل ۴ بود) |
| ۲۰ | import `Config` | راستی‌آزمایی ماندگاری دیسکی در سه تست roundtrip |
| ۲۲–۲۵ | import هارنس از `test_web` با `# noqa: F401` | قرض‌گرفتن fixture/helper مشترک — الگوی تأمین fixture بین ماژول‌های تست |
| ۲۷ | `import lazarus.web.app as web_app` | هدف monkeypatch خروجی HTTP (`web_app.requests`) |
| ۳۰–۳۸ | کلاس `_FakeResponse` | جانشین پاسخ requests برای دو روت خروجی؛ خط ۳۱: docstring «minimal stand-in» |
| ۴۱ | بنر کامنت قفل ۱ | مرز بصری گروه‌ها |
| ۴۳–۴۷ | تست CSRF غایب | قفل ۱-الف: 400 + پیام CSRF |
| ۵۰–۵۴ | تست CSRF جعلی | قفل ۱-ب: compare_digest |
| ۵۷–۶۱ | تست CSRF عمومی (login) | قفل ۱-ج: PUBLIC_POST_ROUTES |
| ۶۴ | بنر قفل ۲ | — |
| ۶۶–۷۶ | تست فلگ کوکی | قفل ۲ + rationale مرز اعتماد C1-2 در docstring درون‌تابعی (۶۷–۷۱) |
| ۷۹ | بنر قفل ۳ | — |
| ۸۱–۹۲ | تست لیمیت چت | قفل ۳: 200×10 سپس 429 + status=error |
| ۹۵–۱۰۰ | بنر + کامنت‌های قفل ۴ | وضعیت پس از TDC-01: مارکر منقضی حذف شد، قفل زنده است و ممنوعیت جهانی مارکر در `tests/test_qa_gates.py` نگهبانی می‌شود |
| ۱۰۲–۱۲۵ | تست کلید فعال (بدون تزئین‌گر) | قفل ۴: ردِ صریح گارد (`ok is False`، 200) + آلوده‌نشدن مقصد/هدر (`seen == {}`) — جهش‌اثبات روی سه محور: تضعیف گارد → قرمز، حذف روت → 404 → قرمز، شکست auth → قرمز |
| ۱۲۸ | بنر پوشش پنج روت | — |
| ۱۳۰–۱۳۳ | تست save-depth roundtrip | پوشش + ماندگاری |
| ۱۳۶–۱۳۸ | تست save-depth رد مقدار | اعتبارسنجی |
| ۱۴۱–۱۴۴ | تست stats | شکل دیکشنری |
| ۱۴۷–۱۶۱ | تست fetch-models موفق | مرتب‌سازی، فیلتر id خالی، URL و Bearer |
| ۱۶۴–۱۶۷ | تست fetch-models ورودی ناقص | گیت ورودی + شکل خطا |
| ۱۷۰–۱۷۷ | تست remove-model roundtrip | حذف + ماندگاری |
| ۱۸۰–۱۸۲ | تست remove-model index غیرعددی | گایت type |
| ۱۸۵–۱۸۹ | تست save-username roundtrip | تغییر اعتبار + ماندگاری |
| ۱۹۲–۱۹۵ | تست save-username پسورد غلط | گیت پسورد |
| ۱۹۸–۲۱۰ | تست ناشناس ۴۰۱ | گیت auth روی هر پنج روت در یک حلقه (۲۰۸–۲۱۰) |

پوشش ۱ تا ۲۱۰ بدون شکاف.

## ۷) بازبینی سخت‌گیرانه

1. **خط ۱۲۲–۱۲۴ (حفرهٔ عبور خلأ):** در `test_active_key_never_sent_to_attacker_url` هیچ status/ok از پاسخ `_post_json` بررسی نمی‌شد؛ اگر روت `/api/test-model` حذف یا rename شود (۴۰4)، `fake_post` هرگز صدا نمی‌خورد و `seen` خالی می‌ماند — assertها خلأوار سبز می‌شدند. **✅ بسته‌شده در فیکس TDC-01 (تیم گیت):** اکنون `status_code == 200` + `ok is False` + `seen == {}` پین است؛ سه محور جهش (تضعیف گارد/حذف روت/شکست auth) همه قرمز می‌شوند.
2. **خطوط ۱۰۲–۱۰۵ (ریسک فرآیندی xfail):** `strict=False` یعنی XPASS هم قرمز نمی‌شد؛ حذف مارکر به «یادآوری دستی عامل D» گره خورده بود — بدهی فرآیندی مستند اما اتومات‌نشده. **✅ بسته‌شده در فیکس TDC-01 (تیم گیت، یافتهٔ ممیزی TDC-01):** مارکر حذف شد؛ سیاست `xfail_strict = true` در pyproject (XPASS=شکست) و نگهبان `tests/test_qa_gates.py` (صفر مارکر در tests/ و src/) بازگشت این حالت را ناممکن می‌کنند.
3. **خط ۵۷–۶۱ (پوشش ناقصِ ادعای docstring):** docstring می‌گوید «Login/setup are public but state-changing» اما تست فقط `/admin/login` را می‌زند؛ `/admin/setup` هیچ تست HTTPی در کل سوت ندارد (تنها اشارهٔ متنی همین خط ۵۸ در کل tests/). شاخهٔ setup از `PUBLIC_POST_ROUTES` عملاً قفل نشده.
4. **خط ۸۷–۹۱ (وابستگی پنهان به سرعت حلقه):** ده POST متوالی با فرض «رفیل توکن در بازهٔ حلقه بی‌اثر است» سبز می‌ماند؛ روی CI بسیار کند `CHAT_RATE=10/60` در حلقهٔ طولانی می‌تواند توکن ۱۱ام را رفل کند و 429 نشود (flake نظری، عملاً نامحتمل). همچنین لیمیت بر کلید `client_ip()` است؛ اگر config `trust_proxy` روی محیط تست روشن شود و XFF متفاوت باشد، مسیر کلید فرق می‌کند — فعلاً پیش‌فرض خاموش است.
5. **خط ۱۶۴–۱۶۷ (تقارن ناقص):** فقط حالت «کلید غایب» تست شده؛ حالت متقارن «url غایب» برای fetch-models قفل نیست (برخلاف گیت‌های مشابه).
6. **خطوط ۱۴۱–۱۴۴ (assert شل):** `isinstance(dict)` برای stats هیچ کلید/نوعی را قفل نمی‌کند؛ اگر کلیدهای شمارنده تغییر کنند یا ساختار پاسخ عوض شود سبز می‌ماند — انتخاب عمدی اما کم‌چنگ.
7. **خط ۳۰–۳۸ (استاب شکنندهٔ ضمنی):** `_FakeResponse` فقط `json()`/`status_code` دارد؛ اگر مسیرها به `text` یا `raise_for_status` دست بزنند خطا از استاب بیرون می‌زند — مرز استاب مستند نشده است (فقط docstring یک‌خطی).
8. کد مرده، TODO یا ریسک امنیتی در خود فایل: **یافت نشد** (فایل صرفاً تست است و به شبکه واقعی نمی‌زند؛ تنها tmp_path).

## ۸) اتصال‌ها

**چه چیزهایی این فایل را مصرف می‌کنند؟** با Grep در `src/` و `tests/`: هیچ فایلی `test_web_security` را import یا ارجاع نمی‌کند (موجودیت نهایی گراف: pytest آن را با الگوی `test_*.py` جمع می‌کند و CI از طریق اجرای pytest). ارجاع‌های متنی خارج از کد فقط در مستندات پروژه‌مپ و `prompts/agent-D*.md` (میراث T1.5/T1.2) است.

**این فایل چه چیزهایی را مصرف می‌کند؟**
- `tests/test_web.py:9-93` — `_CSRF_INPUT`، `_csrf_of`، `_login`، `_post_json`، `app_ctx`، `client`، `auth_client` (import در خط ۲۴–۲۵ همین فایل).
- `src/lazarus/core/config.py` — `Config` (خط ۲۰) و از طریق fixture: `complete_setup`، `generated_password`، `output_dir`، `add_model`، `save`.
- `src/lazarus/web/app.py` — کل سطح حمله: `create_app` (از fixture)، `csrf_protect` (۵۷۱–۵۹۲)، فلگ‌های کوکی (۵۴۵–۵۴۶)، `TokenBucket`/`CHAT_RATE`/`CHAT_BURST` (۱۳۱–۱۳۲/۲۰۵/۵۴۹)، روتهای `/api/chat` (۸۳۶)، `/api/fetch-models` (۹۴۶)، `/api/test-model` (۹۷۳)، `/api/save-username` (۱۰۴۰)، `/api/remove-model` (۱۰۹۶)، `/api/save-depth` (۱۱۳۶)، `/api/stats` (۱۱۵۱)، `/admin/login` (۷۷۴)؛ همچنین `web_app.requests` برای monkeypatch.
- درون خانوادهٔ تست: هم‌الگو با `test_fast_mode_ui.py` (setup مشابه) و مکمل قفل‌های `test_web.py` (گیت‌های 401/400 در test_web.py:183-185).
