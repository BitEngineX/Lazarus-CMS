# گزارش ممیزی مستقل — امنیت وب، CLI و خروجی

**دامنهٔ ممیزی:** `src/lazarus/web/app.py`، تمام `src/lazarus/web/templates/*.html`، `src/lazarus/__main__.py` و `src/lazarus/__init__.py`، به‌علاوهٔ آزمون‌های مرتبط و کدهای پشتیبان لازم برای اعتبارسنجی مسیر اجرا (`Config`، `jobs`، `session` و `Memory`).

**روش:** بازبینی مستقل کد اجراییِ نسخهٔ حاضر، دنبال‌کردن جریان درخواست تا محل ذخیره‌سازی/کارگر پس‌زمینه، و اجرای آزمون‌های متمرکز و بدون تغییر دادن کد محصول. اسناد قدیمی صرفاً به‌عنوان سرنخ دیده شدند و مبنای اثبات هیچ موردی نیستند.

## جمع‌بندی اجرایی

| وضعیت | تعداد |
|---|---:|
| Critical | 0 |
| High | 2 |
| Medium | 6 |
| Low | 1 |

مهم‌ترین ریسک عملی، مسیر **`/api/test-model`** است: با تنظیم پیش‌فرضِ allowlist خالی، یک نشست مدیرِ معتبر می‌تواند URL دلخواه HTTPS بدهد و کلید API فعال/ذخیره‌شده را به آن مقصد بفرستد. این هم خروج دائمی اعتبار API و هم SSRF به سرویس‌های HTTPS داخلی است. همچنین CLI عملاً یک سرویس HTTP توسعه‌ای را برای `--host 0.0.0.0` عرضه می‌کند، ولی TLS، `Secure` cookie و قرارداد درست reverse proxy ندارد. بنابراین استقرار شبکه‌ای فعلی نباید امن تلقی شود.

> **حکم استقرار:** تا رفع حداقل WEBCLI-01 و WEBCLI-02، برنامه را فقط روی loopback و پشت یک reverse proxy با TLS و فایروال مناسب اجرا کنید؛ اما صرف proxy نیز بدون اصلاح پیکربندی cookie/origin کافی نیست.

---

## یافته‌های تأییدشده

### WEBCLI-01 — High — خروج کلید API فعال به هر مقصد HTTPS و SSRF

**محل دقیق**

- `src/lazarus/web/app.py:395-423` — `_key_destination_error`
- `src/lazarus/web/app.py:973-1024` — `/api/test-model`
- `src/lazarus/core/config.py:135-137` — allowlist خالی به‌صراحت به معنی «هر میزبان HTTPS» است.

**شواهد و مسیر اجرا**

1. در `_key_destination_error`، اگر `api_url_allowlist` خالی باشد، هر URL با scheme `https` بدون بررسی hostname/IP پذیرفته می‌شود (`app.py:416-419`). این با توضیح همان تابع در خط 405 («فقط میزبان allowlist») هم سازگار نیست.
2. `/api/test-model` در خطوط `979-981`، در نبود `api_key` ارسالی، از کلید فعال در `config.data["api"]["key"]` استفاده می‌کند. برای `model_index` نیز کلید ذخیره‌شده را server-side برمی‌دارد (`989-994`).
3. سپس همان کلید در هدر `Authorization: Bearer ...` به URL برگرفته از درخواست فرستاده می‌شود (`1003-1014`).
4. بازتولید route-level با یک نشست واقعی، CSRF معتبر، allowlist پیش‌فرض خالی و جایگزین بی‌خطر `requests.post` این خروجی را داد:

   ```text
   test_model= 200 True
   destination= https://attacker.invalid/v1/chat/completions
   authorization= Bearer sk-active-demo
   ```

5. خود آزمون‌های فعلی نیز فقط HTTPS را مجاز می‌دانند: `tests/test_web.py:557-565`. آزمون قدیمی `tests/test_web_security.py:102-125` اکنون **XPASS** بود، اما چون فقط URL `http://attacker.example` را می‌سنجد، نقص HTTPS را پوشش نمی‌دهد.

**اثر**

- دارندهٔ یک نشست مدیرِ سرقت‌شده، افزونهٔ بدخواه در مرورگر مدیر، یا هر عامل دارای توان فراخوانی authenticated+CSRF می‌تواند کلید فعال provider را به سرور خود منتقل کند؛ کلید پس از خروج/تغییر رمز نیز برای مهاجم باقی می‌ماند.
- حتی بدون هدف‌گیری کلید، endpoint یک primitive برای SSRF به هر مقصد HTTPS، از جمله IP خصوصی/loopback با TLS، می‌دهد. هیچ resolve/reject برای private/link-local IP و هیچ کنترل redirect وجود ندارد.
- SSRF می‌تواند متادیتا/سرویس‌های داخلیِ HTTPS یا endpointهای مدیریتی در شبکه را هدف بگیرد؛ پاسخ کامل `test-model` هم تا ۵۰ نویسه به مدیر برمی‌گردد (`1017-1021`).

**پیش‌شرط‌ها**

نشست معتبر مدیر و CSRF token لازم است؛ یک کلید فعال یا مدل ذخیره‌شده نیز باید وجود داشته باشد. این پیش‌شرط شدت را از Critical به High کاهش می‌دهد، اما بازیابی کلید از نشست سرقت‌شده یک escalation ماندگار است.

**راهکار عملی**

1. **Default-deny**: ارسال هر کلید ذخیره‌شده فقط به hostnameهای صریحاً allowlist‌شده مجاز باشد؛ allowlist خالی باید هیچ مقصدی را نپذیرد، نه «هر HTTPS» را.
2. URL را canonicalize کنید؛ scheme، hostname، port، userinfo و IP literal را validate کنید. hostname را resolve کنید و private/loopback/link-local/reserved ranges را رد کنید؛ در صورت امکان اتصال را به IP اعتبارسنجی‌شده pin کنید تا DNS rebinding کاهش یابد.
3. `allow_redirects=False` بگذارید، یا هر hop redirect را با همان سیاست validate کنید.
4. برای endpoint آزمایشی، کلید فعال را هرگز با `api_url` supplied-by-client ترکیب نکنید. انتخاب server-side یک provider ثبت‌شده و تأییدشده، یا واردکردن کلید موقتِ همان درخواست با رضایت روشن و بدون fallback، مرز امن‌تری است.
5. آزمون‌های منفی برای `https://attacker.example` با کلید active/saved، `https://127.0.0.1`، DNS به private IP و redirect اضافه کنید؛ marker `xfail` که XPASS شده است را اصلاح یا حذف کنید.

---

### WEBCLI-02 — High — مسیر CLI شبکه‌ای HTTP است، cookie `Secure` ندارد و استقرار production/TLS تعریف نشده است

**محل دقیق**

- `src/lazarus/__main__.py:23-25` — `--host` با راهنمای صریح برای `0.0.0.0`
- `src/lazarus/__main__.py:44-45, 64-88` — startup خروجی و `app.run(...)`
- `src/lazarus/web/app.py:511-534` — output server دوم فقط با URL/اجرای HTTP
- `src/lazarus/web/app.py:543-546` — فقط `HttpOnly` و `SameSite=Lax`؛ فقدان `SESSION_COOKIE_SECURE`

**شواهد و مسیر اجرا**

- CLI به‌طور رسمی اجازه می‌دهد admin با `--host 0.0.0.0` در شبکه عرضه شود و فقط هشدار می‌دهد که صفحهٔ login دیده می‌شود (`__main__.py:75-78`). هر دو URL چاپ‌شده HTTP هستند (`64-68`) و `app.run` سرور توسعهٔ Werkzeug را مستقیماً اجرا می‌کند (`88`).
- `start_output_app` نیز app خروجی را با `output_app.run(...)` و بدون TLS می‌سازد (`531-533`) و URL آن `http://localhost:<port>/` است (`534`).
- آزمون واقعی login در ممیزی، header زیر را اثبات کرد:

  ```text
  login= 302 cookie_secure= False
  ```

  یعنی کوکی امضاشده‌ای که `logged_in` دارد روی HTTP قابل ارسال است. مقدار پیش‌فرض فعلی Flask نیز `SESSION_COOKIE_SECURE=False` است.

**اثر**

در هر استقرار بیرون از loopback یا هر proxy که backend HTTP آن قابل شنود/دستکاری باشد، مهاجم شبکه‌ای می‌تواند cookie نشست، CSRF token، رمزِ ورودی، متن chat و تنظیمات provider را ببیند/برباید یا پاسخ‌ها را تغییر دهد. سرقت cookie به کنترل کامل admin منجر می‌شود و با WEBCLI-05 حتی پس از تغییر رمز نیز فوراً باطل نمی‌شود.

**پیش‌شرط‌ها**

برنامه با `--host 0.0.0.0`، host LAN/public، container port-publish، یا proxy با مسیر backend غیرقابل‌اعتماد اجرا شده باشد. پیش‌فرض loopback امن‌تر است، اما CLI مسیر ناامن را رسماً تشویق می‌کند؛ بنابراین این یک **قید طراحی پرخطر استقرار**، نه حمله به نصب صرفاً محلی، است.

**راهکار عملی**

1. برای production، `app.run` را حذف/محدود کنید: برنامه را فقط پشت gunicorn/uwsgi و reverse proxy TLS مستند و اجرا کنید؛ bind پیش‌فرض backend باید loopback/Unix socket باشد.
2. فقط وقتی درخواست خارجی واقعاً HTTPS بوده، `SESSION_COOKIE_SECURE=True`، `SESSION_COOKIE_HTTPONLY=True`، `SameSite` مناسب و HSTS را روی response خارجی اعمال کنید. برای development یک opt-in روشن و جداگانه لازم است.
3. قرارداد deployment برای scheme/host عمومی، forwarding headers و output origin تعریف کنید؛ به WEBCLI-07 نیز رجوع شود.
4. proxy را فقط از IP/Unix socket قابل اعتماد قابل دسترس کنید و port مستقیم Flask را با فایروال ببندید.
5. CI باید یک آزمون/پیکربندی deployment داشته باشد که `Secure` cookie و HSTS را در حالت public/TLS بررسی کند.

---

### WEBCLI-03 — Medium — `X-Forwarded-For` قابل جعل، login/chat rate limit را در حالت `trust_proxy` دور می‌زند

**محل دقیق**

- `src/lazarus/web/app.py:598-607` — `client_ip`
- `src/lazarus/web/app.py:779-792` — login guard بر مبنای `client_ip`
- `src/lazarus/web/app.py:836-850` — chat limiter بر مبنای همان هویت

**شواهد و مسیر اجرا**

اگر `trust_proxy` فعال باشد، برنامه اولین مقدار XFF را بدون بررسی اینکه اتصال واقعاً از proxy قابل اعتماد آمده است می‌پذیرد (`603-607`). هیچ `ProxyFix` با تعداد hop معلوم، allowlist منبع proxy، یا check برای `request.remote_addr` وجود ندارد.

بازتولید با `trust_proxy=True` و یک اتصال مستقیم test client: ۱۲ login ناموفق با یک token CSRF ثابت و XFFهای متفاوت، همگی ۲۰۰ گرفتند و حتی یک ۴۲۹ رخ نداد:

```text
distinct_spoofed_xff_login_codes= [200, 200, 200, 200, 200, 200, 200, 200, 200, 200, 200, 200]
has_429= False
```

**اثر**

محدودیت ۸ تلاش login در پنج دقیقه و bucket ده پیام chat در دقیقه قابل دور زدن‌اند. حمله‌کننده می‌تواند حملهٔ brute-force/مصرف منابع را با XFFهای متفاوت ادامه دهد؛ `LoginGuard` نیز برای هر هویت جعلی وضعیت روی دیسک می‌نویسد.

**پیش‌شرط‌ها**

`trust_proxy=True` و یکی از این وضعیت‌ها: port Flask مستقیماً قابل دسترس باشد (که CLI برای `0.0.0.0` ممکن می‌سازد)، proxy اجازه دهد header کاربر بدون overwrite عبور کند، یا مسیر bypass برای proxy وجود داشته باشد.

**راهکار عملی**

- backend را شبکه‌ای public نکنید؛ فقط proxy شناخته‌شده به آن متصل شود.
- پیش از اعتماد به XFF، IP peer را با allowlist proxy تطبیق دهید یا `ProxyFix` را با تعداد hop دقیق و زیرساخت تضمین‌شده به‌کار ببرید. proxy باید XFF ورودی کاربر را strip/overwrite کند.
- limiter لایهٔ edge/WAF و یک global limit مستقل از IP نیز اضافه کنید.
- آزمون integration برای direct connection + spoofed XFF و برای proxy trusted اضافه شود.

---

### WEBCLI-04 — Medium — API polling خطا و traceback خامِ job را به مرورگر مدیر برمی‌گرداند

**محل دقیق**

- `src/lazarus/web/app.py:935-944`، به‌ویژه `941-943`
- `src/lazarus/web/app.py:379-392` — رشتهٔ خطا فقط truncate می‌شود، redact نمی‌شود.
- منبع دادهٔ اجرایی: `src/lazarus/modules/jobs.py:277-285` (`str(exc)` و `traceback.format_exc()`)

**شواهد و مسیر اجرا**

برخلاف محافظه‌کاری درستِ `/api/chat` در `app.py:860-865`، مسیر polling برای job ناموفق:

- `snap` شامل `error` و `log` است؛
- `finished["error"] = job.error` را صریحاً خام برمی‌گرداند؛
- `job.error` مستقیماً از `str(exc)` ساخته می‌شود؛
- `log` حاوی `TRACEBACK\n` کامل است.

بازتولید با یک job واقعی که `RuntimeError('SENSITIVE /home/audit/.lazarus/config.json key=sk-demo')` می‌اندازد:

```text
job_error_raw= SENSITIVE /home/audit/.lazarus/config.json key=sk-demo
job_log_raw= True
```

همین خطا بعداً در `_collect_finished` نیز با رشتهٔ خام به history نوشته می‌شود (`app.py:649-653`). آزمون موجود `tests/test_web.py:891-896` فقط طول `response` را می‌سنجد و `error`/`log` را بررسی نمی‌کند.

**اثر**

مسیرهای محلی، نام فایل‌ها، URL/provider detail، بخشی از prompt/output و در بدترین حالت رازهایی که library در exception چاپ کرده است به هر نشست احراز هویت‌شده‌ای که job را poll می‌کند افشا می‌شود و در history هم ماندگار می‌گردد. در طراحی بدون tenancy (WEBCLI-09) دامنهٔ مخاطبان این داده بزرگ‌تر است.

**پیش‌شرط‌ها**

یک job پس‌زمینه باید fail کند و مدیر `/api/build/<job_id>` را بخواند. job id یک capability مالک‌محور نیست (WEBCLI-09)، ولی دانستن آن و login لازم است.

**راهکار عملی**

- هرگز `job.error` یا `snap["log"]` را در API کاربرپسند برنگردانید. `error` را فقط از یک catalog امن مثل `_friendly_error` بسازید و برای operator یک correlation ID بدهید.
- traceback فقط در log server محافظت‌شده بماند. اگر مشاهدهٔ log محصولی است، RBAC جداگانه، redaction و pagination/allowlist event لازم است.
- `_collect_finished` باید همان message sanitized را ذخیره کند، نه `job.error` خام.
- regression test باید exception دارای path/secret بسازد و نبود آن در `response`، `error`، `log` و `chat-history` را ثابت کند.

---

### WEBCLI-05 — Medium — تغییر رمز، نشست‌های قبلی/سرقت‌شده را باطل نمی‌کند

**محل دقیق**

- `src/lazarus/web/app.py:609-610` — authorization فقط boolean امضاشدهٔ `session["logged_in"]` است.
- `src/lazarus/web/app.py:1026-1038` — تغییر password فقط hash را ذخیره می‌کند.
- `src/lazarus/web/app.py:1040-1054` — تغییر username نیز credential epoch/sessionهای دیگر را باطل نمی‌کند.

**شواهد و مسیر اجرا**

`/api/save-password` بعد از verify، فقط `config.set_password(new_pass)` را اجرا می‌کند (`1033-1038`)، نه `session.clear()`، نه rotation `secret_key`، نه یک server-side session version. `require_login()` نیز فقط وجود `logged_in` در cookie را می‌سنجد.

بازتولید با کپی cookie نشست پیش از تغییر رمز به client دوم:

```text
password_update= 200 {'ok': True} replayed_cookie_stats= 200
```

یعنی cookie قدیمی پس از password reset هنوز `/api/stats` را با ۲۰۰ می‌خواند.

**اثر**

کاربری که پس از شک به compromise رمز را عوض می‌کند، نشست مهاجم را قطع نمی‌کند؛ مهاجم می‌تواند API key را مصرف/خارج کند، password را دوباره عوض کند یا job را متوقف کند. این با WEBCLI-02 ترکیب خطرناکی دارد.

**پیش‌شرط‌ها**

مهاجم قبلاً cookie معتبر را ربوده/کپی کرده باشد و کاربر رمز را تغییر دهد. نشست Flask سمت سرور state/revocation ندارد.

**راهکار عملی**

- sessionهای server-side با شناسه و **credential/session epoch** داشته باشید؛ epoch را در هر password/username change افزایش دهید و در هر request اعتبارسنجی کنید.
- حداقل، با تغییر credential، همهٔ نشست‌ها را invalidate کنید (مثلاً rotation مدیریت‌شدهٔ signing secret یا جدول revocation؛ rotation باید atomic و قابل‌عملیات باشد). نشست فعلی را پس از re-auth جدید صادر کنید و CSRF را rotate کنید.
- test با دو client، مانند بازتولید بالا، باید انتظار 401/redirect برای cookie قدیمی داشته باشد.

---

### WEBCLI-06 — Low — ریشهٔ output symlink را دنبال می‌کند و confinement مسیر را دور می‌زند

**محل دقیق**

- `src/lazarus/web/app.py:241-255` — helper ایمن `_safe_output_path`
- `src/lazarus/web/app.py:469-474` — route ریشه helper را دور می‌زند.

**شواهد و مسیر اجرا**

برای `/preview/<filename>` و catch-all، مسیر resolve شده و containment بررسی می‌شود. اما route `/` فقط `(output_dir / "index.html").is_file()` را چک و سپس `_serve(index_file, csp)` می‌کند. `Path.is_file()` symlink را دنبال می‌کند.

بازتولید: `output/index.html` symlink به فایلی خارج از `output_dir` شد و `GET /` پاسخ داد:

```text
output_root_symlink= 200 OUTSIDE-SECRET
```

**اثر**

اگر بازیگر کم‌اعتماد بتواند در output directory symlink بسازد/جایگزین کند، هر فایل قابل‌خواندن توسط process Lazarus (از جمله config/API key) می‌تواند از output origin عمومی افشا شود. این نقص با path traversal شبکه‌ای معمول فرق دارد: آزمون‌های فعلی traversal را برای URLهای named درست پوشش می‌دهند، اما root/symlink را نه.

**پیش‌شرط‌ها**

نوشتن یا جایگزینی فایل در output directory لازم است؛ بنابراین شدت Low است. با این حال boundary اعلام‌شدهٔ output را نقض می‌کند و اگر writer pipeline یا یک process دیگر دسترسی محدود به output داشته باشد، به file-read escalation تبدیل می‌شود.

**راهکار عملی**

- route `/` را با `_safe_output_path(output_dir, "index.html")` پیاده‌سازی کنید.
- برای حفاظت در برابر TOCTOU/symlink swap، تا حد ممکن با `openat`/dirfd و `O_NOFOLLOW` فایل را باز کنید، سپس از descriptor پاسخ دهید؛ check-then-open صرف کافی نیست.
- output directory را با مالکیت/permission حداقلی جدا کنید و آزمون symlink بیرونی برای root و `/preview` بیفزایید.

---

### WEBCLI-07 — Medium — URL/CSP خروجی برای client راه‌دور و reverse proxy نادرست است

**محل دقیق**

- `src/lazarus/web/app.py:493-508` — `admin_frame_origins`
- `src/lazarus/web/app.py:511-534` — `start_output_app`
- `src/lazarus/__main__.py:44-45` — URL در admin app ذخیره می‌شود.
- `src/lazarus/web/templates/chat.html:208-212, 324-357` — iframe/open preview از همان URL استفاده می‌کند.

**شواهد و مسیر اجرا**

- حتی هنگامی که output app با `host="0.0.0.0"` bind می‌شود، تابع همیشه `http://localhost:<port>/` برمی‌گرداند (`534`). در مرورگر کاربر راه‌دور، `localhost` یعنی **ماشین خود کاربر**، نه server Lazarus.
- برای `host="0.0.0.0"`، `admin_frame_origins` فقط originهای localhost را مجاز می‌کند؛ بازتولید:

  ```text
  frame_origins_0.0.0.0= ['http://localhost:5000', 'http://127.0.0.1:5000']
  ```

- برای reverse proxy HTTPS نیز origin ساخته‌شده فقط `http://...` است (`508`)؛ `frame-ancestors` با origin واقعی `https://cms.example` match نخواهد شد. tests فعلی دقیقاً فقط localhost/LAN با HTTP را تست می‌کنند (`tests/test_fast_mode_ui.py:263-275`).

**اثر**

در deployment LAN/public، linkهای output و iframe preview عملاً به localhost کاربر می‌روند یا توسط CSP block می‌شوند. Operator ممکن است برای «کار کردن» port خروجی را مستقیم و بدون TLS به اینترنت expose کند، که WEBCLI-02 را تشدید می‌کند. این یک failure عملیاتی/معماری مهم است، نه یک bypass احراز هویت مستقل.

**پیش‌شرط‌ها**

استفاده از `--host 0.0.0.0`، host غیرloopback، container/ingress، یا reverse proxy/TLS.

**راهکار عملی**

- یک `public_admin_origin` و `public_output_origin` canonical و HTTPS-aware تعریف کنید؛ URL را از config deployment بگیرید، نه `localhost` hard-coded.
- output را زیر hostname/path proxy‌شدهٔ مشخص و TLS عرضه کنید؛ frame ancestor را فقط از canonical public admin origin بسازید.
- admin/output raw ports را برای client خارجی باز نگذارید؛ route proxy و network policy مستند کنید.
- integration/E2E test با browser و origin غیرlocalhost/HTTPS برای link، iframe و `frame-ancestors` اضافه کنید.

---

### WEBCLI-08 — Medium — login guard فاقد سقف سراسری است و در هر تلاش کل جدول را روی دیسک می‌نویسد

**محل دقیق**

- `src/lazarus/web/app.py:123-197` — `LoginGuard`
- `src/lazarus/web/app.py:779-792` — public login endpoint
- `src/lazarus/core/config.py:181-197` — username اشتباه عمداً یک PBKDF2 اجرا می‌کند.

**شواهد و مسیر اجرا**

`LoginGuard` برای هر IP یک list می‌سازد، اما برخلاف `TokenBucket` هیچ `maxlen`/eviction سراسری ندارد. `_prune` فقط entries بزرگ‌تر از پنجره را حذف می‌کند (`177-184`) و `record` پس از هر failure کل dictionary را با `json.dumps` در `guard.json` بازنویسی می‌کند (`193-197`, `168-175`).

هر login غلط با username اشتباه نیز یک PBKDF2 200,000 round اجرا می‌کند تا timing leak نداشته باشد (`Config.login`). این کنترل timing مثبت است، ولی بدون global/edge rate limit، یک botnet یا XFF spoof در پیکربندی WEBCLI-03 هم CPU و هم رشد/IO تجمعی guard را نامحدود می‌کند. آزمون حاضر فقط atomicity هم‌زمان را می‌سنجد (`tests/test_web.py:777-794`) و هیچ bound/load test ندارد.

**اثر**

کاهش availability login و worker threads، رشد حافظه و فایل guard و افزایش هزینهٔ هر failure با بزرگ‌شدن JSON. کنترل «۸ تلاش برای هر IP» برای حملهٔ distributed هیچ حد global ایجاد نمی‌کند.

**پیش‌شرط‌ها**

صفحهٔ login از شبکه قابل دسترس باشد؛ برای رشد سریع‌تر یا botnet لازم است یا misuse از XFF در حالت trust-proxy.

**راهکار عملی**

- سقف قطعی برای تعداد identityهای guard و eviction مبتنی بر expiry/LRU اضافه کنید.
- persist را batch/debounce کنید یا store مناسب با TTL و quota به‌کار ببرید؛ هر failure نباید کل جدول را sync بازنویسی کند.
- یک global token bucket/concurrent-work limiter و rate limiting در reverse proxy/WAF داشته باشید.
- آزمون capacity با بیش از حد مجاز identity و آزمون latency/IO flood اضافه کنید.

---

### WEBCLI-09 — Medium — معماری هیچ tenant/مالکیت job ندارد؛ فقط برای یک اپراتور قابل‌اعتماد امن است

**نوع:** **قید طراحی تأییدشده**؛ این مورد ادعا نمی‌کند در deployment تک‌مدیرِ هدف، bypass نقش وجود دارد. مسئله این است که محصول برای هر deployment مشترک، چندکاربره یا tenantدار unsafe است.

**محل دقیق**

- `src/lazarus/web/app.py:594-610` — هر request فقط یک Config جهانی و boolean `logged_in` دارد.
- `src/lazarus/web/app.py:616-636` — history recording جهانی.
- `src/lazarus/web/app.py:888-944` — `/api/build/<job_id>` فقط login را چک می‌کند و از registry جهانی می‌خواند.
- `src/lazarus/web/app.py:873-887` — `/api/stop` هر job فعال جهانی را هدف می‌گیرد.
- `src/lazarus/web/app.py:1109-1134` — history/session state از `Memory()` و `Session(config)` جهانی.
- پشتوانهٔ اجرایی: `src/lazarus/modules/jobs.py:180-310` و `src/lazarus/core/memory.py:15-82`، هر دو state process/home-wide دارند.

**شواهد و مسیر اجرا**

هیچ user ID/tenant ID در session، job، memory، config، output directory یا route authorization وجود ندارد. یک login فقط `session["logged_in"] = True` می‌گذارد (`787-790`)، سپس هر مدیر لاگین‌شده می‌تواند history مشترک را بخواند، job idهای جهانی را poll کند و job فعال را stop کند. Config نیز تنها یک username/API key/models دارد.

**اثر**

در صورت اشتراک instance بین تیم‌ها/کاربران یا افزودن account دیگر در آینده، confidentiality و integrity بلافاصله شکسته می‌شود: chat/prompt، API credentials، خروجی، job status و کنترل stop بین principals جدا نیستند. هم‌چنین WEBCLI-04 به هر principal مشترک اجازهٔ دیدن error/log job دیگر را می‌دهد.

**پیش‌شرط‌ها**

بیش از یک principal غیرهم‌اعتماد یا یک نیاز tenant/user separation. در نصب شخصی تک‌مدیر این مورد را باید به‌عنوان limitation مستند کرد، نه vulnerability exploit‌شده.

**راهکار عملی**

- کوتاه‌مدت: در README/CLI صراحتاً «single trusted administrator only» بنویسید و instance را private نگه دارید.
- بلندمدت: user/tenant identity پایدار، RBAC، namespace مستقل برای config/key/memory/output و `owner_id` روی job ایجاد کنید؛ همهٔ routes به‌ویژه build/stop/history باید ownership را validate کنند.
- test با دو user/tenant برای منع read/poll/stop/config mutation متقاطع لازم است.

---

## کنترل‌های مثبتِ مشاهده‌شده (برای کالیبراسیون شدت)

- **CSRF واقعی و گسترده:** `app.py:552-592` برای همهٔ POSTهای authenticated و نیز login/setup token session-bound با `hmac.compare_digest` دارد. آزمون‌های منفی CSRF سبز بودند.
- **Cookie hardening جزئی صحیح:** `HttpOnly=True` و `SameSite=Lax` در `app.py:543-546` تنظیم شده‌اند؛ مشکل فقط فقدان `Secure` در deployment شبکه‌ای است.
- **login timing و race:** PBKDF2 dummy برای username اشتباه و lock برای LoginGuard به‌درستی دیده شد؛ یافته WEBCLI-08 این کنترل‌ها را نفی نمی‌کند.
- **تفکیک admin/output:** output در Flask app جداگانه سرو می‌شود، admin دیگر generated files را same-origin سرو نمی‌کند، و HTML خروجی CSP با `connect-src 'none'`، `form-action 'none'`، `base-uri 'none'` و SVG attachment دارد (`app.py:442-490`).
- **path traversal معمولی:** `/preview/<path>` از `_safe_output_path` با resolve/containment و allowlist extension استفاده می‌کند. آزمون traversal فعلی پاس شد؛ WEBCLI-06 فقط route ریشه/symlink را نشان می‌دهد.
- **XSS قالب/DOM:** Jinja autoescape برای خروجی template برقرار است و مسیرهای حساس chat/API settings از `textContent`/DOM creation استفاده می‌کنند (`chat.html:516-570`, `api_settings.html:142-149, 164-190, 206-236`). در بازبینی sinkهای `innerHTML`، تنها موردِ داده‌ای static stage markup بود (`chat.html:446-452`). برای همین **XSS تأییدشده گزارش نشده است**.
- **خطاهای synchronous:** handler 500 در admin/API پاسخ generic می‌دهد (`app.py:694-710`) و `/api/chat` exception را translation می‌کند (`860-865`). WEBCLI-04 یک مسیر متفاوتِ job polling است که این حفاظت را دور می‌زند.
- **debug:** `LAZARUS_DEBUG=1` روی host غیرloopback رد می‌شود (`__main__.py:8-18, 83-88`).

---

## فرضیه‌ها و ریسک‌های بررسی‌شده اما تأییدنشده

### H-01 — iframe خروجی sandbox ندارد؛ top-navigation/phishing نیازمند E2E browser validation است

`chat.html:212` iframe خروجی مدل‌نوشته را بدون attribute `sandbox` embed می‌کند. CSP خروجی شبکه و form را محدود می‌کند و `referrerpolicy="no-referrer"` نیز مثبت است؛ بنابراین خروج داده یا same-origin admin access اثبات نشد. با این وجود، چون script inline در output مجاز است (`OUTPUT_CSP` در `app.py:67-70`)، رفتار browser دربارهٔ top-level navigation/popup برای generated content باید با Chromium/Firefox integration test سنجیده شود. در صورت تأیید، iframe را با sandbox حداقلی (بدون `allow-top-navigation` و بدون popups) اجرا کنید؛ تنها capabilityهای ضروری را صریحاً add کنید.

### H-02 — نبود CSP در admin یک gap دفاع‌درعمق است، نه XSS اثبات‌شده

admin `after_request` فقط cache/XFO headers را می‌گذارد (`app.py:684-692`) و CSP ندارد. با وجود autoescape و DOM sinkهای امن که بررسی شدند، در دامنهٔ جاری یک vector اجرایی XSS تأیید نشد؛ لذا این مورد به‌عنوان defect مستقل ثبت نشده است. با این حال CSP nonce/hash-based برای admin می‌تواند آسیب خطاهای آینده در template/DOM را کاهش دهد و باید پس از refactor inline handlers/scripts با browser test افزوده شود.

---

## شکاف‌های مادی آزمون

| شکاف | وضعیت فعلی | آزمون لازم |
|---|---|---|
| خروج کلید به HTTPS دلخواه | `test_test_model_allows_https` دقیقاً HTTPS دلخواه را مجاز می‌داند؛ xfail قدیمی XPASS شد | reject مقصد HTTPS غیرallowlisted با active و saved key؛ private IP، DNS/private و redirect |
| TLS/cookie/deployment | فقط `HttpOnly`/`SameSite` تست می‌شود؛ test CLI عمومی وجود ندارد | public/TLS mode: `Secure`, HSTS، trusted proxy و منع direct backend |
| spoof XFF | تست ندارد | direct peer با `trust_proxy=True` و XFF متغیر باید limit را دور نزند |
| revocation بعد از تغییر رمز | تست ندارد | cookie client دوم پیش از password change باید پس از آن 401/redirect شود |
| job error/log | فقط طول `response` تست می‌شود | path/key/traceback نباید در JSON `error`/`log`/history ظاهر شود |
| output root symlink | فقط traversal URL named تست می‌شود | `index.html` symlink بیرونی و symlink swap باید 404/deny شود |
| output راه‌دور/proxy | فقط HTTP localhost/LAN unit test است | E2E با HTTPS public origin و `--host 0.0.0.0`/proxy برای preview link و iframe |
| ظرفیت guard | فقط concurrency lock تست می‌شود | unique-IP flood، cap/eviction و هزینهٔ persist/global limiter |
| tenancy | اصلاً test multi-principal ندارد | isolation برای history/job stop/poll/config/output میان دو user/tenant |

---

## آزمون‌های اجراشده

1. `PYTHONPATH=src ... pytest -q tests/test_web.py tests/test_web_security.py tests/test_fast_mode_ui.py`
   - نتیجه: **104 passed, 1 xpassed** در 10.87s. XPASS همان marker قدیمیِ HTTP attacker است و حفاظت HTTPS را اثبات نمی‌کند.
2. `python -m compileall -q src/lazarus/web/app.py src/lazarus/__main__.py src/lazarus/__init__.py`
   - نتیجه: **pass**.
3. بازتولیدهای ایزوله و route-level با home موقت در workspace ممیزی:
   - forward شدن `Bearer sk-active-demo` به `https://attacker.invalid/v1/chat/completions`؛
   - نبود flag `Secure` در login cookie؛
   - باقی‌ماندن cookie کپی‌شده بعد از password change؛
   - افشای raw job error و traceback؛
   - خواندن فایل بیرونی با symlink `output/index.html`؛
   - دور زدن throttle با XFFهای متغیر در `trust_proxy=True`؛
   - بررسی originهای frame برای `0.0.0.0`.

**هیچ فایل source محصول در این ممیزی تغییر داده نشد.**
